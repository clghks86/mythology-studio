"""FFmpeg-based still-image and narration renderer."""

from __future__ import annotations

import json
import logging
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from datetime import timedelta
from enum import StrEnum
from pathlib import Path

LOGGER = logging.getLogger(__name__)


class FFmpegError(RuntimeError):
    """Raised when FFmpeg/FFprobe is unavailable or fails."""


class MotionPreset(StrEnum):
    """Deterministic camera moves for illustrated scenes."""

    ZOOM_IN = "zoom_in"
    ZOOM_OUT = "zoom_out"
    PAN = "pan"


class Transition(StrEnum):
    CUT = "cut"
    FADE = "fade"


@dataclass(frozen=True)
class SubtitleCue:
    """One Korean subtitle cue using seconds from the episode start."""

    start: float
    end: float
    text: str


def validate_subtitles(cues: list[SubtitleCue], duration: float) -> None:
    """Validate ordered, non-overlapping cues inside the video duration."""
    if duration <= 0:
        raise ValueError("Video duration must be greater than zero")
    previous_end = 0.0
    for cue in cues:
        if cue.start < 0 or cue.end <= cue.start:
            raise ValueError("Subtitle cue must have 0 <= start < end")
        if cue.start < previous_end:
            raise ValueError("Subtitle cues must be ordered and non-overlapping")
        if cue.end > duration + 0.001:
            raise ValueError("Subtitle cue exceeds video duration")
        if not cue.text.strip():
            raise ValueError("Subtitle text must not be empty")
        previous_end = cue.end


def write_srt(cues: list[SubtitleCue], destination: Path | str, duration: float) -> Path:
    """Write UTF-8 SRT after validating its timing."""
    validate_subtitles(cues, duration)
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)

    def timestamp(seconds: float) -> str:
        value = timedelta(milliseconds=round(seconds * 1000))
        total_ms = round(value.total_seconds() * 1000)
        hours, remainder = divmod(total_ms, 3_600_000)
        minutes, remainder = divmod(remainder, 60_000)
        seconds_part, milliseconds = divmod(remainder, 1000)
        return f"{hours:02d}:{minutes:02d}:{seconds_part:02d},{milliseconds:03d}"

    content = "\n\n".join(
        f"{index}\n{timestamp(cue.start)} --> {timestamp(cue.end)}\n{cue.text}"
        for index, cue in enumerate(cues, start=1)
    )
    path.write_text(content + ("\n" if content else ""), encoding="utf-8")
    return path


@dataclass(frozen=True)
class RenderScene:
    """Inputs for one illustrated scene."""

    image: Path
    audio: Path
    duration: float
    motion: MotionPreset = MotionPreset.ZOOM_IN
    seed: int = 0
    direction: str = "left"
    transition: Transition = Transition.CUT


