# vCellTCM

`vCellTCM` is a Python package and script collection for a dry-lab GPCR perturbation/rescue workflow.

This repository implements the MVP pipeline for:
- Disease: HFrEF cardiomyocyte
- GPCR panel: `ADRB1`, `AGTR1`, `ADORA1`
- Logic: `damage_score` first, then `rescue_score`

## Install (example)

```bash
conda create -n vcelltcm python=3.12 -y
conda activate vcelltcm
conda install -c conda-forge scanpy scvi-tools rdkit pyarrow scipy scikit-learn networkx plotly jinja2 typer pyyaml -y
pip install torch torch_geometric cell-gears decoupler
```

Vina executable must be installed separately and available in `PATH`.

## Repository layout

- `src/vcelltcm`: reusable package code
- `scripts/01_*.py` ... `scripts/12_*.py`: step-by-step scripts
- `config/mvp_hfref.yaml`: default configuration
- `templates/report_cn.html.j2`: Chinese report template

## Input expectations

Put raw input files in `data/raw/` and keep names aligned with `config/mvp_hfref.yaml`.
Expected files:
- `hfref_expression.csv`: rows=cell, columns=genes
- `healthy_expression.csv`: rows=cell, columns=genes
- `gpcr_panel.csv`: columns include `gene_symbol`
- `compounds_raw.csv`: columns include `compound_id`, `name`, `smiles`
- `energy_gene_sets.json`: pathway -> list of gene symbols

## Run on your server

This repo intentionally does not auto-run the pipeline here.
On your server:

```bash
pip install -e .
python scripts/01_prepare_public_data.py --config config/mvp_hfref.yaml
python scripts/02_build_baseline_states.py --config config/mvp_hfref.yaml
...
python scripts/12_generate_cn_report.py --config config/mvp_hfref.yaml
```

Or run all steps via CLI:

```bash
vCellTCM run all --config config/mvp_hfref.yaml
```
