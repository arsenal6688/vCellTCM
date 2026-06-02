from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

import anndata as ad
import numpy as np
import pandas as pd

from .compound import compute_compound_gpcr_scores, standardize_compounds
from .config import PipelineConfig
from .io_utils import ensure_dirs, read_expression_csv, read_gene_sets_json, safe_json_dump, write_anndata_from_df
from .pathway import apply_compound_direction_to_pathway, average_pathway_vector, compute_pathway_scores
from .perturbation import generate_virtual_population_scvi, simulate_gpcr_overexpression
from .reporting import render_cn_report
from .scoring import compute_damage_score, compute_rescue_score, vector_distance


def _processed(cfg: PipelineConfig, name: str) -> Path:
    return cfg.processed_dir / name


def _results(cfg: PipelineConfig, name: str) -> Path:
    return cfg.results_dir / name


def step01_prepare_public_data(cfg: PipelineConfig) -> None:
    ensure_dirs(cfg.raw_dir, cfg.processed_dir, cfg.results_dir)

    hfref_path = cfg.raw_dir / cfg.paths.hfref_expression
    healthy_path = cfg.raw_dir / cfg.paths.healthy_expression
    gpcr_path = cfg.raw_dir / cfg.paths.gpcr_panel
    compounds_path = cfg.raw_dir / cfg.paths.compounds_raw
    geneset_path = cfg.raw_dir / cfg.paths.energy_gene_sets

    hfref_df = read_expression_csv(hfref_path)
    healthy_df = read_expression_csv(healthy_path)
    gpcr_df = pd.read_csv(gpcr_path)
    compounds_df = pd.read_csv(compounds_path)

    if "gene_symbol" not in gpcr_df.columns:
        if "gene" in gpcr_df.columns:
            gpcr_df = gpcr_df.rename(columns={"gene": "gene_symbol"})
        else:
            raise ValueError("gpcr_panel.csv must include `gene_symbol`.")
    gpcr_df["gene_symbol"] = gpcr_df["gene_symbol"].astype(str).str.upper()
    compounds_df.columns = [c.strip().lower() for c in compounds_df.columns]

    write_anndata_from_df(hfref_df, _processed(cfg, "hfref_expression.h5ad"))
    write_anndata_from_df(healthy_df, _processed(cfg, "healthy_expression.h5ad"))
    gpcr_df.to_parquet(_processed(cfg, "gpcr_panel.parquet"), index=False)
    compounds_df.to_parquet(_processed(cfg, "compounds_raw.parquet"), index=False)

    if geneset_path.suffix.lower() == ".json":
        gene_sets = read_gene_sets_json(geneset_path)
    else:
        raise ValueError("energy_gene_sets should be a JSON file.")
    safe_json_dump(gene_sets, _processed(cfg, "energy_gene_sets.json"))


def step02_build_baseline_states(cfg: PipelineConfig) -> None:
    hfref = ad.read_h5ad(_processed(cfg, "hfref_expression.h5ad"))
    healthy = ad.read_h5ad(_processed(cfg, "healthy_expression.h5ad"))

    hfref_df = pd.DataFrame(hfref.X, index=hfref.obs_names, columns=hfref.var_names)
    healthy_df = pd.DataFrame(healthy.X, index=healthy.obs_names, columns=healthy.var_names)

    with _processed(cfg, "energy_gene_sets.json").open("r", encoding="utf-8") as f:
        gene_sets = json.load(f)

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
    safe_json_dump(payload, _results(cfg, "baseline_states.json"))
    hfref_scores.to_csv(_results(cfg, "hfref_pathway_scores.csv"), index=True)
    healthy_scores.to_csv(_results(cfg, "healthy_pathway_scores.csv"), index=True)


def step03_generate_virtual_population_scvi(cfg: PipelineConfig) -> None:
    hfref = ad.read_h5ad(_processed(cfg, "hfref_expression.h5ad"))
    hfref_df = pd.DataFrame(hfref.X, index=hfref.obs_names, columns=hfref.var_names)

    pop_df, backend_used = generate_virtual_population_scvi(
        hfref_expr=hfref_df,
        n_cells=cfg.params.n_virtual_cells,
        random_seed=cfg.params.random_seed,
    )
    pop_df.to_parquet(_results(cfg, "virtual_population.parquet"), index=True)
    safe_json_dump({"virtual_population_backend": backend_used}, _results(cfg, "virtual_population_meta.json"))


