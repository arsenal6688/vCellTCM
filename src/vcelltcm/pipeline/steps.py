from __future__ import annotations

import json

import anndata as ad
import numpy as np
import pandas as pd

from ..config import PipelineConfig
from ..io.files import safe_json_dump
from ..preprocessing.baseline import build_baseline_states
from ..preprocessing.public_data import prepare_public_data
from ..reporting import render_cn_report
from ..tools.compounds import compute_compound_gpcr_scores, standardize_compounds
from ..tools.pathways import apply_compound_direction_to_pathway, average_pathway_vector, compute_pathway_scores
from ..tools.perturbation import generate_virtual_population_scvi, simulate_gpcr_overexpression
from ..tools.scoring import compute_damage_score, compute_rescue_score, vector_distance


def step01_prepare_public_data(cfg: PipelineConfig) -> None:
    prepare_public_data(cfg)


def step02_build_baseline_states(cfg: PipelineConfig) -> None:
    build_baseline_states(cfg)


def step03_generate_virtual_population_scvi(cfg: PipelineConfig) -> None:
    hfref = ad.read_h5ad(cfg.processed_dir / "hfref_expression.h5ad")
    hfref_df = pd.DataFrame(hfref.X, index=hfref.obs_names, columns=hfref.var_names)

    pop_df, backend_used = generate_virtual_population_scvi(
        hfref_expr=hfref_df,
        n_cells=cfg.params.n_virtual_cells,
        random_seed=cfg.params.random_seed,
    )
    pop_df.to_parquet(cfg.results_dir / "virtual_population.parquet", index=True)
    safe_json_dump({"virtual_population_backend": backend_used}, cfg.results_dir / "virtual_population_meta.json")


def step04_simulate_gpcr_overexpression_gears(cfg: PipelineConfig) -> None:
    pop_df = pd.read_parquet(cfg.results_dir / "virtual_population.parquet")
    pop_df.columns = [str(column).upper() for column in pop_df.columns]
    gpcr_targets = [gpcr.upper() for gpcr in cfg.params.gpcr_targets]

    per_gpcr, qc_rows = simulate_gpcr_overexpression(
        population=pop_df,
        gpcr_targets=gpcr_targets,
        fold_change=cfg.params.overexpression_fold_change,
        backend=cfg.params.perturbation_backend,
        random_seed=cfg.params.random_seed,
    )

    merged_rows = []
    for gpcr, frame in per_gpcr.items():
        temp = frame.copy()
        temp["gpcr_condition"] = gpcr
        temp["cell_id"] = temp.index
        merged_rows.append(temp.reset_index(drop=True))
    pd.concat(merged_rows, ignore_index=True).to_parquet(cfg.results_dir / "perturbed_population.parquet", index=False)

    qc_df = pd.DataFrame([result.__dict__ for result in qc_rows])
    qc_df["fc_threshold"] = cfg.params.perturb_success_fc_threshold
    qc_df["success"] = qc_df["fold_change"] >= cfg.params.perturb_success_fc_threshold
    qc_df.to_csv(cfg.results_dir / "perturb_qc.csv", index=False)


