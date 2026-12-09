"""FFmpeg-based still-image and narration renderer."""

from __future__ import annotations

import json
import logging
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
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

    def render(self, scenes: list[RenderScene], output: Path | str) -> Path:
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
        return destination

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
