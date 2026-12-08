# IGMiRAG

**Intuition-Guided Retrieval-Augmented Generation with Adaptive Mining of In-Depth Memory**

IGMiRAG organizes knowledge in a Hierarchical Heterogeneous Hypergraph (HHHG)
and retrieves it through an intuition-inspired strategy followed by
preference-aware bidirectional diffusion. This repository contains the research
implementation, evaluation tools, prepared benchmark inputs, and saved results.

[![Intuition-inspired memory and reasoning](doc/human_intuition.png)](doc/human_intuition.pdf)

*Click the figure to view the PDF.*

The framework combines:

- **Hierarchical memory:** entities and relations at multiple granularities,
  connected through hyperedges.
- **Strategy-guided retrieval:** query analysis selects memory anchors and
  guides the depth and scope of retrieval.
- **Preference-aware bidirectional diffusion:** retrieval explores abstract
  knowledge and supporting details across memory layers.
- **Dual-focus retrieval:** semantic and lexical retrieval support anchor
  selection and context construction.

![IGMiRAG framework](doc/IGMiRAG_framework.png)

## Installation

Use **Python 3.10**. Installation and the documented entrypoints have been
checked in a clean Python 3.10 environment on Windows. Run all commands from the
**repository root**, containing `requirements.txt`, `Test/`, and `IGMiRAG/`.

```sh
conda create -n igmirag310 python=3.10 -y
conda activate igmirag310
python -m pip install -r requirements.txt
python -m pip check
```

Use the module commands below; no `PYTHONPATH` or IDE import-path changes are
required. Python 3.12 and the legacy Gemini provider branches are not supported
by this setup.

## Quick start

### 1. Configure API access

[Test/IGMi_config.yaml](Test/IGMi_config.yaml) uses `gpt-4o-mini` and
`text-embedding-3-small` with 1536-dimensional embeddings. The service must
support structured chat output and the selected embedding model.

The committed `api_keys` and `service_url` fields are empty strings (`""`). They
read `OPENAI_API_KEY` and `OPENAI_BASE_URL` when empty; nonempty YAML values take
precedence. **Fill in your key below before running.** For a custom endpoint,
fill in and uncomment the base-URL line; otherwise leave that variable unset.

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

Keep real credentials out of committed files. See the
[configuration guide](docs/usage.md#api-configuration) for model settings and
environment-variable behavior.

### 2. Build and query

`Test/input/` contains three short fictional documents. The demo makes real API
requests and can incur charges. Build the index and enter `y` when prompted:

```sh
python -m IGMiRAG.build.demo_build --config Test/IGMi_config.yaml
```

After the build reaches `FINISHED`, ask a question:

```sh
python -m IGMiRAG.query.demo_query --config Test/IGMi_config.yaml --question "In what year was the Aurora Project launched?"
```

The expected key fact is **2019**. Generated files stay under `Test/`.
For your own nonempty UTF-8 text files, create a separate data directory:

```sh
python -m IGMiRAG.config --folder runs/my_corpus
```

Follow [Using your own corpus](docs/usage.md#using-your-own-corpus) to add inputs
and run with the new configuration. Query options and output paths are also
documented in the [usage guide](docs/usage.md).

## Evaluation

| Task | Datasets | Default question count | Guide |
| --- | --- | --- | --- |
| Short-answer QA | `popqa`, `musique`, `hotpotqa`, `2wikimultihopqa` | 1000 | [QA evaluation](IGMiRAG/evaluate/README.md#short-answer-qa) |
| Explanatory QA | `mix`, `pathology` | 100 | [Explanatory-QA evaluation](IGMiRAG/evaluate/README.md#explanatory-qa) |

For example, run PopQA in PowerShell after configuring API access:

```powershell
python -m IGMiRAG.config --folder runs/popqa
Copy-Item IGMiRAG/evaluate/reproduce/dataset_multihop/popqa_corpus.json runs/popqa/input/
python -m IGMiRAG.evaluate.eval4qa_demo --config runs/popqa/IGMi_config.yaml --dataset popqa --limit 10
```

**`--limit` controls the question count, not the corpus size or indexing cost.**
Use `--skip-build` only with a completed index for the same corpus and model
settings. The [evaluation guide](IGMiRAG/evaluate/README.md) includes Bash
commands, judge configuration, sampling, and output locations.

## Known limitations

- **Incremental updates and cache recovery:** content changes under unchanged
  filenames can be missed, and cache validation can delete existing cache files.
  Build changed corpora or configurations in a new data directory.
- **API failures:** some extraction loops can retry indefinitely when no result
  is returned. Monitor usage and stop repeated failures before correcting the
  API configuration or quota.
- **Inputs:** use nonempty UTF-8 text or the documented corpus JSON formats.
  Markdown and empty-text handling are incomplete. See
  [troubleshooting](docs/usage.md#troubleshooting) for further details.

The demo exercises the pipeline; it does not reproduce the full paper results.
See [validation and reproducibility](docs/validation.md) for tested workflows,
offline checks, and the scope of the saved experimental records.

## Repository contents

| Path | Contents |
| --- | --- |
| `IGMiRAG/build/`, `IGMiRAG/query/` | Index construction, retrieval, and answer generation |
| `IGMiRAG/config/`, `IGMiRAG/utils/prompt/` | Configuration and prompts |
| `IGMiRAG/evaluate/` | Evaluation utilities and prepared benchmark inputs |
| `Test/`, `tests/` | Sample corpus and offline regression checks |
| `doc/`, `docs/` | Figures and detailed documentation |
| `results/` | Saved main, ablation, parameter-sensitivity, and additional experiments |
| `p_value_caculate.py`, `p_value_aigc.py` | Analysis scripts for saved per-question scores |

Keep private corpora and local configurations under `runs/`. The `.gitignore`
excludes local runs, demo outputs, logs, and editor settings while keeping the
sample inputs, blank templates, benchmark files, and saved paper results.
