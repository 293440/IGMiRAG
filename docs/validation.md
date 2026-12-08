# Validation and reproducibility

The [quick start](../README.md#quick-start) exercises the pipeline with a small
fictional corpus. The checks described here establish the scope of that
validation; they do not establish full benchmark accuracy or reproduce all
paper results.

## Offline checks

Run from the repository root in the Python 3.10 environment:

```sh
python -m pip check
python -m unittest discover -s tests -v
```

The 13 regression checks in [tests/test_entrypoints.py](../tests/test_entrypoints.py)
cover configuration paths, environment-variable fallback, command entrypoints,
and evaluation sampling without sending model requests. They do not verify
that the known incremental-update, cache-recovery, or retry issues have been
fixed; those issues remain documented in the
[usage guide](usage.md#troubleshooting).

## Workflows exercised

| Workflow | Validation scope |
| --- | --- |
| Installation | Full dependency installation and `pip check` in a clean Python 3.10 environment on Windows |
| Offline checks | All 13 regression checks passed |
| Sample build and query | The three-document demo built an index and answered the two example factual questions through a real API |
| QA evaluation | A two-question PopQA integration run using a small corresponding corpus exercised building, answering, and scoring |
| Explanatory-QA evaluation | Entrypoint and data-loading checks passed; live model-based judging was not run |
| Full paper experiments | Not rerun as part of these checks |

The demo model, concurrency, and sample data are intended for getting started.
They are not a complete specification of the paper's experimental settings.
Model responses can vary, and success on the sample corpus is not a measure of
benchmark accuracy.

## Saved experimental records

The [results directory](../results/) contains retained research artifacts:

| Directory | Contents |
| --- | --- |
| `results/01-main_results/` | Main experiment results |
| `results/02-ablation/` | Ablation results |
| `results/03-hyperparameter_sensitivity/` | Parameter studies |
| `results/04-discussions/` | Additional experiments |

Some original detailed records are missing, as documented by the existing
`Note.txt` and `Not Found.txt` files. The saved files have not been regenerated
by the quick-start validation.

`p_value_caculate.py` and `p_value_aigc.py` are research analysis scripts for
saved per-question scores. Inspect their selected datasets and result paths
before use, and ensure the compared scores correspond to the same questions
in the same order.

For a new experiment, record the corpus, model and embedding settings, index and
retrieval parameters, evaluation sample count, and judge settings alongside the
results. The evaluation CLIs use sampling seed 77; see the
[evaluation guide](../IGMiRAG/evaluate/README.md).
