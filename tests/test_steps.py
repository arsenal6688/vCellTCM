from __future__ import annotations

from pathlib import Path

import pandas as pd

from vcelltcm.config import load_config
from vcelltcm.pipeline.steps import step01_prepare_public_data, step02_build_baseline_states


def test_step01_prepare_public_data(sample_workspace: Path) -> None:
    cfg = load_config(project_root=sample_workspace)
    step01_prepare_public_data(cfg)
    assert (cfg.processed_dir / "hfref_expression.h5ad").exists()
    assert (cfg.processed_dir / "gpcr_panel.parquet").exists()


def test_step02_build_baseline_states(sample_workspace: Path) -> None:
    cfg = load_config(project_root=sample_workspace)
    step01_prepare_public_data(cfg)
    step02_build_baseline_states(cfg)
    baseline = cfg.results_dir / "baseline_states.json"
    assert baseline.exists()
    assert pd.read_csv(cfg.results_dir / "hfref_pathway_scores.csv").shape[0] > 0
