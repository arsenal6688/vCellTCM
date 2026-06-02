from __future__ import annotations

from collections import OrderedDict

from ..config import PipelineConfig
from .steps import (
    step01_prepare_public_data,
    step02_build_baseline_states,
    step03_generate_virtual_population_scvi,
    step04_simulate_gpcr_overexpression_gears,
    step05_compute_damage_score,
    step06_select_high_damage_gpcr,
    step07_standardize_compounds_rdkit,
    step08_virtual_screen_priority_gpcr_vina,
    step09_apply_compound_and_resimulate,
    step10_compute_rescue_score,
    step11_build_evidence_chain,
    step12_generate_cn_report,
)

STEP_FUNCTIONS = OrderedDict(
    [
        ("01", step01_prepare_public_data),
        ("02", step02_build_baseline_states),
        ("03", step03_generate_virtual_population_scvi),
        ("04", step04_simulate_gpcr_overexpression_gears),
        ("05", step05_compute_damage_score),
        ("06", step06_select_high_damage_gpcr),
        ("07", step07_standardize_compounds_rdkit),
        ("08", step08_virtual_screen_priority_gpcr_vina),
        ("09", step09_apply_compound_and_resimulate),
        ("10", step10_compute_rescue_score),
        ("11", step11_build_evidence_chain),
        ("12", step12_generate_cn_report),
    ]
)
STEP_ORDER = tuple(STEP_FUNCTIONS.keys())


def normalize_step(step: str) -> str:
    normalized = str(step).strip()
    if normalized.isdigit():
        normalized = f"{int(normalized):02d}"
    if normalized not in STEP_FUNCTIONS:
        raise ValueError(f"Unknown step `{step}`. Expected one of: {', '.join(STEP_ORDER)}")
    return normalized


def run_step(step: str, cfg: PipelineConfig) -> None:
    STEP_FUNCTIONS[normalize_step(step)](cfg)


def run_all_steps(cfg: PipelineConfig) -> None:
    for step in STEP_ORDER:
        STEP_FUNCTIONS[step](cfg)
