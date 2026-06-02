# vCellTCM

`vcelltcm` 是一个以“标准 Python 包”为核心的干实验 GPCR 扰动与救援分析项目。  
当前仓库已经完成从“顶层编号脚本驱动”到“包 + CLI 驱动”的重构，主入口是：

- 命令行：`vcelltcm`
- Python 包：`src/vcelltcm`

当前 MVP 目标：

- 疾病场景：HFrEF cardiomyocyte
- GPCR 面板：`ADRB1`、`AGTR1`、`ADORA1`
- 分析逻辑：先计算 `damage_score`，再计算 `rescue_score`

---

## 安装

```bash
conda create -n vcelltcm python=3.12 -y
conda activate vcelltcm
pip install -e .
```

可选扩展依赖：

```bash
pip install -e .[singlecell]
pip install -e .[chem]
pip install -e .[perturb]
pip install -e .[dev]
```

如果要做 docking，请单独安装 AutoDock Vina，并确保 `vina` 在 `PATH` 中可用。

---

## 仓库完整结构（核心部分）

说明：

- 下面的树结构展示“项目真实有意义的目录结构”
- 省略了 `.git/`、`.codex_tmp/`、`__pycache__/` 等缓存或内部目录
- `scripts/` 目前已不再承担正式流程入口，但目录仍保留

```text
vCellTCM/
├─ .github/
│  └─ workflows/
│     └─ ci.yml
├─ config/
│  └─ mvp_hfref.yaml
├─ data/
│  ├─ processed/
│  │  └─ .gitkeep
│  └─ raw/
│     ├─ compounds_raw.example.csv
│     ├─ energy_gene_sets.example.json
│     ├─ gpcr_panel.example.csv
│     ├─ known_ligands.example.csv
│     └─ README.md
├─ docs/
│  ├─ api.rst
│  ├─ conf.py
│  ├─ index.rst
│  ├─ installation.rst
│  └─ workflow.rst
├─ results/
│  └─ .gitkeep
├─ scripts/
├─ src/
│  └─ vcelltcm/
│     ├─ __init__.py
│     ├─ __main__.py
│     ├─ _resources.py
│     ├─ _version.py
│     ├─ cli.py
│     ├─ compound.py
│     ├─ config.py
│     ├─ io_utils.py
│     ├─ pathway.py
│     ├─ perturbation.py
│     ├─ pipeline_steps.py
│     ├─ scoring.py
│     ├─ io/
│     │  ├─ __init__.py
│     │  └─ files.py
│     ├─ pipeline/
│     │  ├─ __init__.py
│     │  ├─ runner.py
│     │  └─ steps.py
│     ├─ preprocessing/
│     │  ├─ __init__.py
│     │  ├─ baseline.py
│     │  └─ public_data.py
│     ├─ reporting/
│     │  ├─ __init__.py
│     │  └─ html.py
│     ├─ resources/
│     │  ├─ __init__.py
│     │  ├─ config/
│     │  │  └─ mvp_hfref.yaml
│     │  └─ templates/
│     │     └─ report_cn.html.j2
│     └─ tools/
│        ├─ __init__.py
│        ├─ compounds.py
│        ├─ pathways.py
│        ├─ perturbation.py
│        └─ scoring.py
├─ templates/
│  ├─ codex-vcelltcm-push-prompt.md
│  └─ report_cn.html.j2
├─ tests/
│  ├─ conftest.py
│  ├─ test_cli.py
│  ├─ test_config.py
│  ├─ test_resources.py
│  ├─ test_scoring.py
│  └─ test_steps.py
├─ .gitignore
├─ INSTALL.md
├─ pyproject.toml
└─ README.md
```

---

## 顶层目录说明

### `.github/`

- 用途：放 GitHub Actions 配置
- 当前主要文件：
  - `workflows/ci.yml`
- 作用：
  - 自动执行测试
  - 自动验证包能否构建

### `config/`

- 用途：放仓库内可直接编辑的运行配置
- 当前文件：
  - `mvp_hfref.yaml`
- 作用：
  - 作为本地/服务器运行时的默认配置模板
- 使用方式：
  - 直接传给 CLI：

```bash
vcelltcm pipeline run --all --config config/mvp_hfref.yaml --workdir .
```

### `data/`

- 用途：放输入数据和处理中间数据

子目录：

- `data/raw/`
  - 放原始输入和示例输入文件
- `data/processed/`
  - 放流程预处理阶段生成的中间文件

### `docs/`

- 用途：放文档骨架
- 作用：
  - 安装说明
  - 工作流说明
  - API 简述

### `results/`

- 用途：放流程输出结果
- 作用：
  - 保存各步骤结果表、证据链、最终报告

### `scripts/`