def step04_simulate_gpcr_overexpression_gears(cfg: PipelineConfig) -> None:
    pop_df = pd.read_parquet(_results(cfg, "virtual_population.parquet"))
    pop_df.columns = [str(c).upper() for c in pop_df.columns]
    gpcr_targets = [g.upper() for g in cfg.params.gpcr_targets]

    per_gpcr, qc = simulate_gpcr_overexpression(
        population=pop_df,
        gpcr_targets=gpcr_targets,
        fold_change=cfg.params.overexpression_fold_change,
        backend=cfg.params.perturbation_backend,
        random_seed=cfg.params.random_seed,
    )

    all_rows = []
    for gpcr, df in per_gpcr.items():
        tmp = df.copy()
        tmp["gpcr_condition"] = gpcr
        tmp["cell_id"] = tmp.index
        all_rows.append(tmp.reset_index(drop=True))
    merged = pd.concat(all_rows, ignore_index=True)
    merged.to_parquet(_results(cfg, "perturbed_population.parquet"), index=False)

    qc_df = pd.DataFrame([q.__dict__ for q in qc])
    qc_df["fc_threshold"] = cfg.params.perturb_success_fc_threshold
    qc_df["success"] = qc_df["fold_change"] >= cfg.params.perturb_success_fc_threshold
    qc_df.to_csv(_results(cfg, "perturb_qc.csv"), index=False)


def step05_compute_damage_score(cfg: PipelineConfig) -> None:
    with _results(cfg, "baseline_states.json").open("r", encoding="utf-8") as f:
        baseline = json.load(f)
    disease = baseline["disease_vector"]
    healthy = baseline["healthy_vector"]

    with _processed(cfg, "energy_gene_sets.json").open("r", encoding="utf-8") as f:
        gene_sets = json.load(f)

    perturbed = pd.read_parquet(_results(cfg, "perturbed_population.parquet"))
    gpcr_list = sorted(perturbed["gpcr_condition"].unique())

    rows = []
    for gpcr in gpcr_list:
        sub = perturbed[perturbed["gpcr_condition"] == gpcr].drop(columns=["gpcr_condition", "cell_id"], errors="ignore")
        sub.columns = [str(c).upper() for c in sub.columns]
        pathway_scores = compute_pathway_scores(sub, gene_sets, prefer_decoupler=True)
        vec = average_pathway_vector(pathway_scores)
        damage = compute_damage_score(disease, healthy, vec, metric=cfg.params.damage_distance_metric)
        rows.append(
            {
                "gpcr": gpcr,
                "damage_score": damage,
                "distance_perturbed_to_healthy": vector_distance(vec, healthy, cfg.params.damage_distance_metric),
                "distance_disease_to_healthy": vector_distance(disease, healthy, cfg.params.damage_distance_metric),
                "pathway_vector_json": json.dumps(vec, ensure_ascii=False),
            }
        )
    out = pd.DataFrame(rows).sort_values("damage_score", ascending=False).reset_index(drop=True)
    out.to_csv(_results(cfg, "gpcr_damage_scores.csv"), index=False)


def step06_select_high_damage_gpcr(cfg: PipelineConfig) -> None:
    damage = pd.read_csv(_results(cfg, "gpcr_damage_scores.csv"))
    selected = damage.head(cfg.params.top_damage_gpcr_k).copy()
    selected["selection_reason"] = "high_damage_score"
    selected.to_csv(_results(cfg, "priority_gpcr.csv"), index=False)


def step07_standardize_compounds_rdkit(cfg: PipelineConfig) -> None:
    compounds = pd.read_parquet(_processed(cfg, "compounds_raw.parquet"))
    cleaned = standardize_compounds(compounds)
    cleaned.to_parquet(_results(cfg, "compounds_clean.parquet"), index=False)
    summary = {
        "input_n": int(len(compounds)),
        "clean_n": int(len(cleaned)),
        "success_rate": float(len(cleaned) / max(len(compounds), 1)),
    }
    safe_json_dump(summary, _results(cfg, "compound_clean_summary.json"))


def step08_virtual_screen_priority_gpcr_vina(cfg: PipelineConfig) -> None:
    cleaned = pd.read_parquet(_results(cfg, "compounds_clean.parquet"))
    priority = pd.read_csv(_results(cfg, "priority_gpcr.csv"))
    gpcrs = priority["gpcr"].astype(str).str.upper().tolist()

    known_path = cfg.raw_dir / cfg.paths.known_ligands
    known = pd.read_csv(known_path) if known_path.exists() else None
    if known is not None and "gpcr" in known.columns:
        known["gpcr"] = known["gpcr"].astype(str).str.upper()

    scores = compute_compound_gpcr_scores(
        compounds_clean=cleaned,
        priority_gpcr=gpcrs,
        known_ligands=known,
        receptor_structures_dir=Path(cfg.paths.receptor_structures_dir),
        vina_exhaustiveness=cfg.params.vina_exhaustiveness,
        vina_num_modes=cfg.params.vina_num_modes,
    )
    scores.to_csv(_results(cfg, "compound_gpcr_effect_scores.csv"), index=False)


