from __future__ import annotations

from vcelltcm._resources import get_default_config_text, get_template_text


def test_bundled_resources_are_readable() -> None:
    assert "project_name" in get_default_config_text()
    assert "damage_top" in get_template_text()
