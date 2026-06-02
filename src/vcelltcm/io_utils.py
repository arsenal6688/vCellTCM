"""Backward-compatible imports for file IO helpers."""

from .io.files import ensure_dirs, read_expression_csv, read_gene_sets_json, safe_json_dump, write_anndata_from_df

__all__ = [
    "ensure_dirs",
    "read_expression_csv",
    "read_gene_sets_json",
    "safe_json_dump",
    "write_anndata_from_df",
]

