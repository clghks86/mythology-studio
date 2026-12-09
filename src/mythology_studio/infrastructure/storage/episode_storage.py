"""Filesystem storage for episode outputs and their manifest."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID


class StorageError(Exception):
    """Base error for episode storage operations."""


class InvalidAssetPathError(StorageError):
    """Raised when an asset path escapes the episode directory."""


class AssetNotFoundError(StorageError):
    """Raised when a requested asset does not exist."""


class EpisodeStorage:
    """Create episode directories and maintain a checksum manifest."""

    SUBDIRECTORIES = ("script", "storyboard", "images", "audio", "subtitles", "render", "metadata")
    MANIFEST_NAME = "manifest.json"

    def __init__(self, episodes_root: Path | str) -> None:
        self.root = Path(episodes_root)

    def create_episode(self, episode_id: UUID | str) -> Path:
        episode_dir = self._episode_dir(episode_id)
        episode_dir.mkdir(parents=True, exist_ok=True)
        for name in self.SUBDIRECTORIES:
            (episode_dir / name).mkdir(exist_ok=True)
        manifest = episode_dir / self.MANIFEST_NAME
        if not manifest.exists():
            self._write_manifest(episode_dir, {"episode_id": str(episode_id), "files": []})
        return episode_dir

    def register_file(self, episode_id: UUID | str, file_path: Path | str) -> dict[str, str | int]:
        episode_dir = self.create_episode(episode_id)
        path = self._safe_path(episode_dir, file_path)
        if not path.is_file():
            raise AssetNotFoundError(f"Asset file does not exist: {file_path}")
        entry = {"path": path.relative_to(episode_dir).as_posix(), "checksum": self._checksum(path), "size": path.stat().st_size}
        manifest = self._read_manifest(episode_dir)
        manifest["files"] = [item for item in manifest["files"] if item["path"] != entry["path"]]
        manifest["files"].append(entry)
        manifest["updated_at"] = datetime.now(timezone.utc).isoformat()
        self._write_manifest(episode_dir, manifest)
        return entry

    def get_file(self, episode_id: UUID | str, file_path: Path | str) -> dict[str, str | int]:
        episode_dir = self._episode_dir(episode_id)
        path = self._safe_path(episode_dir, file_path)
        if not path.is_file():
            raise AssetNotFoundError(f"Asset file does not exist: {file_path}")
        relative = path.relative_to(episode_dir).as_posix()
        for entry in self._read_manifest(episode_dir).get("files", []):
            if entry["path"] == relative:
                return entry
        raise AssetNotFoundError(f"Asset is not registered: {file_path}")

    def read_manifest(self, episode_id: UUID | str) -> dict:
        return self._read_manifest(self._episode_dir(episode_id))

    def _episode_dir(self, episode_id: UUID | str) -> Path:
        name = str(episode_id)
        if not name or Path(name).name != name or name in {".", ".."}:
            raise InvalidAssetPathError(f"Invalid episode identifier: {episode_id}")
        return self.root / name

    @staticmethod
    def _safe_path(episode_dir: Path, file_path: Path | str) -> Path:
        raw_path = Path(file_path)
        if raw_path.is_absolute():
            raise InvalidAssetPathError("Asset path must be relative")
        candidate = (episode_dir / raw_path).resolve()
        try:
            candidate.relative_to(episode_dir.resolve())
        except ValueError as exc:
            raise InvalidAssetPathError(f"Asset path escapes episode directory: {file_path}") from exc
        return candidate

    @staticmethod
    def _checksum(path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    def _read_manifest(self, episode_dir: Path) -> dict:
        manifest = episode_dir / self.MANIFEST_NAME
        if not manifest.is_file():
            raise AssetNotFoundError(f"Manifest does not exist: {manifest}")
        return json.loads(manifest.read_text(encoding="utf-8"))

    @staticmethod
    def _write_manifest(episode_dir: Path, data: dict) -> None:
        manifest = episode_dir / EpisodeStorage.MANIFEST_NAME
        temporary = manifest.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temporary.replace(manifest)
