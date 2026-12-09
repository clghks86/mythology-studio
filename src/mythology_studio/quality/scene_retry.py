"""Bounded rerendering of failed scenes only."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

from .media_checker import CheckResult, SceneCheck, SceneStatus


def render_failed_scenes(
    scenes: Iterable[Any],
    checks: Iterable[SceneCheck],
    render_scene: Callable[[Any], None],
    max_retries: int = 2,
) -> list[SceneCheck]:
    """Rerender failed scene inputs at most ``max_retries`` times.

    Successful scenes are never passed to ``render_scene``.
    """
    if max_retries < 0:
        raise ValueError("max_retries must not be negative")
    scene_by_number = {getattr(scene, "scene_number", number): scene for number, scene in enumerate(scenes, 1)}
    results = []
    for check in checks:
        if check.status is SceneStatus.SUCCESS:
            results.append(check)
            continue
        scene = scene_by_number.get(check.scene_number)
        if scene is None:
            results.append(check)
            continue
        last = check
        for _ in range(max_retries):
            try:
                render_scene(scene)
                last = SceneCheck(check.scene_number, SceneStatus.SUCCESS, CheckResult(True))
                break
            except Exception as exc:
                from .media_checker import CheckIssue

                last = SceneCheck(
                    check.scene_number,
                    SceneStatus.FAILED,
                    CheckResult(False, [CheckIssue("render_failed", str(exc), retryable=True)]),
                )
        results.append(last)
    return results
