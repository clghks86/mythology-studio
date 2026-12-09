import logging
from pathlib import Path

from mythology_studio.quality import (
    SceneCheck,
    SceneStatus,
    VideoRequirements,
    render_failed_scenes,
    validate_media,
    validate_scene,
    validate_video,
)
from mythology_studio.quality.media_checker import CheckIssue, CheckResult


def probe_fixture(path: Path) -> dict:
    if path.name == "good.mp4":
        return {
            "streams": [
                {"codec_type": "video", "width": 1920, "height": 1080, "codec_name": "h264", "r_frame_rate": "30/1"},
                {"codec_type": "audio", "codec_name": "aac", "sample_rate": "48000", "channels": 2},
            ],
            "format": {"duration": "2.0"},
        }
    if path.name == "bad.mp4":
        return {"streams": [{"codec_type": "audio", "codec_name": "mp3"}], "format": {"duration": "2.0"}}
    return {"streams": [{"codec_type": "audio", "codec_name": "aac"}], "format": {"duration": "2.0"}}


def test_video_fixture_passes_and_bad_fixture_has_structured_reasons(tmp_path: Path) -> None:
    good = tmp_path / "good.mp4"
    bad = tmp_path / "bad.mp4"
    good.write_bytes(b"fixture")
    bad.write_bytes(b"fixture")
    assert validate_video(good, probe_fixture).valid
    result = validate_video(bad, probe_fixture)
    assert not result.valid
    assert {issue.code for issue in result.issues} == {"video_stream_missing", "audio_codec_mismatch"}
    assert all(issue.as_dict()["message"] for issue in result.issues)


def test_empty_and_corrupt_scene_assets_are_reported(caplog, tmp_path: Path) -> None:
    empty = tmp_path / "empty.png"
    empty.touch()
    corrupt = tmp_path / "corrupt.wav"
    corrupt.write_bytes(b"not audio")

    def failing_probe(path: Path) -> dict:
        raise RuntimeError("invalid fixture")

    check = validate_scene(empty, corrupt, failing_probe, scene_number=3)
    assert check.status is SceneStatus.FAILED
    assert {issue.code for issue in check.result.issues} == {"image_missing_or_empty", "audio_corrupt"}
    assert "scene validation failed" not in caplog.text


def test_media_failure_is_logged_as_json(caplog, tmp_path: Path) -> None:
    caplog.set_level(logging.ERROR)
    path = tmp_path / "broken.png"
    path.write_bytes(b"broken")
    result = validate_media(path, lambda _: (_ for _ in ()).throw(RuntimeError("bad image")), "image")
    assert not result.valid
    assert '"code": "image_corrupt"' in caplog.text


def test_retry_only_renders_failed_scenes_and_is_bounded() -> None:
    scenes = [type("SceneInput", (), {"scene_number": 1})(), type("SceneInput", (), {"scene_number": 2})()]
    checks = [
        SceneCheck(1, SceneStatus.SUCCESS, CheckResult(True)),
        SceneCheck(2, SceneStatus.FAILED, CheckResult(False, [CheckIssue("audio_corrupt", "bad")])),
    ]
    calls = []
    retried = render_failed_scenes(scenes, checks, lambda scene: calls.append(scene.scene_number), max_retries=2)
    assert calls == [2]
    assert [check.status for check in retried] == [SceneStatus.SUCCESS, SceneStatus.SUCCESS]


def test_scene_retry_records_render_failure() -> None:
    scene = type("SceneInput", (), {"scene_number": 2})()
    check = SceneCheck(2, SceneStatus.FAILED, CheckResult(False, [CheckIssue("image_corrupt", "bad")]))
    results = render_failed_scenes([scene], [check], lambda _: (_ for _ in ()).throw(RuntimeError("renderer down")), 2)
    assert results[0].status is SceneStatus.FAILED
    assert results[0].result.issues[-1].code == "render_failed"


def test_real_media_validation_with_ffmpeg(tmp_path: Path) -> None:
    """실제 ffmpeg 로 만든 정상/비정상 mp4 로 검증한다."""
    from mythology_studio.rendering import FFmpegRenderer

    renderer = FFmpegRenderer(timeout=120)
    good = tmp_path / "real-good.mp4"
    silent = tmp_path / "real-noaudio.mp4"
    corrupt = tmp_path / "real-corrupt.mp4"
    renderer._run([
        renderer.ffmpeg, "-y", "-loglevel", "error",
        "-f", "lavfi", "-i", "color=c=black:s=1920x1080:r=30", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
        "-t", "1.5", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(good),
    ], "fixture good video")
    renderer._run([
        renderer.ffmpeg, "-y", "-loglevel", "error",
        "-f", "lavfi", "-i", "color=c=black:s=1920x1080:r=30",
        "-t", "1.5", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-an", str(silent),
    ], "fixture silent video")
    corrupt.write_bytes(b"not an mp4")

    ok = validate_video(good, renderer.probe)
    assert ok.valid, ok.as_dict()
    assert ok.issues == []

    missing_audio = validate_video(silent, renderer.probe)
    assert not missing_audio.valid
    assert "audio_stream_missing" in {issue.code for issue in missing_audio.issues}

    broken = validate_video(corrupt, renderer.probe)
    assert not broken.valid
    assert "video_corrupt" in {issue.code for issue in broken.issues}
    assert broken.issues[0].retryable is True

    empty = tmp_path / "empty.mp4"
    empty.touch()
    assert "video_missing_or_empty" in {issue.code for issue in validate_video(empty, renderer.probe).issues}