- 当前状态：空目录
- 含义：
  - 这个目录是历史重构遗留，占位保留
  - 以前计划中的 `01...12` 顶层脚本已经被迁入 `src/vcelltcm/pipeline/steps.py`
- 现在不要再从这里启动流程

### `src/`

- 用途：项目核心源码目录
- 作用：
  - 所有可安装、可导入、可复用的代码都在这里

### `templates/`

- 用途：放仓库内可直接覆盖的模板文件
- 当前文件：
  - `report_cn.html.j2`
  - `codex-vcelltcm-push-prompt.md`
- 作用：
  - `report_cn.html.j2`：本地覆盖中文报告模板
  - `codex-vcelltcm-push-prompt.md`：给 Codex 用的 push 提示词模板

### `tests/`

- 用途：放测试代码
- 说明：
  - 这些测试目前由你在服务器环境中执行
  - 我负责维护测试代码和测试结构

---

## `src/vcelltcm` 目录详解

这个目录是项目真正的“产品本体”。

---

## 一、顶层 Python 文件说明

下面这些文件位于 `src/vcelltcm/` 根下。

### `src/vcelltcm/__init__.py`

- 含义：
  - 包的公开 API 入口
- 主要作用：
  - 导出外部应该直接使用的对象和函数
  - 如配置加载、pipeline 执行、常用打分函数
- 如何使用：

```python
from vcelltcm import load_config, run_all_steps
```

### `src/vcelltcm/__main__.py`

- 含义：
  - 让包支持 `python -m vcelltcm`
- 主要作用：
  - 调用 CLI
- 如何使用：

```bash
python -m vcelltcm version
```

### `src/vcelltcm/_version.py`

- 含义：
  - 单一版本源
- 当前作用：
  - 固定维护版本号 `0.1.0`
- 如何使用：

```python
from vcelltcm import __version__
```

### `src/vcelltcm/_resources.py`

- 含义：
  - 包内资源访问层
- 主要作用：
  - 读取包内默认配置
  - 读取包内默认模板
  - 导出默认配置到工作目录
- 使用场景：
  - CLI 的 `config show-default`
  - CLI 的 `config write-default`

### `src/vcelltcm/cli.py`

- 含义：
  - 命令行入口
- 主要作用：
  - 定义所有 CLI 命令
- 当前支持的命令：

```bash
vcelltcm version
vcelltcm config show-default
vcelltcm config write-default --output config/mvp_hfref.yaml
vcelltcm pipeline list-steps
vcelltcm pipeline run --step 01 --config config/mvp_hfref.yaml --workdir .
vcelltcm pipeline run --all --config config/mvp_hfref.yaml --workdir .
```

### `src/vcelltcm/config.py`

- 含义：
  - 配置系统
- 主要作用：
  - 定义配置数据结构
  - 加载 YAML 配置
  - 解析工作目录下的相对路径
- 主要对象：
  - `Paths`
  - `Params`
  - `PipelineConfig`
  - `load_config`
  - `write_default_config`
- 如何使用：

```python
from pathlib import Path
from vcelltcm import load_config

cfg = load_config(Path("config/mvp_hfref.yaml"), project_root=Path("."))
```

---

## 二、兼容层脚本说明

这些文件仍保留在 `src/vcelltcm/` 根下：

- `compound.py`
- `io_utils.py`
- `pathway.py`
- `perturbation.py`
- `pipeline_steps.py`
- `scoring.py`

它们的含义不是“主实现文件”，而是：

- 兼容旧的导入路径
- 把旧入口转发到新子包
- 降低这次结构重构的断裂风险

### `src/vcelltcm/compound.py`

- 转发到：`vcelltcm.tools.compounds`
- 作用：
  - 兼容旧代码中对化合物模块的导入

### `src/vcelltcm/io_utils.py`

- 转发到：`vcelltcm.io.files`
- 作用：
  - 兼容旧代码中对 IO 工具的导入

### `src/vcelltcm/pathway.py`

- 转发到：`vcelltcm.tools.pathways`
- 作用：
  - 兼容旧代码中对 pathway 工具的导入

### `src/vcelltcm/perturbation.py`

- 转发到：`vcelltcm.tools.perturbation`
- 作用：
  - 兼容旧代码中对扰动模块的导入

### `src/vcelltcm/pipeline_steps.py`

- 转发到：`vcelltcm.pipeline.steps`
- 作用：
  - 兼容旧代码中对编号步骤函数的导入

### `src/vcelltcm/scoring.py`

- 转发到：`vcelltcm.tools.scoring`
- 作用：
  - 兼容旧代码中对 scoring 工具的导入

---

## 三、子包说明

### `src/vcelltcm/io/`

文件：

- `__init__.py`
- `files.py`

作用：

- 放底层文件读写工具
- 当前主要功能：
  - 创建目录
  - 读取表达矩阵 CSV
  - 写出 h5ad
  - 读取 gene set JSON
  - 写出 JSON

