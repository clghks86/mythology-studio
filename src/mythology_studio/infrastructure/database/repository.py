"""SQLite repository and schema migrations for the M1 persistence layer."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import UUID

from ...domain import Episode, Scene


class DatabaseError(RuntimeError):
    """Raised when a persistence operation cannot be completed."""


class NotFoundError(DatabaseError):
    """Raised when the requested record does not exist."""


SCHEMA_MIGRATIONS = (
    """
    CREATE TABLE IF NOT EXISTS episodes (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        synopsis TEXT NOT NULL,
        status TEXT NOT NULL,
        metadata TEXT NOT NULL,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS scenes (
        id TEXT PRIMARY KEY,
        episode_id TEXT NOT NULL REFERENCES episodes(id) ON DELETE CASCADE,
        scene_number INTEGER NOT NULL,
        duration REAL NOT NULL,
        narration TEXT NOT NULL,
        dialogue TEXT NOT NULL,
        image_prompt TEXT NOT NULL,
        status TEXT NOT NULL,
        metadata TEXT NOT NULL,
        UNIQUE (episode_id, scene_number)
    );
    CREATE TABLE IF NOT EXISTS jobs (
        id TEXT PRIMARY KEY,
        episode_id TEXT NOT NULL REFERENCES episodes(id) ON DELETE CASCADE,
        scene_id TEXT REFERENCES scenes(id) ON DELETE CASCADE,
        job_type TEXT NOT NULL,
        status TEXT NOT NULL,
        attempts INTEGER NOT NULL DEFAULT 0,
        error TEXT
    );
    CREATE TABLE IF NOT EXISTS approvals (
        id TEXT PRIMARY KEY,
        episode_id TEXT NOT NULL REFERENCES episodes(id) ON DELETE CASCADE,
        stage TEXT NOT NULL,
        decision TEXT NOT NULL,
        note TEXT,
        created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS assets (
        id TEXT PRIMARY KEY,
        episode_id TEXT NOT NULL REFERENCES episodes(id) ON DELETE CASCADE,
        scene_id TEXT REFERENCES scenes(id) ON DELETE CASCADE,
        type TEXT NOT NULL,
        path TEXT NOT NULL,
        checksum TEXT,
        metadata TEXT NOT NULL
    );
    """,
)


class SQLiteRepository:
    """Repository for episodes and scenes backed by a local SQLite database."""

    def __init__(self, database_path: Path | str) -> None:
        self.database_path = Path(database_path)
        if str(self.database_path) != ":memory:":
            self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(self.database_path)
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._migrate()

    def close(self) -> None:
        self._connection.close()

    def __enter__(self) -> "SQLiteRepository":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _migrate(self) -> None:
        with self._connection:
            self._connection.execute(
                "CREATE TABLE IF NOT EXISTS schema_version (version INTEGER NOT NULL)"
            )
            version_row = self._connection.execute(
                "SELECT version FROM schema_version LIMIT 1"
            ).fetchone()
            version = int(version_row[0]) if version_row else 0
            for next_version, migration in enumerate(SCHEMA_MIGRATIONS, start=1):
                if next_version > version:
                    self._connection.executescript(migration)
                    self._connection.execute("DELETE FROM schema_version")
                    self._connection.execute(
                        "INSERT INTO schema_version(version) VALUES (?)", (next_version,)
                    )

    @staticmethod
    def _json(value: Any) -> str:
        return json.dumps(value, ensure_ascii=False, sort_keys=True)

    @staticmethod
    def _datetime(value: str) -> datetime:
        return datetime.fromisoformat(value)

    def create_episode(self, episode: Episode) -> Episode:
        """Insert an episode and its scenes in one transaction.

        If any scene insert fails, the episode row is rolled back with it so a
        partially written episode can never be observed.
        """
        try:
            with self._connection:
                self._connection.execute(
                    "INSERT INTO episodes VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (str(episode.id), episode.title, episode.synopsis, episode.status.value,
                     self._json(episode.metadata), episode.created_at.isoformat(), episode.updated_at.isoformat()),
                )
                for scene in episode.scenes:
                    self._insert_scene(episode.id, scene)
        except sqlite3.IntegrityError as error:
            raise DatabaseError(
                f"episode {episode.id} or one of its scenes is duplicated or invalid"
            ) from error
        return episode

    def get_episode(self, episode_id: UUID) -> Episode:
        row = self._connection.execute("SELECT * FROM episodes WHERE id = ?", (str(episode_id),)).fetchone()
        if row is None:
            raise NotFoundError(f"episode {episode_id} was not found")
        scenes = [self._scene_from_row(item) for item in self._connection.execute(
            "SELECT * FROM scenes WHERE episode_id = ? ORDER BY scene_number", (str(episode_id),)
        )]
        return Episode(id=UUID(row["id"]), title=row["title"], synopsis=row["synopsis"],
                       status=row["status"], metadata=json.loads(row["metadata"]),
                       created_at=self._datetime(row["created_at"]), updated_at=self._datetime(row["updated_at"]),
                       scenes=scenes)

    def update_episode(self, episode: Episode) -> Episode:
        try:
            with self._connection:
                result = self._connection.execute(
                    "UPDATE episodes SET title=?, synopsis=?, status=?, metadata=?, updated_at=? WHERE id=?",
                    (episode.title, episode.synopsis, episode.status.value, self._json(episode.metadata),
                     episode.updated_at.isoformat(), str(episode.id)),
                )
                if result.rowcount == 0:
                    raise NotFoundError(f"episode {episode.id} was not found")
        except sqlite3.IntegrityError as error:
            raise DatabaseError(f"episode {episode.id} is invalid") from error
        return episode

    def delete_episode(self, episode_id: UUID) -> None:
        with self._connection:
            result = self._connection.execute("DELETE FROM episodes WHERE id=?", (str(episode_id),))
            if result.rowcount == 0:
                raise NotFoundError(f"episode {episode_id} was not found")

    def _insert_scene(self, episode_id: UUID, scene: Scene) -> None:
        """Insert one scene row; the caller owns the surrounding transaction."""
        self._connection.execute(
            "INSERT INTO scenes VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (str(scene.id), str(episode_id), scene.scene_number, scene.duration, scene.narration,
             self._json(scene.dialogue), scene.image_prompt, scene.status.value, self._json(scene.metadata)),
        )

    def create_scene(self, episode_id: UUID, scene: Scene) -> Scene:
        try:
            with self._connection:
                self._insert_scene(episode_id, scene)
        except sqlite3.IntegrityError as error:
            raise DatabaseError(f"scene {scene.id} is duplicated or references an unknown episode") from error
        return scene

    def get_scene(self, scene_id: UUID) -> Scene:
        row = self._connection.execute("SELECT * FROM scenes WHERE id=?", (str(scene_id),)).fetchone()
        if row is None:
            raise NotFoundError(f"scene {scene_id} was not found")
        return self._scene_from_row(row)

    def update_scene(self, scene: Scene) -> Scene:
        with self._connection:
            result = self._connection.execute(
                "UPDATE scenes SET scene_number=?, duration=?, narration=?, dialogue=?, image_prompt=?, status=?, metadata=? WHERE id=?",
                (scene.scene_number, scene.duration, scene.narration, self._json(scene.dialogue), scene.image_prompt,
                 scene.status.value, self._json(scene.metadata), str(scene.id)),
            )
            if result.rowcount == 0:
                raise NotFoundError(f"scene {scene.id} was not found")
        return scene

    def delete_scene(self, scene_id: UUID) -> None:
        with self._connection:
            result = self._connection.execute("DELETE FROM scenes WHERE id=?", (str(scene_id),))
            if result.rowcount == 0:
                raise NotFoundError(f"scene {scene_id} was not found")

    @staticmethod
    def _scene_from_row(row: sqlite3.Row) -> Scene:
        return Scene(id=UUID(row["id"]), scene_number=row["scene_number"], duration=row["duration"],
                     narration=row["narration"], dialogue=json.loads(row["dialogue"]),
                     image_prompt=row["image_prompt"], status=row["status"], metadata=json.loads(row["metadata"]))
