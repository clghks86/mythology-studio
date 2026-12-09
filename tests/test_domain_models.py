from datetime import datetime

import pytest
from pydantic import ValidationError

from mythology_studio.domain import Character, Episode, Scene, WorkflowStatus


def test_models_accept_valid_episode_data() -> None:
    scene = Scene(
        scene_number=1,
        duration=7.5,
        narration="헤라클레스가 길을 떠났습니다.",
        dialogue=["어디로 가야 하지?"],
        image_prompt="storybook illustration of a Greek hero on a road",
    )
    episode = Episode(
        title="헤라클레스의 첫 모험",
        synopsis="영웅이 첫 임무를 시작하는 이야기입니다.",
        status=WorkflowStatus.SCRIPT_REVIEW,
        scenes=[scene],
        characters=[Character(name="헤라클레스", visual_description="강인한 젊은 영웅")],
    )

    assert episode.scenes[0].duration == 7.5
    assert episode.status is WorkflowStatus.SCRIPT_REVIEW


@pytest.mark.parametrize(
    "payload",
    [
        {"synopsis": "설명"},
        {"title": "제목"},
    ],
)
def test_episode_rejects_missing_required_fields(payload: dict[str, str]) -> None:
    with pytest.raises(ValidationError):
        Episode(**payload)


@pytest.mark.parametrize("duration", [0, -1, -0.1])
def test_scene_rejects_non_positive_duration(duration: float) -> None:
    with pytest.raises(ValidationError):
        Scene(
            scene_number=1,
            duration=duration,
            narration="내레이션",
            image_prompt="이미지 프롬프트",
        )


def test_episode_json_round_trip() -> None:
    episode = Episode(
        title="오르페우스",
        synopsis="잃어버린 사랑을 되찾으려는 이야기입니다.",
        scenes=[
            Scene(
                scene_number=1,
                duration=4,
                narration="오르페우스가 노래했습니다.",
                image_prompt="illustrated ancient Greek underworld",
            )
        ],
        created_at=datetime(2026, 1, 1, 12, 0),
        updated_at=datetime(2026, 1, 1, 12, 0),
    )

    restored = Episode.model_validate_json(episode.model_dump_json())

    assert restored == episode
    assert restored.scenes[0].status is WorkflowStatus.DRAFT
