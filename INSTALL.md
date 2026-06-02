# 安装说明（服务器执行�?
## 1) 创建环境

```bash
conda create -n vcelltcm python=3.12 -y
conda activate vcelltcm
```

## 2) 安装核心依赖

```bash
conda install -c conda-forge scanpy scvi-tools rdkit pyarrow scipy scikit-learn networkx plotly jinja2 typer pyyaml -y
pip install torch torch_geometric cell-gears decoupler
```

## 3) 安装本项�?
在仓库根目录执行�?
```bash
pip install -e .
```

## 4) 安装 AutoDock Vina

### Windows
1. 下载 Vina 预编译程序：  
   https://github.com/ccsb-scripps/AutoDock-Vina/releases
2. �?`vina.exe` 所在目录加�?`PATH`
3. 验证�?```bash
vina --help
```

### Linux/macOS
可执行文件安装同样推荐从 release 下载，另可安�?Python 绑定（不等于可执行文件）�?```bash
pip install -U numpy vina
```

## 5) 输入数据准备

请将以下文件放到 `data/raw/`�?- `hfref_expression.csv`
- `healthy_expression.csv`
- `gpcr_panel.csv`
- `compounds_raw.csv`
- `energy_gene_sets.json`
- `known_ligands.csv`（可选）
- `receptors/<GPCR>.pdbqt`（可选，�?Vina 使用�?
