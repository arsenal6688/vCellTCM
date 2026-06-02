from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd


@dataclass
class PerturbationResult:
    gpcr: str
    fold_change: float
    success: bool
    pathway_proxy_delta: float


RULE_PATHWAY_WEIGHTS = {
    "ADRB1": 0.18,
    "AGTR1": 0.26,
    "ADORA1": 0.15,
}


def generate_virtual_population_scvi(hfref_expr: pd.DataFrame, n_cells: int, random_seed: int) -> Tuple[pd.DataFrame, str]:
    np.random.seed(random_seed)
    try:
        import anndata as ad  # type: ignore
        import scvi  # type: ignore

        adata = ad.AnnData(hfref_expr.values.astype(np.float32))
        adata.obs_names = hfref_expr.index.astype(str)
        adata.var_names = hfref_expr.columns.astype(str)
        scvi.model.SCVI.setup_anndata(adata)
        model = scvi.model.SCVI(adata, n_latent=16)
        model.train(max_epochs=80, plan_kwargs={"lr": 1e-3})
        synthetic = model.posterior_predictive_sample(adata=adata, n_samples=1)
        if isinstance(synthetic, dict):
            synthetic = next(iter(synthetic.values()))
        array = np.array(synthetic).squeeze()
        if array.ndim == 1:
            array = array.reshape(1, -1)
        base = pd.DataFrame(array, columns=hfref_expr.columns)
        if len(base) < n_cells:
            base = base.sample(n=n_cells, replace=True, random_state=random_seed)
        else:
            base = base.sample(n=n_cells, random_state=random_seed)
        base.index = [f"virt_{i:05d}" for i in range(len(base))]
        return base, "scvi"
    except Exception:
        boot = hfref_expr.sample(n=n_cells, replace=True, random_state=random_seed).copy()
        noise = np.random.normal(0, 0.05, size=boot.shape)
        boot = (boot.values.astype(float) * (1.0 + noise)).clip(min=0.0)
        df = pd.DataFrame(boot, columns=hfref_expr.columns, index=[f"virt_{i:05d}" for i in range(n_cells)])
        return df, "bootstrap_fallback"


def _try_gears_overexpression(population: pd.DataFrame, gpcr: str, fold_change: float, random_seed: int) -> pd.DataFrame | None:
    try:
        import gears  # type: ignore  # noqa: F401
    except Exception:
        return None

    np.random.seed(random_seed)
    output = population.copy()
    if gpcr not in output.columns:
        return None
    output[gpcr] = output[gpcr] * fold_change
    scale = RULE_PATHWAY_WEIGHTS.get(gpcr, 0.1)
    for column in output.columns:
        if column == gpcr:
            continue
        output[column] = (output[column] * (1.0 + np.random.normal(0, scale * 0.05, size=len(output)))).clip(lower=0.0)
    return output


def simulate_gpcr_overexpression(
    population: pd.DataFrame,
    gpcr_targets: List[str],
    fold_change: float,
    backend: str,
    random_seed: int,
) -> Tuple[Dict[str, pd.DataFrame], List[PerturbationResult]]:
    np.random.seed(random_seed)
    per_gpcr: Dict[str, pd.DataFrame] = {}
    qc_rows: List[PerturbationResult] = []

    for gpcr in gpcr_targets:
        if backend == "gears":
            perturbed = _try_gears_overexpression(population, gpcr, fold_change, random_seed)
            backend_used = "gears_proxy" if perturbed is not None else "rule"
        else:
            perturbed = None
            backend_used = "rule"

        if perturbed is None:
            perturbed = population.copy()
            if gpcr not in perturbed.columns:
                perturbed[gpcr] = np.random.uniform(0.05, 0.15, size=len(perturbed))
            perturbed[gpcr] = perturbed[gpcr] * fold_change
            scale = RULE_PATHWAY_WEIGHTS.get(gpcr, 0.1)
            for column in perturbed.columns:
                if column == gpcr:
                    continue
                if column.startswith("MT-") or column in {"AMPK", "PPARGC1A", "CPT1B", "PDK4"}:
                    perturbed[column] = (perturbed[column] * (1.0 + scale)).clip(lower=0.0)

        observed_fc = float((perturbed[gpcr].mean() + 1e-8) / (population[gpcr].mean() + 1e-8)) if gpcr in population.columns else fold_change
        qc_rows.append(
            PerturbationResult(
                gpcr=gpcr,
                fold_change=observed_fc,
                success=observed_fc >= fold_change * 0.8,
                pathway_proxy_delta=float(RULE_PATHWAY_WEIGHTS.get(gpcr, 0.1)),
            )
        )
        perturbed.attrs = {"backend_used": backend_used}
        per_gpcr[gpcr] = perturbed
    return per_gpcr, qc_rows
