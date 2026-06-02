from __future__ import annotations

from pathlib import Path

import typer

from .config import load_config
from .pipeline_steps import (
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

app = typer.Typer(help="vCellTCM CLI")

STEP_FUNCS = {
    "01": step01_prepare_public_data,
    "02": step02_build_baseline_states,
    "03": step03_generate_virtual_population_scvi,
    "04": step04_simulate_gpcr_overexpression_gears,
    "05": step05_compute_damage_score,
    "06": step06_select_high_damage_gpcr,
    "07": step07_standardize_compounds_rdkit,
    "08": step08_virtual_screen_priority_gpcr_vina,
    "09": step09_apply_compound_and_resimulate,
    "10": step10_compute_rescue_score,
    "11": step11_build_evidence_chain,
    "12": step12_generate_cn_report,
}


@app.command()
def run(step: str = typer.Argument(..., help="01..12 or all"), config: Path = typer.Option(..., "--config")) -> None:
    cfg = load_config(config)
    if step.lower() == "all":
        for k in [f"{i:02d}" for i in range(1, 13)]:
            typer.echo(f"[vCellTCM] running step {k}")
            STEP_FUNCS[k](cfg)
        typer.echo("[vCellTCM] done")
        return
    if step not in STEP_FUNCS:
        raise typer.BadParameter(f"Unknown step `{step}`")
    STEP_FUNCS[step](cfg)
    typer.echo(f"[vCellTCM] step {step} done")


if __name__ == "__main__":
    app()

