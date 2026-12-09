"""FFprobe-backed validation for final videos and scene assets."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any, Callable

LOGGER = logging.getLogger(__name__)


class SceneStatus(StrEnum):
    SUCCESS = "success"
    FAILED = "failed"


@dataclass(frozen=True)
class CheckIssue:
    code: str
    message: str
    path: str | None = None
    retryable: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {"code": self.code, "message": self.message, "path": self.path, "retryable": self.retryable}


@dataclass
class CheckResult:
    valid: bool
    issues: list[CheckIssue] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {"valid": self.valid, "issues": [issue.as_dict() for issue in self.issues]}


@dataclass(frozen=True)
class VideoRequirements:
    width: int = 1920
    height: int = 1080
    frame_rate: float = 30.0
    video_codec: str = "h264"
    audio_codec: str = "aac"
    minimum_duration: float = 0.1


@dataclass
class SceneCheck:
    scene_number: int
    status: SceneStatus
    result: CheckResult

    def as_dict(self) -> dict[str, Any]:
        return {"scene_number": self.scene_number, "status": self.status.value, **self.result.as_dict()}


def _probe(probe: Callable[[Path], dict[str, Any]], path: Path, kind: str) -> tuple[dict[str, Any] | None, list[CheckIssue]]:
    if not path.is_file() or path.stat().st_size == 0:
        return None, [CheckIssue(f"{kind}_missing_or_empty", f"{kind} is missing or empty", str(path))]
    try:
        return probe(path), []
    except Exception as exc:  # FFprobeError is intentionally translated to structured output.
        return None, [CheckIssue(f"{kind}_corrupt", f"{kind} cannot be decoded: {exc}", str(path), retryable=True)]


def validate_media(path: Path | str, probe: Callable[[Path], dict[str, Any]], kind: str) -> CheckResult:
    """Validate that an image/audio file exists, is non-empty, and is decodable."""
    metadata, issues = _probe(probe, Path(path), kind)
    if metadata is not None and not metadata.get("streams"):
        issues.append(CheckIssue(f"{kind}_stream_missing", f"{kind} has no media stream", str(path), retryable=True))
    result = CheckResult(not issues, issues)
    if not result.valid:
        LOGGER.error("media validation failed: %s", json.dumps(result.as_dict(), ensure_ascii=False, sort_keys=True))
    return result


def validate_scene(image: Path | str, audio: Path | str, probe: Callable[[Path], dict[str, Any]], scene_number: int = 0) -> SceneCheck:
    issues = []
    image_result = validate_media(image, probe, "image")
    audio_result = validate_media(audio, probe, "audio")
    issues.extend(image_result.issues)
    issues.extend(audio_result.issues)
    result = CheckResult(not issues, issues)
    check = SceneCheck(scene_number, SceneStatus.SUCCESS if result.valid else SceneStatus.FAILED, result)
    LOGGER.info("scene validation: %s", json.dumps(check.as_dict(), ensure_ascii=False, sort_keys=True))
    return check


def validate_video(path: Path | str, probe: Callable[[Path], dict[str, Any]], requirements: VideoRequirements | None = None) -> CheckResult:
    requirements = requirements or VideoRequirements()
    media = Path(path)
    metadata, issues = _probe(probe, media, "video")
    if metadata is None:
        return CheckResult(False, issues)
    streams = metadata.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if video is None:
        issues.append(CheckIssue("video_stream_missing", "video stream is missing", str(media)))
    else:
        if (video.get("width"), video.get("height")) != (requirements.width, requirements.height):
            issues.append(CheckIssue("resolution_mismatch", f"expected {requirements.width}x{requirements.height}", str(media)))
        if video.get("codec_name") != requirements.video_codec:
            issues.append(CheckIssue("video_codec_mismatch", f"expected {requirements.video_codec}", str(media)))
        rate = video.get("r_frame_rate", "0/1")
        try:
            actual_rate = float(rate.split("/")[0]) / float(rate.split("/")[1])
        except (ValueError, ZeroDivisionError, AttributeError):
            actual_rate = 0.0
        if abs(actual_rate - requirements.frame_rate) > 0.01:
            issues.append(CheckIssue("frame_rate_mismatch", f"expected {requirements.frame_rate:g} fps", str(media)))
    if audio is None:
        issues.append(CheckIssue("audio_stream_missing", "audio stream is missing", str(media)))
    elif audio.get("codec_name") != requirements.audio_codec:
        issues.append(CheckIssue("audio_codec_mismatch", f"expected {requirements.audio_codec}", str(media)))
    try:
        duration = float(metadata.get("format", {}).get("duration", 0))
    except (TypeError, ValueError):
        duration = 0.0
    if duration < requirements.minimum_duration:
        issues.append(CheckIssue("duration_invalid", "video duration is missing or too short", str(media)))
    result = CheckResult(not issues, issues)
    if not result.valid:
        LOGGER.error("video validation failed: %s", json.dumps(result.as_dict(), ensure_ascii=False, sort_keys=True))
    return result
