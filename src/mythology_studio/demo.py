"""Build the repeatable, API-free M1 sample episode."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from .config import Settings
from .quality.media_checker import VideoRequirements, validate_video
from .rendering.ffmpeg import FFmpegRenderer, MotionPreset, RenderScene, SubtitleCue, Transition
from .infrastructure.storage.episode_storage import EpisodeStorage

EPISODE_ID = "season-01-episode-001-demo"
SCENES = (
    ("올림포스의 아침", "제우스는 하늘을 바라보며 새로운 하루를 맞았어요.", MotionPreset.ZOOM_IN),
    ("프로메테우스의 결심", "프로메테우스는 사람들에게 불을 전해 주기로 결심했어요.", MotionPreset.PAN),
    ("불꽃을 품은 밤", "작은 불꽃이 어두운 밤을 따뜻하게 밝혔어요.", MotionPreset.ZOOM_OUT),
    ("사람들의 기쁨", "사람들은 불로 음식을 익히고 서로의 이야기를 나누었어요.", MotionPreset.PAN),
    ("지혜의 약속", "프로메테우스는 지혜롭게 사용해야 한다고 당부했어요.", MotionPreset.ZOOM_IN),
)
SCENE_DURATION = 2.0


def _run(command: list[str], timeout: float = 60) -> None:
    try:
        result = subprocess.run(command, check=False, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(f"local fixture command failed: {exc}") from exc
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout).strip())


def _make_narration(path: Path, text: str, ffmpeg: str) -> str:
    """Use macOS's bundled Korean voice; no network or paid API is involved."""
    say = shutil.which("say")
    if say:
        aiff = path.with_suffix(".aiff")
        _run([say, "-v", "Yuna", "-o", str(aiff), text])
        _run([ffmpeg, "-y", "-i", str(aiff), "-ar", "48000", "-ac", "1", str(path)])
        aiff.unlink(missing_ok=True)
        return "macOS say (Yuna)"
    _run([ffmpeg, "-y", "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000", "-t", "2", str(path)])
    return "FFmpeg sine fallback (no Korean voice installed)"


KOREAN_FONT_CANDIDATES = (
    Path("/System/Library/Fonts/AppleSDGothicNeo.ttc"),
    Path("/System/Library/Fonts/Supplemental/AppleGothic.ttf"),
    Path("/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf"),
    Path("/usr/share/fonts/truetype/nanum/NanumGothic.ttf"),
)


def resolve_korean_font(font_path: Path | str | None = None) -> Path | None:
    """Pick a font that can draw Hangul so demo subtitles never render as boxes."""
    if font_path:
        path = Path(font_path)
        return path if path.is_file() else None
    override = os.environ.get("MYTHOLOGY_FONT")
    if override and Path(override).is_file():
        return Path(override)
    for candidate in KOREAN_FONT_CANDIDATES:
        if candidate.is_file():
            return candidate
    return None


def build_demo_episode(
    output_root: Path | str = "episodes",
    ffmpeg: str = "ffmpeg",
    ffprobe: str = "ffprobe",
    font_path: Path | str | None = None,
) -> Path:
    """Create and validate the five-scene local demo episode."""
    root = Path(output_root)
    episode = root / EPISODE_ID
    storage = EpisodeStorage(root)
    storage.create_episode(EPISODE_ID)
    images, audios, cues, scenes = [], [], [], []
    voice = ""
    colors = ("#243B64", "#744B8B", "#B85C38", "#2E7565", "#A67C2E")
    for index, (title, narration, motion) in enumerate(SCENES, 1):
        # 삽화는 ffmpeg lavfi 로 만든 그라데이션 패널을 쓴다(SVG 디코더·폰트 의존 없음).
        png = episode / "images" / f"scene-{index:02d}.png"
        c0, c1 = colors[index - 1], colors[index % len(colors)]
        _run([
            ffmpeg, "-y", "-f", "lavfi",
            "-i", f"gradients=s=1920x1080:c0={c0}:c1={c1}:n=2",
            "-frames:v", "1", "-update", "1", str(png),
        ])
        audio = episode / "audio" / f"scene-{index:02d}.wav"
        voice = _make_narration(audio, narration, ffmpeg)
        start = (index - 1) * SCENE_DURATION
        cues.append(SubtitleCue(start, start + SCENE_DURATION, narration))
        images.append(png)
        audios.append(audio)
        scenes.append({"scene_number": index, "title": title, "narration": narration, "duration": SCENE_DURATION, "motion": motion.value, "image": str(png.relative_to(episode)), "audio": str(audio.relative_to(episode))})
    storyboard = episode / "storyboard" / "scenes.json"
    storyboard.write_text(json.dumps(scenes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    renderer = FFmpegRenderer(ffmpeg, ffprobe, timeout=300)
    output = episode / "render" / "final.mp4"
    rendered = renderer.render(
        [RenderScene(i, a, SCENE_DURATION, s[2], index, "right", Transition.FADE if index == 1 else Transition.CUT) for index, (i, a, s) in enumerate(zip(images, audios, SCENES), 1)],
        output, subtitles=cues, font_path=resolve_korean_font(font_path),
    )
    result = validate_video(rendered, renderer.probe, VideoRequirements())
    metadata = {"episode_id": EPISODE_ID, "voice": voice, "font": str(resolve_korean_font(font_path) or ""), "api_calls": 0, "scene_count": len(scenes), "video": {"path": str(rendered.relative_to(episode)), "valid": result.valid, "issues": result.as_dict()["issues"]}}
    (episode / "metadata" / "demo.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for path in [*images, *audios, storyboard, rendered, episode / "metadata" / "demo.json"]:
        storage.register_file(EPISODE_ID, path.relative_to(episode))
    if not result.valid:
        raise RuntimeError(json.dumps(result.as_dict(), ensure_ascii=False))
    return rendered
