# IGMiRAG

**Intuition-Guided Retrieval-Augmented Generation with Adaptive Mining of In-Depth Memory**

[Paper (arXiv)](https://arxiv.org/abs/2602.07525) | [PDF](https://arxiv.org/pdf/2602.07525) | [Citation](#citation)

This repository provides the research implementation of IGMiRAG, prepared
benchmark inputs, evaluation tools, and saved experimental results.

## Overview

IGMiRAG organizes entities and relations at multiple granularities in a
Hierarchical Heterogeneous Hypergraph (HHHG). Query analysis guides memory
anchor selection and retrieval depth, while preference-aware bidirectional
diffusion connects abstract knowledge with supporting details. Semantic and
lexical retrieval jointly support anchor selection and context construction.

[![Intuition-inspired memory and reasoning](doc/human_intuition.png)](doc/human_intuition.pdf)

*Intuition behind the memory and reasoning process. Click the figure to view the PDF.*

![IGMiRAG framework](doc/IGMiRAG_framework.png)

## Installation

Use **Python 3.10**. Clone the repository, install the dependencies, and run the
module commands from the repository root.

```sh
git clone https://github.com/293440/IGMiRAG.git
cd IGMiRAG
conda create -n igmirag310 python=3.10 -y
conda activate igmirag310
python -m pip install -r requirements.txt
python -m pip check
```

## Quick Start

### 1. Configure API access

The [demo configuration](Test/IGMi_config.yaml) uses `gpt-4o-mini` and
`text-embedding-3-small` with 1536-dimensional embeddings. Configure an
OpenAI-compatible service with structured chat output and embedding support.

The template leaves `api_keys` and `service_url` empty (`""`) to read
`OPENAI_API_KEY` and `OPENAI_BASE_URL` from the environment. Nonempty YAML values
take precedence. Fill in your API key below; for a custom endpoint, fill in
and uncomment the base-URL line.

PowerShell:

```powershell
$env:OPENAI_API_KEY = ""
# $env:OPENAI_BASE_URL = ""
```

Bash:

```sh
export OPENAI_API_KEY=""
# export OPENAI_BASE_URL=""
```

With `OPENAI_BASE_URL` unset and `service_url` empty, the client uses its default
endpoint. Store local configuration files under `runs/`.

### 2. Build and query

`Test/input/` contains three short fictional documents. Build the index with
the configured models and enter `y` when prompted:

```sh
python -m IGMiRAG.build.demo_build --config Test/IGMi_config.yaml
```

After the build reaches `FINISHED`, ask a question:

```sh
python -m IGMiRAG.query.demo_query --config Test/IGMi_config.yaml --question "In what year was the Aurora Project launched?"
```

The expected key fact is **2019**. The sample index, query records, and answers
are saved under `Test/cache/`, `Test/records/`, and `Test/results/`. Use `--help`
for query options, including `--mode search` and `--save-name`.

## Data Preparation

### Prepared benchmarks

The repository includes prepared retrieval corpora and question files:

| Task | Data directory | Corpus files |
| --- | --- | --- |
| Simple and multi-hop QA | [dataset_multihop/](IGMiRAG/evaluate/reproduce/dataset_multihop/) | `{dataset}_corpus.json` for `popqa`, `musique`, `hotpotqa`, and `2wikimultihopqa` |
| Explanatory QA | [dataset_textbook/](IGMiRAG/evaluate/reproduce/dataset_textbook/) | `mix_unique_contexts.json`, `pathology_unique_contexts.json` |

Create a run directory for each dataset and copy its corpus into
`runs/<dataset>/input/`. The evaluators load question and reference-answer files
automatically from their bundled locations. See the
[data guide](IGMiRAG/evaluate/reproduce/README.md) for file layouts and JSON formats.

### Your own corpus

Create a data directory and configuration:

```sh
python -m IGMiRAG.config --folder runs/my_corpus
```

Add nonempty UTF-8 `.txt` files directly to `runs/my_corpus/input/`, then run:

```sh
python -m IGMiRAG.build.demo_build --config runs/my_corpus/IGMi_config.yaml
python -m IGMiRAG.query.demo_query --config runs/my_corpus/IGMi_config.yaml --question "Your question"
```

`config.main_folder` is resolved relative to the YAML file. With the generated
`main_folder: .`, inputs and outputs stay alongside that configuration. Use a
new data directory when changing the corpus, model, or index settings. When
changing the embedding model, set `config.dim` to its vector dimension.

## Evaluation

| Task | Datasets | Metrics | Guide |
| --- | --- | --- | --- |
| Simple QA | `popqa` | EM, F1 | [Simple-QA evaluation](IGMiRAG/evaluate/README.md#simple-qa) |
| Multi-hop QA | `musique`, `hotpotqa`, `2wikimultihopqa` | EM, F1 | [Multi-hop-QA evaluation](IGMiRAG/evaluate/README.md#multi-hop-qa) |
| Explanatory QA | `mix`, `pathology` | EM, Recall, Precision, F1 (LLM-based) | [Explanatory-QA evaluation](IGMiRAG/evaluate/README.md#explanatory-qa) |

Simple and multi-hop QA sample **1000 questions per dataset** by default;
explanatory QA samples **100**. Both evaluators use sampling seed **77**.
For explanatory QA, EM, Recall, and Precision are LLM-assigned scores;
F1 is calculated from the latter two.

For example, evaluate 10 PopQA questions in PowerShell after configuring API access:

```powershell
python -m IGMiRAG.config --folder runs/popqa
Copy-Item IGMiRAG/evaluate/reproduce/dataset_multihop/popqa_corpus.json runs/popqa/input/
python -m IGMiRAG.evaluate.eval4qa_demo --config runs/popqa/IGMi_config.yaml --dataset popqa --limit 10
```

`--limit` sets the number of sampled questions; indexing uses the supplied
corpus. Add `--skip-build` to reuse a completed index for the same corpus and
model settings. The [evaluation guide](IGMiRAG/evaluate/README.md) includes Bash
commands, judge configuration, and output locations.

## Repository Contents

| Path | Contents |
| --- | --- |
| `IGMiRAG/build/`, `IGMiRAG/query/` | Index construction, retrieval, and answer generation |
| `IGMiRAG/config/`, `IGMiRAG/utils/prompt/` | Configuration and prompts |
| `IGMiRAG/evaluate/` | Evaluation utilities, prepared benchmarks, and detailed guides |
| `Test/` | Sample corpus and demo configuration |
| `doc/` | Framework and intuition figures |
| `results/` | Saved main, ablation, parameter-sensitivity, and additional experiments |
| `p_value_caculate.py`, `p_value_aigc.py` | Analysis scripts for saved per-question scores |

`runs/` holds local corpora, configurations, and outputs. The `.gitignore`
excludes this directory, generated demo outputs, logs, and editor settings.

## Citation

If you use IGMiRAG in your research, please cite:

```bibtex
@misc{hou2026igmirag,
  title = {{IGMiRAG}: Intuition-Guided Retrieval-Augmented Generation with Adaptive Mining of In-Depth Memory},
  author = {Xingliang Hou and Yuyan Liu and Qi Sun and Haoxiu Wang and
            Hao Hu and Shaoyi Du and Zhiqiang Tian},
  year = {2026},
  eprint = {2602.07525},
  archivePrefix = {arXiv},
  primaryClass = {cs.IR},
  url = {https://arxiv.org/abs/2602.07525}
}
```
