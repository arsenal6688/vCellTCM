from __future__ import annotations

from pathlib import Path

from vcelltcm import load_config
from vcelltcm.config import write_default_config


def test_load_config_uses_project_root(sample_workspace: Path) -> None:
    config = sample_workspace / "config.yaml"
    config.write_text(
        "paths:\n  raw_dir: data/raw\n  processed_dir: data/processed\n  results_dir: results\n",
        encoding="utf-8",
    )
    cfg = load_config(config, project_root=sample_workspace)
    assert cfg.raw_dir == (sample_workspace / "data" / "raw").resolve()
    assert cfg.results_dir == (sample_workspace / "results").resolve()


def test_write_default_config(tmp_path: Path) -> None:
    output = write_default_config(tmp_path / "default.yaml")
    assert output.exists()
    assert "project_name" in output.read_text(encoding="utf-8")