如何使用：

```python
from vcelltcm.io import read_expression_csv
```

### `src/vcelltcm/preprocessing/`

文件：

- `__init__.py`
- `public_data.py`
- `baseline.py`

作用：

- 放数据预处理阶段逻辑

各文件含义：

- `public_data.py`
  - 整理原始输入
  - 写出预处理产物
- `baseline.py`
  - 构建 disease / healthy baseline state

### `src/vcelltcm/tools/`

文件：

- `__init__.py`
- `compounds.py`
- `pathways.py`
- `perturbation.py`
- `scoring.py`

作用：

- 放核心可复用计算逻辑

各文件含义和用途：

#### `tools/compounds.py`

- 作用：
  - 化合物标准化
  - 计算 compound 对 GPCR 的效应得分
  - 可整合 RDKit、相似度、Vina docking 等信息
- 主要场景：
  - Step 07
  - Step 08

#### `tools/pathways.py`

- 作用：
  - 计算 pathway scores
  - 汇总平均 pathway 向量
  - 模拟 compound 对 pathway 的方向性拉回
- 主要场景：
  - Step 02
  - Step 05
  - Step 09

#### `tools/perturbation.py`

- 作用：
  - 生成虚拟细胞群体
  - 模拟 GPCR 过表达
- 主要场景：
  - Step 03
  - Step 04

#### `tools/scoring.py`

- 作用：
  - 向量距离计算
  - `damage_score`
  - `rescue_score`
- 主要场景：
  - Step 02
  - Step 05
  - Step 10

### `src/vcelltcm/pipeline/`

文件：

- `__init__.py`
- `runner.py`
- `steps.py`

作用：

- 放流程编排逻辑

各文件含义：

#### `pipeline/runner.py`

- 作用：
  - 注册步骤编号
  - 规范化步骤号
  - 调度单步和全流程运行
- 当前步骤注册表：
  - `01` 到 `12`
- 如何使用：

```python
from vcelltcm.pipeline.runner import run_step, run_all_steps
```

#### `pipeline/steps.py`

- 作用：
  - 放 `01-12` 每个实际步骤的实现
- 这是当前 workflow 的核心编排文件

### `src/vcelltcm/reporting/`

文件：

- `__init__.py`
- `html.py`

作用：

- 放报告渲染逻辑
- 当前主要是把分析结果渲染成中文 HTML 报告

### `src/vcelltcm/resources/`

文件：

- `__init__.py`
- `config/mvp_hfref.yaml`
- `templates/report_cn.html.j2`

作用：

- 放“随包安装”的默认资源
- 当用户没有提供本地覆盖版本时，可以直接使用这里的资源

---

## Pipeline 的 01-12 步骤含义、用途和使用方式

当前步骤由 `src/vcelltcm/pipeline/steps.py` 实现，由 `src/vcelltcm/pipeline/runner.py` 注册。

### Step 01 `prepare_public_data`

- 含义：
  - 原始输入准备
- 作用：
  - 创建必要目录
  - 读取表达矩阵、GPCR 面板、化合物表、gene set
  - 统一字段格式
  - 写出预处理结果
- 主要输出：
  - `data/processed/hfref_expression.h5ad`
  - `data/processed/healthy_expression.h5ad`
  - `data/processed/gpcr_panel.parquet`
  - `data/processed/compounds_raw.parquet`
  - `data/processed/energy_gene_sets.json`
- 使用：

```bash
vcelltcm pipeline run --step 01 --config config/mvp_hfref.yaml --workdir .
```

### Step 02 `build_baseline_states`

- 含义：
  - 构建基线状态
- 作用：
  - 计算 disease 与 healthy 的通路评分
  - 得到 baseline vector
  - 计算 baseline distance
- 主要输出：
  - `results/baseline_states.json`
  - `results/hfref_pathway_scores.csv`
  - `results/healthy_pathway_scores.csv`

### Step 03 `generate_virtual_population_scvi`

- 含义：
  - 生成虚拟细胞群体
- 作用：
  - 尝试用 scVI 生成虚拟群体
  - 不可用时 fallback 到 bootstrap + noise
- 主要输出：
  - `results/virtual_population.parquet`
  - `results/virtual_population_meta.json`

### Step 04 `simulate_gpcr_overexpression_gears`

- 含义：
  - 模拟 GPCR 过表达扰动
- 作用：
  - 在虚拟细胞群体上施加 GPCR 扰动
  - 尝试 GEARS 风格后端
  - 不可用时退化到规则模拟
- 主要输出：
  - `results/perturbed_population.parquet`
  - `results/perturb_qc.csv`

### Step 05 `compute_damage_score`

- 含义：
  - 计算 GPCR 的破坏性
