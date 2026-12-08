# Evaluation

Follow the [installation and API setup](../../README.md#installation) first.
Run all commands from the repository root. Evaluation builds an index,
generates answers, and scores them; use a separate data directory and the
matching corpus for each dataset.

**`--limit` controls only the number of evaluation questions.** It does not
reduce the corpus or indexing cost. Use the three-document demo in the
[quick start](../../README.md#quick-start) for a small first run.

## Short-answer QA

Dataset choices are `popqa`, `musique`, `hotpotqa`, and `2wikimultihopqa`.
Create the PopQA data directory:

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

The default sample size is 1000 questions, selected with seed 77 and scored with
Exact Match and F1. The requested count must not exceed the available examples.
For another QA dataset, use its matching `{dataset}_corpus.json`, a separate run
directory, and the corresponding `--dataset` value.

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
with seed 77. The model-based judge makes additional API requests and uses the
following environment variables:

| Variable | Fallback |
| --- | --- |
| `IGMIRAG_JUDGE_API_KEY` | `OPENAI_API_KEY` |
| `IGMIRAG_JUDGE_BASE_URL` | `OPENAI_BASE_URL`, then the default endpoint |
| `IGMIRAG_JUDGE_MODEL` | `gpt-4o-mini` |

The existing scoring procedure reports Exact Match, Recall, Precision, and F1.
The bundled questions are loaded automatically; generating new questions is
not required for this workflow.

## Reuse an index and locate outputs

Use `--skip-build` only with a completed index for the same corpus and model
settings. `--save-name` selects the run's output name. Query records and answers
are stored under the data directory's `records/` and `results/`; evaluation
scores are stored under `eval/eval4qa/` or `eval/eval4AIGC/`.

All evaluation entrypoints provide `--help`. For changes to corpus contents,
models, or index settings, build in a new data directory because incremental
updates and cache recovery have
[known limitations](../../docs/usage.md#troubleshooting).

See the [data guide](reproduce/README.md) for dataset files and corpus formats,
and [validation and reproducibility](../../docs/validation.md) for the scope of
the checks and saved experimental records.
