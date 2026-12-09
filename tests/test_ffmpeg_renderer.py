from pathlib import Path

import pytest

from mythology_studio.rendering.ffmpeg import FFmpegError, FFmpegRenderer, RenderScene


def test_render_and_probe_fixture_media(tmp_path: Path) -> None:
    renderer = FFmpegRenderer(timeout=60)
    image = tmp_path / "scene.png"
    audio = tmp_path / "narration.wav"
    renderer._run([renderer.ffmpeg, "-y", "-f", "lavfi", "-i", "color=c=navy:s=640x360", "-frames:v", "1", str(image)], "fixture image")
    renderer._run([renderer.ffmpeg, "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "0.8", str(audio)], "fixture audio")

    output = renderer.render([RenderScene(image, audio, 0.8), RenderScene(image, audio, 0.8)], tmp_path / "output.mp4")
    metadata = renderer.probe(output)
    video = next(stream for stream in metadata["streams"] if stream["codec_type"] == "video")
    sound = next(stream for stream in metadata["streams"] if stream["codec_type"] == "audio")
    assert output.is_file() and output.stat().st_size > 0
    assert (video["width"], video["height"], video["codec_name"]) == (1920, 1080, "h264")
    assert sound["codec_name"] == "aac"
    assert float(metadata["format"]["duration"]) == pytest.approx(1.6, abs=0.2)


def test_missing_ffmpeg_is_diagnostic(tmp_path: Path) -> None:
    renderer = FFmpegRenderer(ffmpeg="definitely-missing-ffmpeg")
    with pytest.raises(FFmpegError, match="executable not found"):
        renderer._run([renderer.ffmpeg, "-version"], "FFmpeg")
