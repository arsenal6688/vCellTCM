# data/raw 输入文件格式

## 1. hfref_expression.csv
- 行：单细胞（或样本）
- 列：基因表达
- 可选第一列：`cell_id`

示例�?```csv
cell_id,ADRB1,AGTR1,ADORA1,PPARGC1A,CPT1B,PDK4,AMPK
hf_001,1.2,0.8,1.1,0.6,0.7,1.4,0.9
hf_002,1.0,0.9,1.0,0.5,0.8,1.3,1.0
```

## 2. healthy_expression.csv
格式同上，表示健康参考细胞�?
## 3. gpcr_panel.csv
必须包含列：
- `gene_symbol`

可选列�?- `class`
- `notes`

## 4. compounds_raw.csv
必须包含列：
- `compound_id`
- `name`
- `smiles`

可选列�?- `pdbqt_path`（用于Vina对接�?
## 5. energy_gene_sets.json
JSON字典：`通路�?-> 基因列表`

示例�?```json
{
  "ATP": ["PPARGC1A", "NDUFS1", "ATP5F1A"],
  "FAO": ["CPT1B", "ACADM", "PPARA"],
  "Glycolysis": ["HK2", "PFKM", "PKM"],
  "AMPK": ["PRKAA1", "PRKAB1", "SIRT1"]
}
```

## 6. known_ligands.csv（可选）
列：
- `gpcr`
- `smiles`

## 7. receptors 目录（可选）
路径：`data/raw/receptors/`
命名：`ADRB1.pdbqt`, `AGTR1.pdbqt`, `ADORA1.pdbqt`