class FFmpegRenderer:
    """Render scenes to a 1920x1080 H.264/AAC MP4."""

    def __init__(self, ffmpeg: str = "ffmpeg", ffprobe: str = "ffprobe", timeout: float = 300) -> None:
        self.ffmpeg = ffmpeg
        self.ffprobe = ffprobe
        self.timeout = timeout

    def render(
        self,
        scenes: list[RenderScene],
        output: Path | str,
        subtitles: list[SubtitleCue] | None = None,
        background_music: Path | str | None = None,
        music_volume: float = 0.18,
        ducking: bool = True,
        font_path: Path | str | None = None,
        fade_duration: float = 1.0,
    ) -> Path:
        if not scenes:
            raise ValueError("At least one scene is required")
        for scene in scenes:
            if scene.duration <= 0:
                raise ValueError("Scene duration must be greater than zero")
            if not scene.image.is_file():
                raise FFmpegError(f"Scene image does not exist: {scene.image}")
            if not scene.audio.is_file():
                raise FFmpegError(f"Scene audio does not exist: {scene.audio}")

        destination = Path(output)
        destination.parent.mkdir(parents=True, exist_ok=True)
        total_duration = sum(scene.duration for scene in scenes)
        if subtitles is not None:
            validate_subtitles(subtitles, total_duration)
        if background_music is not None:
            music_path = Path(background_music)
            if not music_path.is_file():
                raise FFmpegError(f"Background music does not exist: {music_path}")
            if not 0 <= music_volume <= 1:
                raise ValueError("music_volume must be between 0 and 1")
        if fade_duration < 0:
            raise ValueError("fade_duration must not be negative")
        with tempfile.TemporaryDirectory(prefix="mythology-render-") as temporary:
            workdir = Path(temporary)
            clips: list[Path] = []
            for index, scene in enumerate(scenes, start=1):
                clip = workdir / f"scene-{index:04d}.mp4"
                self._run(
                    [
                        self.ffmpeg, "-y", "-loop", "1", "-i", str(scene.image), "-i", str(scene.audio),
                        "-t", f"{scene.duration:.3f}", "-vf", self._video_filter(scene),
                        "-r", "30", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac",
                        "-b:a", "128k", "-shortest", str(clip),
                    ],
                    "FFmpeg scene render",
                )
                clips.append(clip)

            concat = workdir / "concat.txt"
            concat.write_text("".join(f"file '{clip.as_posix()}'\n" for clip in clips), encoding="utf-8")
            self._run(
                [self.ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat), "-c", "copy", str(destination)],
                "FFmpeg concat",
            )
            if subtitles or background_music:
                subtitle_file = write_srt(subtitles or [], workdir / "subtitles.srt", total_duration) if subtitles else None
                self._postprocess(
                    destination, subtitle_file, background_music, music_volume, ducking,
                    font_path, fade_duration, total_duration,
                )
        return destination

    def _postprocess(
        self, media: Path, subtitle_file: Path | None, background_music: Path | str | None,
        music_volume: float, ducking: bool, font_path: Path | str | None,
        fade_duration: float, duration: float,
    ) -> None:
        temp = media.with_suffix(".postprocess.mp4")
        inputs = [self.ffmpeg, "-y", "-i", str(media)]
        if background_music:
            inputs += ["-stream_loop", "-1", "-i", str(background_music)]
        filters: list[str] = []
        video = "[0:v]"
        if subtitle_file:
            cues = self._read_srt(subtitle_file)
            font = f":fontfile='{self._escape_filter(Path(font_path).as_posix())}'" if font_path else ""
            # drawtext 는 여러 줄 텍스트를 처리하지 못한다. 줄마다 drawtext 를 하나씩 걸어
            # 아래에서 위로 쌓아 올린다(마지막 줄이 가장 아래).
            lines = [
                (text, cue, index, count)
                for cue in cues
                for index, text in enumerate(cue.text.split("\n"))
                for count in (len(cue.text.split("\n")),)
            ]
            current = "[0:v]"
            for position, (text, cue, index, count) in enumerate(lines):
                output = "[v]" if position == len(lines) - 1 else f"[v{position}]"
                y = f"h-64-{(count - 1 - index) * 54}"
                filters.append(
                    f"{current}drawtext=text='{self._escape_filter(text)}'{font}:fontsize=42:fontcolor=white:"
                    f"borderw=2:bordercolor=black:x=(w-text_w)/2:y={y}:"
                    f"enable='between(t,{cue.start:.3f},{cue.end:.3f})'{output}"
                )
                current = output
            video = "[v]"
        else:
            filters.append("[0:v]null[v]")
            video = "[v]"
        if background_music:
            filters.extend(self._music_filters(music_volume, ducking, fade_duration, duration))
            audio = "[mix]"
        else:
            audio = "0:a"
        command = inputs + ["-filter_complex", ";".join(filters)]
        command += ["-map", video, "-map", audio, "-c:v", "libx264", "-c:a", "aac", "-b:a", "128k", "-t", f"{duration:.3f}", str(temp)]
        self._run(command, "FFmpeg subtitle/audio mix")
        temp.replace(media)

    @staticmethod
    def _music_filters(music_volume: float, ducking: bool, fade_duration: float, duration: float) -> list[str]:
        """Volume/fade the music, then duck it under the narration.

        The music is the compressed signal and the narration is the sidechain,
        so the narration keeps its level while the music dips beneath it.
        """
        fade_out = max(0.0, duration - fade_duration)
        graph = [
            f"[1:a]volume={music_volume:.3f},"
            f"afade=t=in:st=0:d={fade_duration:.3f},"
            f"afade=t=out:st={fade_out:.3f}:d={fade_duration:.3f}[bg]"
        ]
        if ducking:
            graph.append("[bg][0:a]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=300[bgducked]")
            graph.append("[0:a][bgducked]amix=inputs=2:duration=first:dropout_transition=2[mix]")
        else:
            graph.append("[0:a][bg]amix=inputs=2:duration=first:dropout_transition=2[mix]")
        return graph

    @staticmethod
    def _escape_filter(value: str) -> str:
        return (
            value.replace("\\", "\\\\")
            .replace(":", "\\:")
            .replace("'", "'\\''")
            .replace("%", "\\\\%")
        )

    @staticmethod
    def _read_srt(path: Path) -> list[SubtitleCue]:
        cues: list[SubtitleCue] = []
        blocks = path.read_text(encoding="utf-8").strip().split("\n\n")
        for block in blocks:
            lines = block.splitlines()
            if len(lines) < 3:
                continue
            start, end = lines[1].split(" --> ")

            def parse(value: str) -> float:
                hours, minutes, rest = value.replace(",", ".").split(":")
                seconds, milliseconds = rest.split(".")
                return int(hours) * 3600 + int(minutes) * 60 + int(seconds) + int(milliseconds) / 1000

            cues.append(SubtitleCue(parse(start), parse(end), "\n".join(lines[2:])))
        return cues

    @staticmethod
    def _video_filter(scene: RenderScene) -> str:
        """Build a bounded, deterministic Ken Burns filter for one scene."""
        # seed deliberately selects a stable starting offset without randomness.
        offset = (scene.seed % 11) / 100
        if scene.motion == MotionPreset.ZOOM_OUT:
            # 줄어드는 구도: 큰 클로즈업에서 시작해 서서히 넓어진다(줌 1.0 미만 금지).
            zoom = f"max(1.0\\,{1.18 - offset:.3f}-on*0.0006)"
        elif scene.motion == MotionPreset.PAN:
            zoom = "1.10"
        else:
            zoom = f"1.00+on*0.0006+{offset:.3f}"
        if scene.motion == MotionPreset.PAN:
            x = "(iw-iw/zoom)*on/90" if scene.direction == "right" else "(iw-iw/zoom)*(1-on/90)"
            y = "(ih-ih/zoom)/2"
        else:
            x, y = "(iw-iw/zoom)/2", "(ih-ih/zoom)/2"
        # scale/crop avoids pillar-box flashes at scene boundaries.
        transition = ""
        if scene.transition == Transition.FADE:
            fade_duration = min(0.12, scene.duration / 4)
            transition = f",fade=t=in:st=0:d={fade_duration:.3f},fade=t=out:st={scene.duration - fade_duration:.3f}:d={fade_duration:.3f}"
        return (
            "scale=2400:1350:force_original_aspect_ratio=increase,"
            f"zoompan=z='{zoom}':x='{x}':y='{y}':d=1:s=1920x1080:fps=30,"
            f"format=yuv420p{transition}"
        )

    def probe(self, media: Path | str) -> dict:
        """Return FFprobe's JSON metadata, with a useful failure message."""
        result = self._run(
            [self.ffprobe, "-v", "error", "-show_format", "-show_streams", "-of", "json", str(media)],
            "FFprobe",
            capture_output=True,
        )
        try:
            return json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise FFmpegError(f"FFprobe returned invalid JSON for {media}") from exc

    def _run(self, command: list[str], operation: str, capture_output: bool = False) -> subprocess.CompletedProcess[str]:
        if shutil.which(command[0]) is None and not Path(command[0]).is_file():
            raise FFmpegError(f"{operation} executable not found: {command[0]}")
        try:
            result = subprocess.run(command, check=False, capture_output=True, text=True, timeout=self.timeout)
        except subprocess.TimeoutExpired as exc:
            raise FFmpegError(f"{operation} timed out after {self.timeout:g}s") from exc
        except OSError as exc:
            raise FFmpegError(f"Unable to start {operation}: {exc}") from exc
        if result.returncode != 0:
            diagnostic = (result.stderr or result.stdout or "no process output").strip()
            LOGGER.error("%s failed (%s): %s", operation, result.returncode, diagnostic)
            raise FFmpegError(f"{operation} failed with exit code {result.returncode}: {diagnostic}")
        return result if capture_output else result
