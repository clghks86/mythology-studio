"""Episode domain model."""

from datetime import datetime
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from .character import Character
from .scene import Scene
from .workflow import WorkflowStatus


class Episode(BaseModel):
    """An episode containing characters and ordered scenes."""

    id: UUID = Field(default_factory=uuid4)
    title: str = Field(min_length=1)
    synopsis: str = Field(min_length=1)
    status: WorkflowStatus = WorkflowStatus.DRAFT
    scenes: list[Scene] = Field(default_factory=list)
    characters: list[Character] = Field(default_factory=list)
    metadata: dict[str, str] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
