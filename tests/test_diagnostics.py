from mythology_studio.diagnostics import check_media_tools


def test_media_tools_distinguish_missing_binaries() -> None:
    statuses = check_media_tools("definitely-missing-ffmpeg", "definitely-missing-ffprobe")
    assert [status.available for status in statuses] == [False, False]


def test_media_tools_find_known_executable() -> None:
    statuses = check_media_tools("sh", "sh")
    assert all(status.available for status in statuses)
