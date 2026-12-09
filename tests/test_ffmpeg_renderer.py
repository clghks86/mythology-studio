from pathlib import Path

import pytest

from mythology_studio.rendering.ffmpeg import (
    FFmpegError,
    FFmpegRenderer,
    MotionPreset,
    RenderScene,
    Transition,
)


def test_motion_presets_are_distinct_and_deterministic() -> None:
    renderer = FFmpegRenderer()
    filters = [
        renderer._video_filter(RenderScene(Path("image"), Path("audio"), 2, preset, 7, "right"))
        for preset in MotionPreset
    ]
    assert len(set(filters)) == 3
    assert filters[0] == renderer._video_filter(
        RenderScene(Path("image"), Path("audio"), 2, MotionPreset.ZOOM_IN, 7, "right")
    )
    zoom_out = renderer._video_filter(
        RenderScene(Path("image"), Path("audio"), 2, MotionPreset.ZOOM_OUT, 7, "right")
    )
    # 줌아웃은 프레임이 갈수록 넓어져야 한다: 줌 배율이 시간(on)에 따라 줄어든다.
    assert "-on*0.0006" in zoom_out
    assert "max(1.0" in zoom_out
    assert "fade=t=in" in renderer._video_filter(
        RenderScene(Path("image"), Path("audio"), 2, MotionPreset.PAN, 7, "right", Transition.FADE)
    )


def test_render_and_probe_fixture_media(tmp_path: Path) -> None:
    renderer = FFmpegRenderer(timeout=60)
    image = tmp_path / "scene.png"
    audio = tmp_path / "narration.wav"
    renderer._run([renderer.ffmpeg, "-y", "-f", "lavfi", "-i", "color=c=navy:s=640x360", "-frames:v", "1", str(image)], "fixture image")
    renderer._run([renderer.ffmpeg, "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "0.8", str(audio)], "fixture audio")

    scenes = [
        RenderScene(image, audio, 0.8, list(MotionPreset)[index % 3], index, "right", Transition.FADE if index == 0 else Transition.CUT)
        for index in range(5)
    ]
    output = renderer.render(scenes, tmp_path / "output.mp4")
    metadata = renderer.probe(output)
    video = next(stream for stream in metadata["streams"] if stream["codec_type"] == "video")
    sound = next(stream for stream in metadata["streams"] if stream["codec_type"] == "audio")
    assert output.is_file() and output.stat().st_size > 0
    assert (video["width"], video["height"], video["codec_name"]) == (1920, 1080, "h264")
    assert sound["codec_name"] == "aac"
    assert float(metadata["format"]["duration"]) == pytest.approx(4.0, abs=0.4)


def test_missing_ffmpeg_is_diagnostic(tmp_path: Path) -> None:
    renderer = FFmpegRenderer(ffmpeg="definitely-missing-ffmpeg")
    with pytest.raises(FFmpegError, match="executable not found"):
        renderer._run([renderer.ffmpeg, "-version"], "FFmpeg")