def step09_apply_compound_and_resimulate(cfg: PipelineConfig) -> None:
    damage = pd.read_csv(_results(cfg, "gpcr_damage_scores.csv"))
    screen = pd.read_csv(_results(cfg, "compound_gpcr_effect_scores.csv"))

    with _results(cfg, "baseline_states.json").open("r", encoding="utf-8") as f:
        baseline = json.load(f)
    healthy = baseline["healthy_vector"]

    damage_map = {}
    for _, row in damage.iterrows():
        damage_map[row["gpcr"]] = json.loads(row["pathway_vector_json"])

    topn = cfg.params.rescue_apply_topn_per_gpcr
    selected_rows = []
    for gpcr, grp in screen.groupby("gpcr"):
        use = grp.sort_values("gpcr_effect_score", ascending=False).head(topn).copy()
        p_vec = damage_map.get(gpcr)
        if p_vec is None:
            continue
        for _, r in use.iterrows():
            direction = float(np.clip(r["gpcr_effect_score"], -1.0, 1.0))
            treated_vec = apply_compound_direction_to_pathway(
                pathway_vector=p_vec,
                direction=direction,
                scale=cfg.params.compound_direction_scale,
            )
            selected_rows.append(
                {
                    "gpcr": gpcr,
                    "compound_id": r["compound_id"],
                    "name": r["name"],
                    "gpcr_effect_score": r["gpcr_effect_score"],
                    "perturbed_vector_json": json.dumps(p_vec, ensure_ascii=False),
                    "treated_vector_json": json.dumps(treated_vec, ensure_ascii=False),
                    "healthy_vector_json": json.dumps(healthy, ensure_ascii=False),
                }
            )
    pd.DataFrame(selected_rows).to_csv(_results(cfg, "treated_states.csv"), index=False)


def step10_compute_rescue_score(cfg: PipelineConfig) -> None:
    treated = pd.read_csv(_results(cfg, "treated_states.csv"))
    rows = []
    for _, row in treated.iterrows():
        p_vec = json.loads(row["perturbed_vector_json"])
        t_vec = json.loads(row["treated_vector_json"])
        h_vec = json.loads(row["healthy_vector_json"])
        rescue = compute_rescue_score(
            perturbed=p_vec,
            healthy=h_vec,
            treated=t_vec,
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
    out = pd.DataFrame(rows).sort_values(["gpcr", "rescue_score"], ascending=[True, False]).reset_index(drop=True)
    out.to_csv(_results(cfg, "compound_rescue_scores.csv"), index=False)


def step11_build_evidence_chain(cfg: PipelineConfig) -> None:
    damage = pd.read_csv(_results(cfg, "gpcr_damage_scores.csv"))
    rescue = pd.read_csv(_results(cfg, "compound_rescue_scores.csv"))
    qc = pd.read_csv(_results(cfg, "perturb_qc.csv"))

    topk = cfg.params.top_compounds_k
    evidence = {"metadata": cfg.metadata, "damage_to_rescue": []}
    for _, d in damage.iterrows():
        gpcr = d["gpcr"]
        rescue_top = rescue[rescue["gpcr"] == gpcr].head(topk)
        q = qc[qc["gpcr"] == gpcr].head(1).to_dict(orient="records")
        evidence["damage_to_rescue"].append(
            {
                "gpcr": gpcr,
                "damage_score": float(d["damage_score"]),
                "perturb_qc": q[0] if q else {},
                "top_compounds": rescue_top.to_dict(orient="records"),
            }
        )
    safe_json_dump(evidence, _results(cfg, "evidence_chain.json"))

    validated = rescue.sort_values("rescue_score", ascending=False).groupby("gpcr").head(topk).reset_index(drop=True)
    validated.to_csv(_results(cfg, "validated_hits.csv"), index=False)


def step12_generate_cn_report(cfg: PipelineConfig) -> None:
    damage = pd.read_csv(_results(cfg, "gpcr_damage_scores.csv"))
    rescue = pd.read_csv(_results(cfg, "compound_rescue_scores.csv"))
    validated = pd.read_csv(_results(cfg, "validated_hits.csv"))
    render_cn_report(
        template_dir=cfg.templates_dir,
        out_path=_results(cfg, "report_cn.html"),
        metadata=cfg.metadata,
        damage_df=damage.head(10),
        rescue_df=rescue.head(20),
        validated_df=validated.head(20),
        evidence_path=_results(cfg, "evidence_chain.json"),
    )

