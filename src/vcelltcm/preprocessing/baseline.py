from __future__ import annotations

import json

import anndata as ad
import pandas as pd

from ..config import PipelineConfig
from ..io.files import safe_json_dump
from ..tools.pathways import average_pathway_vector, compute_pathway_scores
from ..tools.scoring import vector_distance


def build_baseline_states(cfg: PipelineConfig) -> None:
    hfref = ad.read_h5ad(cfg.processed_dir / "hfref_expression.h5ad")
    healthy = ad.read_h5ad(cfg.processed_dir / "healthy_expression.h5ad")

    hfref_df = pd.DataFrame(hfref.X, index=hfref.obs_names, columns=hfref.var_names)
    healthy_df = pd.DataFrame(healthy.X, index=healthy.obs_names, columns=healthy.var_names)

    with (cfg.processed_dir / "energy_gene_sets.json").open("r", encoding="utf-8") as handle:
        gene_sets = json.load(handle)

    hfref_scores = compute_pathway_scores(hfref_df, gene_sets, prefer_decoupler=True)
    healthy_scores = compute_pathway_scores(healthy_df, gene_sets, prefer_decoupler=True)

    disease_vec = average_pathway_vector(hfref_scores)
    healthy_vec = average_pathway_vector(healthy_scores)
    baseline_distance = vector_distance(disease_vec, healthy_vec, cfg.params.damage_distance_metric)

    payload = {
        "disease_vector": disease_vec,
        "healthy_vector": healthy_vec,
        "baseline_distance": baseline_distance,
        "pathways": list(disease_vec.keys()),
    }
    safe_json_dump(payload, cfg.results_dir / "baseline_states.json")
    hfref_scores.to_csv(cfg.results_dir / "hfref_pathway_scores.csv", index=True)
    healthy_scores.to_csv(cfg.results_dir / "healthy_pathway_scores.csv", index=True)
