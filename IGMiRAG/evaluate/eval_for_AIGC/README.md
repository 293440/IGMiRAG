# Explanatory-QA evaluation

This directory contains the model-based explanatory-QA evaluator. Use the
documented entrypoint from the repository root:

```sh
python -m IGMiRAG.evaluate.eval4AIGC_demo --config runs/mix/IGMi_config.yaml --dataset mix --limit 10
```

First create the run directory, configure API access, and copy the matching
retrieval corpus as described in the
[evaluation guide](../README.md#explanatory-qa). Dataset choices are `mix` and
`pathology`. The bundled question files are loaded automatically; question
generation is not required for this workflow.

The judge reads `IGMIRAG_JUDGE_API_KEY`, `IGMIRAG_JUDGE_BASE_URL`, and
`IGMIRAG_JUDGE_MODEL`. The key and endpoint fall back to `OPENAI_API_KEY` and
`OPENAI_BASE_URL`; the default judge model is `gpt-4o-mini`. Judging makes
additional model requests. Results include Exact Match, Recall, Precision,
and F1 as computed by the existing model-based scoring procedure, and are saved
under the run directory's `eval/eval4AIGC/` folder.

`extract_multi_hop_q.py` is a separate research utility for generating questions.
Its paths and settings must be reviewed before use. It is not part of the
quick-start commands or the validated build/query workflow.