def step05_compute_damage_score(cfg: PipelineConfig) -> None:
    with (cfg.results_dir / "baseline_states.json").open("r", encoding="utf-8") as handle:
        baseline = json.load(handle)
    disease = baseline["disease_vector"]
    healthy = baseline["healthy_vector"]

    with (cfg.processed_dir / "energy_gene_sets.json").open("r", encoding="utf-8") as handle:
        gene_sets = json.load(handle)

    perturbed = pd.read_parquet(cfg.results_dir / "perturbed_population.parquet")
    gpcr_list = sorted(perturbed["gpcr_condition"].unique())

    rows = []
    for gpcr in gpcr_list:
        subset = perturbed[perturbed["gpcr_condition"] == gpcr].drop(columns=["gpcr_condition", "cell_id"], errors="ignore")
        subset.columns = [str(column).upper() for column in subset.columns]
        pathway_scores = compute_pathway_scores(subset, gene_sets, prefer_decoupler=True)
        vector = average_pathway_vector(pathway_scores)
        damage = compute_damage_score(disease, healthy, vector, metric=cfg.params.damage_distance_metric)
        rows.append(
            {
                "gpcr": gpcr,
                "damage_score": damage,
                "distance_perturbed_to_healthy": vector_distance(vector, healthy, cfg.params.damage_distance_metric),
                "distance_disease_to_healthy": vector_distance(disease, healthy, cfg.params.damage_distance_metric),
                "pathway_vector_json": json.dumps(vector, ensure_ascii=False),
            }
        )
    pd.DataFrame(rows).sort_values("damage_score", ascending=False).reset_index(drop=True).to_csv(
        cfg.results_dir / "gpcr_damage_scores.csv",
        index=False,
    )


def step06_select_high_damage_gpcr(cfg: PipelineConfig) -> None:
    damage = pd.read_csv(cfg.results_dir / "gpcr_damage_scores.csv")
    selected = damage.head(cfg.params.top_damage_gpcr_k).copy()
    selected["selection_reason"] = "high_damage_score"
    selected.to_csv(cfg.results_dir / "priority_gpcr.csv", index=False)


def step07_standardize_compounds_rdkit(cfg: PipelineConfig) -> None:
    compounds = pd.read_parquet(cfg.processed_dir / "compounds_raw.parquet")
    cleaned = standardize_compounds(compounds)
    cleaned.to_parquet(cfg.results_dir / "compounds_clean.parquet", index=False)
    safe_json_dump(
        {
            "input_n": int(len(compounds)),
            "clean_n": int(len(cleaned)),
            "success_rate": float(len(cleaned) / max(len(compounds), 1)),
        },
        cfg.results_dir / "compound_clean_summary.json",
    )


def step08_virtual_screen_priority_gpcr_vina(cfg: PipelineConfig) -> None:
    cleaned = pd.read_parquet(cfg.results_dir / "compounds_clean.parquet")
    priority = pd.read_csv(cfg.results_dir / "priority_gpcr.csv")
    gpcrs = priority["gpcr"].astype(str).str.upper().tolist()

    known_path = cfg.raw_dir / cfg.paths.known_ligands
    known = pd.read_csv(known_path) if known_path.exists() else None
    if known is not None and "gpcr" in known.columns:
        known["gpcr"] = known["gpcr"].astype(str).str.upper()

    scores = compute_compound_gpcr_scores(
        compounds_clean=cleaned,
        priority_gpcr=gpcrs,
        known_ligands=known,
        receptor_structures_dir=cfg.receptor_structures_dir,
        vina_exhaustiveness=cfg.params.vina_exhaustiveness,
        vina_num_modes=cfg.params.vina_num_modes,
    )
    scores.to_csv(cfg.results_dir / "compound_gpcr_effect_scores.csv", index=False)


def step09_apply_compound_and_resimulate(cfg: PipelineConfig) -> None:
    damage = pd.read_csv(cfg.results_dir / "gpcr_damage_scores.csv")
    screen = pd.read_csv(cfg.results_dir / "compound_gpcr_effect_scores.csv")

    with (cfg.results_dir / "baseline_states.json").open("r", encoding="utf-8") as handle:
        baseline = json.load(handle)
    healthy = baseline["healthy_vector"]

    damage_map = {row["gpcr"]: json.loads(row["pathway_vector_json"]) for _, row in damage.iterrows()}

    selected_rows = []
    for gpcr, group in screen.groupby("gpcr"):
        use = group.sort_values("gpcr_effect_score", ascending=False).head(cfg.params.rescue_apply_topn_per_gpcr).copy()
        perturbed_vector = damage_map.get(gpcr)
        if perturbed_vector is None:
            continue
        for _, row in use.iterrows():
            direction = float(np.clip(row["gpcr_effect_score"], -1.0, 1.0))
            treated_vector = apply_compound_direction_to_pathway(
                pathway_vector=perturbed_vector,
                direction=direction,
                scale=cfg.params.compound_direction_scale,
            )
            selected_rows.append(
                {
                    "gpcr": gpcr,
                    "compound_id": row["compound_id"],
                    "name": row["name"],
                    "gpcr_effect_score": row["gpcr_effect_score"],
                    "perturbed_vector_json": json.dumps(perturbed_vector, ensure_ascii=False),
                    "treated_vector_json": json.dumps(treated_vector, ensure_ascii=False),
                    "healthy_vector_json": json.dumps(healthy, ensure_ascii=False),
                }
            )
    pd.DataFrame(selected_rows).to_csv(cfg.results_dir / "treated_states.csv", index=False)


