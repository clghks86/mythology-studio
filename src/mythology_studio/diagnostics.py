"""Checks for local tools required by the media pipeline."""

from dataclasses import dataclass
import shutil


@dataclass(frozen=True)
class ToolStatus:
    name: str
    executable: str
    available: bool
    path: str | None


def check_media_tools(ffmpeg: str = "ffmpeg", ffprobe: str = "ffprobe") -> list[ToolStatus]:
    """Return installation status for FFmpeg and FFprobe."""
    return [
        ToolStatus("FFmpeg", ffmpeg, bool(shutil.which(ffmpeg)), shutil.which(ffmpeg)),
        ToolStatus("FFprobe", ffprobe, bool(shutil.which(ffprobe)), shutil.which(ffprobe)),
    ]
