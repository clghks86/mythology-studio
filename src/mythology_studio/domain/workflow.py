"""Workflow states used by the episode production pipeline."""

from enum import StrEnum


class WorkflowStatus(StrEnum):
    """Lifecycle states for an episode or production asset."""

    DRAFT = "DRAFT"
    RESEARCHING = "RESEARCHING"
    SCRIPT_REVIEW = "SCRIPT_REVIEW"
    SCRIPT_APPROVED = "SCRIPT_APPROVED"
    STORYBOARD_READY = "STORYBOARD_READY"
    ASSET_GENERATING = "ASSET_GENERATING"
    ASSET_REVIEW = "ASSET_REVIEW"
    ASSET_APPROVED = "ASSET_APPROVED"
    RENDERING = "RENDERING"
    FINAL_REVIEW = "FINAL_REVIEW"
    APPROVED = "APPROVED"
    PUBLISHED = "PUBLISHED"
    FAILED = "FAILED"
