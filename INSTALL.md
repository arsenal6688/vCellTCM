# 安装说明

## 1. 创建环境

```bash
conda create -n vcelltcm python=3.12 -y
conda activate vcelltcm
```

## 2. 安装项目

最小安装：

```bash
pip install -e .
```

按需安装额外能力：

```bash
pip install -e .[singlecell]
pip install -e .[chem]
pip install -e .[perturb]
pip install -e .[dev]
```

## 3. 导出默认配置

```bash
vcelltcm config write-default --output config/mvp_hfref.yaml
```

如果只想查看默认配置内容：

```bash
vcelltcm config show-default
```

## 4. 安装 AutoDock Vina（可选）

### Windows

1. 从以下页面下载预编译版本：  
   https://github.com/ccsb-scripps/AutoDock-Vina/releases
2. 将 `vina.exe` 所在目录加入 `PATH`
3. 验证：

```bash
vina --help
```

### Linux/macOS

建议使用官方 release 的可执行文件。若只安装 Python 绑定，可执行：

```bash
pip install -U numpy vina
```

## 5. 准备输入数据

请将下列文件放入 `data/raw/`：

- `hfref_expression.csv`
- `healthy_expression.csv`
- `gpcr_panel.csv`
- `compounds_raw.csv`
- `energy_gene_sets.json`

可选文件：

- `known_ligands.csv`
- `receptors/<GPCR>.pdbqt`

## 6. 运行流程

运行单步：

```bash
vcelltcm pipeline run --step 01 --config config/mvp_hfref.yaml --workdir .
```

运行全流程：

```bash
vcelltcm pipeline run --all --config config/mvp_hfref.yaml --workdir .
```