def step10_compute_rescue_score(cfg: PipelineConfig) -> None:
    treated = pd.read_csv(cfg.results_dir / "treated_states.csv")
    rows = []
    for _, row in treated.iterrows():
        rescue = compute_rescue_score(
            perturbed=json.loads(row["perturbed_vector_json"]),
            healthy=json.loads(row["healthy_vector_json"]),
            treated=json.loads(row["treated_vector_json"]),
            metric=cfg.params.rescue_distance_metric,
        )
        rows.append(
            {
                "gpcr": row["gpcr"],
                "compound_id": row["compound_id"],
                "name": row["name"],
                "gpcr_effect_score": row["gpcr_effect_score"],
                "rescue_score": rescue,
            }
        )
    pd.DataFrame(rows).sort_values(["gpcr", "rescue_score"], ascending=[True, False]).reset_index(drop=True).to_csv(
        cfg.results_dir / "compound_rescue_scores.csv",
        index=False,
    )


def step11_build_evidence_chain(cfg: PipelineConfig) -> None:
    damage = pd.read_csv(cfg.results_dir / "gpcr_damage_scores.csv")
    rescue = pd.read_csv(cfg.results_dir / "compound_rescue_scores.csv")
    qc = pd.read_csv(cfg.results_dir / "perturb_qc.csv")

    evidence = {"metadata": cfg.metadata, "damage_to_rescue": []}
    for _, damage_row in damage.iterrows():
        gpcr = damage_row["gpcr"]
        rescue_top = rescue[rescue["gpcr"] == gpcr].head(cfg.params.top_compounds_k)
        qc_rows = qc[qc["gpcr"] == gpcr].head(1).to_dict(orient="records")
        evidence["damage_to_rescue"].append(
            {
                "gpcr": gpcr,
                "damage_score": float(damage_row["damage_score"]),
                "perturb_qc": qc_rows[0] if qc_rows else {},
                "top_compounds": rescue_top.to_dict(orient="records"),
            }
        )

    safe_json_dump(evidence, cfg.results_dir / "evidence_chain.json")
    rescue.sort_values("rescue_score", ascending=False).groupby("gpcr").head(cfg.params.top_compounds_k).reset_index(drop=True).to_csv(
        cfg.results_dir / "validated_hits.csv",
        index=False,
    )


def step12_generate_cn_report(cfg: PipelineConfig) -> None:
    damage = pd.read_csv(cfg.results_dir / "gpcr_damage_scores.csv")
    rescue = pd.read_csv(cfg.results_dir / "compound_rescue_scores.csv")
    validated = pd.read_csv(cfg.results_dir / "validated_hits.csv")
    render_cn_report(
        out_path=cfg.results_dir / "report_cn.html",
        metadata=cfg.metadata,
        damage_df=damage.head(10),
        rescue_df=rescue.head(20),
        validated_df=validated.head(20),
        evidence_path=cfg.results_dir / "evidence_chain.json",
        template_dir=cfg.templates_dir if cfg.templates_dir.exists() else None,
    )
