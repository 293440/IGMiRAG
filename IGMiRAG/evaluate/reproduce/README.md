# Prepared evaluation data

These files are inputs to the evaluation utilities. Run the commands in the
[evaluation guide](../README.md) from the repository root.

## Dataset layout

| Directory | Files | Purpose |
| --- | --- | --- |
| `dataset_multihop/` | `{dataset}.json` | Questions and reference answers for `popqa`, `musique`, `hotpotqa`, and `2wikimultihopqa` |
| `dataset_multihop/` | `{dataset}_corpus.json` | Prepared retrieval corpus for the matching dataset |
| `dataset_textbook/` | `mix_unique_contexts.json`, `pathology_unique_contexts.json` | Retrieval contexts for explanatory QA |
| `dataset_textbook/{dataset}_qa/` | `1_stage.json`, `2_stage.json`, `3_stage.json` | Question/answer files combined by the explanatory-QA loader |
| `dataset_textbook/{dataset}_qa/` | `*_stage_ref.json` | Additional reference material; these files are not read by the current question loader |

The `sample.json` and `sample_corpus.json` files in `dataset_multihop/` are
additional prepared examples; `sample` is not a dataset option in the evaluation
CLI. The small introductory demo uses `Test/input/` instead.

## Corpus formats

Copy the matching corpus into a new run's `input/` directory. Question and
reference-answer files stay here and are loaded automatically by the evaluators
through paths relative to their Python modules.

The document reader supports two prepared JSON formats:

- A JSON array of objects with `title` and `text` string fields, used by the
  `*_corpus.json` files.
- A JSON array of strings, used by the explanatory-QA context files. Keep
  `unique_contexts` in the filename because the reader uses it to select this
  format.

Save files as UTF-8 JSON using one of these schemas.

## Sampling

The QA CLI samples 1000 questions by default; the explanatory-QA CLI samples 100.
Both use seed 77. `--limit` sets the number of sampled questions; indexing uses
the supplied corpus.
