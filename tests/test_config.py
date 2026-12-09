from pathlib import Path

from mythology_studio.config import Settings


def test_settings_have_local_defaults() -> None:
    settings = Settings()
    assert settings.episodes_dir == Path("episodes")
    assert settings.database_path == Path("episodes/mythology_studio.sqlite3")
    assert settings.ffmpeg_binary == "ffmpeg"
    assert settings.ffprobe_binary == "ffprobe"
