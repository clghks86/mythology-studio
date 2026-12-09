"""Scene domain model."""

from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from .workflow import WorkflowStatus


class Scene(BaseModel):
    """A storyboard scene with narration and visual-generation inputs."""

    id: UUID = Field(default_factory=uuid4)
    scene_number: int = Field(gt=0)
    duration: float = Field(gt=0)
    narration: str = Field(min_length=1)
    dialogue: list[str] = Field(default_factory=list)
    image_prompt: str = Field(min_length=1)
    status: WorkflowStatus = WorkflowStatus.DRAFT
    metadata: dict[str, str] = Field(default_factory=dict)
