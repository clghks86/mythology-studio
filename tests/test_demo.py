from pathlib import Path

import pytest

from mythology_studio.demo import build_demo_episode


@pytest.mark.integration
def test_demo_episode_is_1080p_with_five_scenes(tmp_path: Path) -> None:
    output = build_demo_episode(tmp_path)
    assert output.is_file()
    assert output.name == "final.mp4"
    metadata = (output.parent.parent / "metadata" / "demo.json").read_text(encoding="utf-8")
    assert '"scene_count": 5' in metadata
    assert '"api_calls": 0' in metadata
