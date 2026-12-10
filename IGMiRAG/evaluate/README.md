# Evaluation

Follow the [installation and API setup](../../README.md#installation) first.
Run all commands from the repository root. Evaluation builds an index,
generates answers, and scores them; use a separate data directory and the
matching corpus for each dataset.

`--limit` sets the number of sampled questions; indexing uses the supplied
corpus. The [quick start](../../README.md#quick-start) provides a three-document
build-and-query example.

## Short-answer QA

Simple QA and multi-hop QA both use `IGMiRAG.evaluate.eval4qa_demo`.
For each dataset, the default sample size is 1000 questions, selected with
seed 77 and scored with Exact Match and F1. Use `--limit` to choose a sample
size within the available dataset.

### Simple QA

The dataset is `popqa`. Create the PopQA data directory:

```sh
python -m IGMiRAG.config --folder runs/popqa
```

Copy the corpus in PowerShell:

```powershell
Copy-Item IGMiRAG/evaluate/reproduce/dataset_multihop/popqa_corpus.json runs/popqa/input/
```

Or in Bash:

```sh
cp IGMiRAG/evaluate/reproduce/dataset_multihop/popqa_corpus.json runs/popqa/input/
```

Then evaluate:

```sh
python -m IGMiRAG.evaluate.eval4qa_demo --config runs/popqa/IGMi_config.yaml --dataset popqa --limit 10
```

### Multi-hop QA

Dataset choices are `musique`, `hotpotqa`, and `2wikimultihopqa`.
Follow the same workflow above with the matching `{dataset}_corpus.json`,
a separate run directory, and the corresponding `--dataset` value. For
example, HotpotQA uses `hotpotqa_corpus.json`, `runs/hotpotqa/`, and
`--dataset hotpotqa`.

## Explanatory QA

Dataset choices are `mix` and `pathology`. Create the Mix data directory:

```sh
python -m IGMiRAG.config --folder runs/mix
```

Copy the corpus in PowerShell:

```powershell
Copy-Item IGMiRAG/evaluate/reproduce/dataset_textbook/mix_unique_contexts.json runs/mix/input/
```

Or in Bash:

```sh
cp IGMiRAG/evaluate/reproduce/dataset_textbook/mix_unique_contexts.json runs/mix/input/
```

Then evaluate using the bundled questions:

```sh
python -m IGMiRAG.evaluate.eval4AIGC_demo --config runs/mix/IGMi_config.yaml --dataset mix --limit 10
```

For Pathology, use `pathology_unique_contexts.json`, a separate run directory,
and `--dataset pathology`. The default sample size is 100 questions, selected
with seed 77. Configure the model-based judge with these environment variables:

| Variable | Fallback |
| --- | --- |
| `IGMIRAG_JUDGE_API_KEY` | `OPENAI_API_KEY` |
| `IGMIRAG_JUDGE_BASE_URL` | `OPENAI_BASE_URL`, then the default endpoint |
| `IGMIRAG_JUDGE_MODEL` | `gpt-4o-mini` |

The existing scoring procedure reports Exact Match, Recall, Precision, and F1.
The evaluator loads the bundled questions automatically.

## Reuse an index and locate outputs

Add `--skip-build` to reuse a completed index for the same corpus and model
settings. `--save-name` selects the run's output name. Query records and answers
are stored under the data directory's `records/` and `results/`; evaluation
scores are stored under `eval/eval4qa/` or `eval/eval4AIGC/`.

Use `--help` to list evaluation options. Create a new run directory for each
corpus, model, or index configuration. The [data guide](reproduce/README.md)
describes dataset files and corpus formats.

Saved experimental results are available in [results/](../../results/).
The `p_value_caculate.py` and `p_value_aigc.py` scripts compare per-question
scores. Set their dataset and result paths, with scores aligned to the same
question order.
