import hashlib

import pytest

from mythology_studio.infrastructure.storage import AssetNotFoundError, EpisodeStorage, InvalidAssetPathError


def test_episode_structure_and_manifest_registration(tmp_path) -> None:
    storage = EpisodeStorage(tmp_path / "episodes")
    episode_dir = storage.create_episode("episode-001")
    for name in EpisodeStorage.SUBDIRECTORIES:
        assert (episode_dir / name).is_dir()
    asset = episode_dir / "images" / "scene-001.png"
    asset.write_bytes(b"sample image")
    entry = storage.register_file("episode-001", "images/scene-001.png")
    assert entry["path"] == "images/scene-001.png"
    assert entry["checksum"] == hashlib.sha256(b"sample image").hexdigest()
    assert storage.get_file("episode-001", "images/scene-001.png") == entry
    assert storage.read_manifest("episode-001")["files"] == [entry]


def test_invalid_paths_and_missing_files_are_rejected(tmp_path) -> None:
    storage = EpisodeStorage(tmp_path / "episodes")
    storage.create_episode("episode-001")
    with pytest.raises(InvalidAssetPathError):
        storage.register_file("episode-001", "../outside.txt")
    with pytest.raises(InvalidAssetPathError):
        storage.register_file("episode-001", "/tmp/outside.txt")
    with pytest.raises(AssetNotFoundError):
        storage.register_file("episode-001", "audio/missing.wav")
    with pytest.raises(AssetNotFoundError):
        storage.get_file("episode-001", "audio/missing.wav")