- 作用：
  - 把每个扰动状态映射到 pathway vector
  - 与 disease / healthy baseline 比较
  - 计算 `damage_score`
- 主要输出：
  - `results/gpcr_damage_scores.csv`

### Step 06 `select_high_damage_gpcr`

- 含义：
  - 选择高优先级 GPCR
- 作用：
  - 按 `damage_score` 排名
  - 选出候选 target
- 主要输出：
  - `results/priority_gpcr.csv`

### Step 07 `standardize_compounds_rdkit`

- 含义：
  - 标准化候选化合物
- 作用：
  - 使用 RDKit 清洗 SMILES
  - 计算基础理化属性
- 主要输出：
  - `results/compounds_clean.parquet`
  - `results/compound_clean_summary.json`

### Step 08 `virtual_screen_priority_gpcr_vina`

- 含义：
  - 做候选化合物对接/效应评分
- 作用：
  - 整合已知配体相似度
  - 整合 docking 分值
  - 生成 compound 对 GPCR 的综合效应得分
- 主要输出：
  - `results/compound_gpcr_effect_scores.csv`

### Step 09 `apply_compound_and_resimulate`

- 含义：
  - 将候选化合物施加到高 damage 状态
- 作用：
  - 基于 GPCR effect score 构造 treated state
  - 模拟“救援后”的 pathway vector
- 主要输出：
  - `results/treated_states.csv`

### Step 10 `compute_rescue_score`

- 含义：
  - 计算候选化合物的救援分值
- 作用：
  - 比较 perturbed / treated / healthy 三个状态
  - 计算 `rescue_score`
- 主要输出：
  - `results/compound_rescue_scores.csv`

### Step 11 `build_evidence_chain`

- 含义：
  - 汇总证据链
- 作用：
  - 合并 damage、rescue、QC 信息
  - 形成 GPCR 到 compound 的证据链条
  - 产出高优先级 validated hit 列表
- 主要输出：
  - `results/evidence_chain.json`
  - `results/validated_hits.csv`

### Step 12 `generate_cn_report`

- 含义：
  - 生成中文报告
- 作用：
  - 将 damage、rescue、validated hits、evidence chain 渲染成 HTML
- 主要输出：
  - `results/report_cn.html`

---

## tests 目录中的每个测试脚本说明

### `tests/conftest.py`

- 作用：
  - 定义测试共用 fixture
  - 生成最小可运行工作目录 `sample_workspace`

### `tests/test_cli.py`

- 作用：
  - 测试 CLI 行为
  - 覆盖默认配置展示、默认配置写出、pipeline 调度入口

### `tests/test_config.py`

- 作用：
  - 测试配置加载和路径解析
  - 测试默认配置导出

### `tests/test_resources.py`

- 作用：
  - 测试包内资源可读
  - 确保默认配置和模板确实被打包/可访问

### `tests/test_scoring.py`

- 作用：
  - 测试底层 scoring 逻辑
  - 包括距离、damage_score、rescue_score

### `tests/test_steps.py`

- 作用：
  - 测试具体 pipeline 步骤
  - 当前覆盖 Step 01 和 Step 02 的最小流程

---

## docs 目录中的每个脚本/文件说明

### `docs/conf.py`

- 作用：
  - Sphinx 文档配置入口

### `docs/index.rst`

- 作用：
  - 文档首页

### `docs/installation.rst`

- 作用：
  - 安装说明文档

### `docs/workflow.rst`

- 作用：
  - 工作流说明文档

### `docs/api.rst`

- 作用：
  - 对外 API 简述

---

## 当前正式使用方式

### 1. 导出默认配置

```bash
vcelltcm config write-default --output config/mvp_hfref.yaml
```

### 2. 查看包内默认配置

```bash
vcelltcm config show-default
```

### 3. 查看所有步骤

```bash
vcelltcm pipeline list-steps
```

### 4. 运行单步

```bash
vcelltcm pipeline run --step 01 --config config/mvp_hfref.yaml --workdir .
```

### 5. 运行全流程

```bash
vcelltcm pipeline run --all --config config/mvp_hfref.yaml --workdir .
```

### 6. 在 Python 中调用

```python
from pathlib import Path

from vcelltcm import load_config, run_all_steps

cfg = load_config(Path("config/mvp_hfref.yaml"), project_root=Path("."))
run_all_steps(cfg)
```

---

## 当前协作方式

已经确定的协作方式如下：

- 我负责：
  - 写代码
  - 重构结构
  - 做静态检查
  - 做代码审查
  - 维护测试代码

- 你负责：
  - 在服务器上安装依赖
  - 在服务器上执行测试
  - 在服务器上跑完整 workflow
  - 验证 scVI、GEARS、RDKit、Vina 等真实运行行为

因此当前 `tests/` 目录的定位是：

- 我来维护测试代码结构
- 你在服务器环境中执行它们
