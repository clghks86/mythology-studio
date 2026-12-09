from pathlib import Path

import pytest

from mythology_studio.rendering.ffmpeg import (
    FFmpegError,
    FFmpegRenderer,
    MotionPreset,
    RenderScene,
    Transition,
    SubtitleCue,
    validate_subtitles,
    write_srt,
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


def test_subtitles_are_validated_and_written_as_utf8_srt(tmp_path: Path) -> None:
    cues = [SubtitleCue(0.0, 1.25, "헤라클레스가 길을 떠났어요.")]
    path = write_srt(cues, tmp_path / "subtitles.srt", 2.0)
    assert path.read_text(encoding="utf-8") == (
        "1\n00:00:00,000 --> 00:00:01,250\n헤라클레스가 길을 떠났어요.\n"
    )

    with pytest.raises(ValueError, match="exceeds video duration"):
        validate_subtitles([SubtitleCue(1.5, 2.1, "늦었어요")], 2.0)
    with pytest.raises(ValueError, match="ordered"):
        validate_subtitles([SubtitleCue(0, 1, "하나"), SubtitleCue(0.5, 1.5, "둘")], 2.0)


def test_render_can_mix_background_music_and_burn_subtitles(tmp_path: Path) -> None:
    renderer = FFmpegRenderer(timeout=60)
    image = tmp_path / "scene.png"
    narration = tmp_path / "narration.wav"
    music = tmp_path / "music.wav"
    renderer._run([renderer.ffmpeg, "-y", "-f", "lavfi", "-i", "color=c=navy:s=640x360", "-frames:v", "1", str(image)], "fixture image")
    for path, frequency in ((narration, "440"), (music, "220")):
        renderer._run([renderer.ffmpeg, "-y", "-f", "lavfi", "-i", f"sine=frequency={frequency}:sample_rate=48000", "-t", "1", str(path)], "fixture audio")
    output = renderer.render(
        [RenderScene(image, narration, 1.0)],
        tmp_path / "mixed.mp4",
        background_music=music,
        music_volume=0.1,
        ducking=True,
        fade_duration=0.1,
    )
    metadata = renderer.probe(output)
    assert output.is_file()
    assert sum(stream["codec_type"] == "audio" for stream in metadata["streams"]) == 1


def test_music_is_ducked_under_narration() -> None:
    graph = FFmpegRenderer._music_filters(0.2, True, 1.0, 10.0)
    ducking = next(item for item in graph if "sidechaincompress" in item)
    # 음악이 압축 대상(첫 입력), 내레이션이 사이드체인(둘째 입력)이어야 한다.
    assert ducking.startswith("[bg][0:a]sidechaincompress")
    assert any(item.startswith("[0:a][bgducked]amix") for item in graph)
    plain = FFmpegRenderer._music_filters(0.2, False, 1.0, 10.0)
    assert any(item.startswith("[0:a][bg]amix") for item in plain)


def test_subtitle_text_with_percent_and_quotes_is_escaped(tmp_path: Path) -> None:
    renderer = FFmpegRenderer(timeout=60)
    image = tmp_path / "scene.png"
    narration = tmp_path / "narration.wav"
    renderer._run([renderer.ffmpeg, "-y", "-f", "lavfi", "-i", "color=c=black:s=640x360", "-frames:v", "1", str(image)], "fixture image")
    renderer._run([renderer.ffmpeg, "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "1", str(narration)], "fixture audio")
    output = renderer.render(
        [RenderScene(image, narration, 1.0)],
        tmp_path / "percent.mp4",
        subtitles=[SubtitleCue(0.1, 0.9, '100% 확실해요 "불"은 지혜: 사람의 것')],
    )
    assert output.is_file() and output.stat().st_size > 0


def test_multiline_subtitles_round_trip_and_render_as_stacked_lines(tmp_path: Path) -> None:
    cue = SubtitleCue(0.0, 2.0, "첫째 줄입니다.\n둘째 줄입니다.\n셋째 줄입니다.")
    path = write_srt([cue], tmp_path / "multi.srt", 2.0)
    assert "# " not in path.read_text(encoding="utf-8")
    parsed = FFmpegRenderer._read_srt(path)
    assert parsed == [cue]

    renderer = FFmpegRenderer(timeout=60)
    image = tmp_path / "scene.png"
    narration = tmp_path / "narration.wav"
    renderer._run([renderer.ffmpeg, "-y", "-f", "lavfi", "-i", "color=c=black:s=640x360", "-frames:v", "1", str(image)], "fixture image")
    renderer._run([renderer.ffmpeg, "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "2", str(narration)], "fixture audio")
    output = renderer.render([RenderScene(image, narration, 2.0)], tmp_path / "multi.mp4", subtitles=[cue])
    assert output.is_file() and output.stat().st_size > 0


def test_apostrophes_in_subtitles_do_not_break_the_filter_graph(tmp_path: Path) -> None:
    renderer = FFmpegRenderer(timeout=60)
    image = tmp_path / "scene.png"
    narration = tmp_path / "narration.wav"
    renderer._run([renderer.ffmpeg, "-y", "-f", "lavfi", "-i", "color=c=black:s=640x360", "-frames:v", "1", str(image)], "fixture image")
    renderer._run([renderer.ffmpeg, "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "2", str(narration)], "fixture audio")
    output = renderer.render(
        [RenderScene(image, narration, 2.0)],
        tmp_path / "apostrophe.mp4",
        subtitles=[SubtitleCue(0.1, 1.9, "그의 이름은 '먼저 생각하는 자'라는 뜻입니다, 그리고 더.")],
    )
    assert output.is_file() and output.stat().st_size > 0
