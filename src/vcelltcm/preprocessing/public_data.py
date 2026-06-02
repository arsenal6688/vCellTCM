from __future__ import annotations

import pandas as pd

from ..config import PipelineConfig
from ..io.files import ensure_dirs, read_expression_csv, read_gene_sets_json, safe_json_dump, write_anndata_from_df


def prepare_public_data(cfg: PipelineConfig) -> None:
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
    compounds_df.columns = [column.strip().lower() for column in compounds_df.columns]

    write_anndata_from_df(hfref_df, cfg.processed_dir / "hfref_expression.h5ad")
    write_anndata_from_df(healthy_df, cfg.processed_dir / "healthy_expression.h5ad")
    gpcr_df.to_parquet(cfg.processed_dir / "gpcr_panel.parquet", index=False)
    compounds_df.to_parquet(cfg.processed_dir / "compounds_raw.parquet", index=False)

    if geneset_path.suffix.lower() != ".json":
        raise ValueError("energy_gene_sets should be a JSON file.")
    safe_json_dump(read_gene_sets_json(geneset_path), cfg.processed_dir / "energy_gene_sets.json")
