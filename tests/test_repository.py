from uuid import uuid4

import pytest

from mythology_studio.domain import Episode, Scene
from mythology_studio.infrastructure.database import DatabaseError, NotFoundError, SQLiteRepository


def make_episode() -> Episode:
    return Episode(title="아리아드네의 실", synopsis="미로를 빠져나오는 이야기입니다.")


def test_episode_and_scene_crud_persists_after_restart(tmp_path) -> None:
    database_path = tmp_path / "studio.sqlite3"
    episode = make_episode()
    scene = Scene(scene_number=1, duration=5, narration="테세우스가 길을 찾았습니다.", image_prompt="a maze")

    with SQLiteRepository(database_path) as repository:
        repository.create_episode(episode)
        repository.create_scene(episode.id, scene)
        assert repository.get_episode(episode.id).scenes == [scene]
        changed = scene.model_copy(update={"narration": "실이 빛났습니다."})
        repository.update_scene(changed)
        assert repository.get_scene(scene.id).narration == "실이 빛났습니다."

    with SQLiteRepository(database_path) as repository:
        restored = repository.get_episode(episode.id)
        assert restored.title == episode.title
        assert restored.scenes[0].narration == "실이 빛났습니다."
        repository.delete_scene(scene.id)
        repository.delete_episode(episode.id)
        with pytest.raises(NotFoundError):
            repository.get_episode(episode.id)


def test_failed_scene_insert_rolls_back_the_episode_row(tmp_path) -> None:
    database_path = tmp_path / "studio.sqlite3"
    first = Scene(scene_number=1, duration=5, narration="첫 장면", image_prompt="first")
    duplicate_number = Scene(scene_number=1, duration=5, narration="번호 중복", image_prompt="dup")
    episode = make_episode().model_copy(update={"scenes": [first, duplicate_number]})

    with SQLiteRepository(database_path) as repository:
        with pytest.raises(DatabaseError):
            repository.create_episode(episode)
        # 같은 트랜잭션이므로 episode 행도 함께 롤백되어야 한다.
        with pytest.raises(NotFoundError):
            repository.get_episode(episode.id)

        retry = episode.model_copy(update={"scenes": [first]})
        repository.create_episode(retry)
        assert repository.get_episode(episode.id).scenes == [first]


def test_duplicate_ids_and_invalid_foreign_keys_are_rejected(tmp_path) -> None:
    episode = make_episode()
    scene = Scene(scene_number=1, duration=5, narration="내레이션", image_prompt="maze")
    with SQLiteRepository(tmp_path / "studio.sqlite3") as repository:
        repository.create_episode(episode)
        with pytest.raises(DatabaseError):
            repository.create_episode(episode)
        with pytest.raises(DatabaseError):
            repository.create_scene(uuid4(), scene)
