"""Character domain model."""

from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class Character(BaseModel):
    """A recurring character and its visual consistency information."""

    id: UUID = Field(default_factory=uuid4)
    name: str = Field(min_length=1)
    visual_description: str = Field(min_length=1)
    reference_asset_id: str | None = Field(default=None, min_length=1)
    metadata: dict[str, str] = Field(default_factory=dict)
