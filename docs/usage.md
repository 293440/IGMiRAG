# Configuration and usage

Start with the [installation and demo](../README.md#installation). Run all
commands from the repository root using Python 3.10 and the installed
`requirements.txt`. The dependency list includes `ruamel.yaml`,
`hypergraph-db==0.3.0`, and `hnswlib-noderag==0.8.2`.

## API configuration

The demo uses [Test/IGMi_config.yaml](../Test/IGMi_config.yaml). New data
directories use the template in
[IGMiRAG/config/IGMi_config.yaml](../IGMiRAG/config/IGMi_config.yaml).

| Setting | Demo value |
| --- | --- |
| Chat provider / model | `openai` / `gpt-4o-mini` |
| Embedding provider / model | `openai_embedding` / `text-embedding-3-small` |
| Embedding dimension (`config.dim`) | `1536` |
| Maximum concurrent requests per client (`rate_limit`) | `2` |

For both the chat and embedding clients, empty `api_keys` and `service_url`
fields read `OPENAI_API_KEY` and `OPENAI_BASE_URL`. Nonempty YAML values take
precedence. If no base URL is configured, the client uses its default endpoint.
The process reads environment variables directly; it does **not** automatically
load a `.env` file.

The service must support structured chat output and the selected embedding
model. When changing the embedding model, check its vector dimension, update
`config.dim` if needed, and build a new index. Use a concurrency appropriate for
your provider. The supplied settings are for the demo and are not a complete
specification of the paper's experiments.

Keep the committed templates' credential fields empty. For separate chat and
embedding services, put their settings in a local configuration under `runs/`.

## Additional demo questions and query options

After building the sample index, this second question should identify
**Solhaven**:

```sh
python -m IGMiRAG.query.demo_query --config Test/IGMi_config.yaml --question "In which city is the observatory hosting the Aurora Project Helios Array located?"
```

Model wording may vary. The CLI supports:

| Option | Behavior |
| --- | --- |
| `--question`, `-q` | Question to ask; repeat the option to submit multiple questions |
| `--mode answer` | Retrieve context and generate an answer; this is the default |
| `--mode search` | Return retrieved context; query analysis and embedding still call the API |
| `--save-name` | Name of the run's output subdirectory; defaults to `demo_query` |
| `--help` | Show the available arguments |

## Using your own corpus

Create a separate directory for each corpus or experiment:

```sh
python -m IGMiRAG.config --folder runs/my_corpus
```

This creates `runs/my_corpus/input/` and `runs/my_corpus/IGMi_config.yaml`
without overwriting an existing configuration. Add nonempty UTF-8 `.txt` files
directly to `input/`, then run:

```sh
python -m IGMiRAG.build.demo_build --config runs/my_corpus/IGMi_config.yaml
python -m IGMiRAG.query.demo_query --config runs/my_corpus/IGMi_config.yaml --question "Your question"
```

The reader also accepts the prepared benchmark corpus JSON formats described in
[the data guide](../IGMiRAG/evaluate/reproduce/README.md#corpus-formats).
Arbitrary JSON, Markdown, PDF, and Word files are not supported by this
documented workflow.

For changes to corpus contents, models, or index settings, create a **new data
directory** and build there. Current incremental and cache-recovery behavior is
described below.

## Paths and outputs

`config.main_folder` is resolved **relative to the YAML file**. The `--config`
argument is resolved relative to the terminal's working directory unless it is
absolute. With `main_folder: .`, the YAML and the following directories share
the same parent:

| Directory | Contents |
| --- | --- |
| `input/` | Source corpus |
| `cache/` | Intermediate data, `HHHG.hgdb`, and HNSW indexes |
| `info/` | Build state, document information, and local logs |
| `records/` | Query records |
| `results/` | Query answers and retrieved context |
| `eval/` | Evaluation scores |

A successful demo build reaches `FINISHED`, creates `Test/cache/HHHG.hgdb` and
the HNSW indexes, and records its state in `Test/info/state.json`. Query
`--save-name` selects a subdirectory within the run's `records/` and `results/`.
Evaluation output locations are described in the
[evaluation guide](../IGMiRAG/evaluate/README.md#reuse-an-index-and-locate-outputs).

The root `.gitignore` excludes generated demo artifacts and everything under
`runs/`. Keep private inputs and local configurations there; do not place real
credentials in the committed YAML templates.

## Troubleshooting

| Area | Current behavior and practical guidance |
| --- | --- |
| Incremental updates | Changes to file contents under unchanged filenames can be missed. Build changed corpora in a new data directory. |
| Cache recovery | Cache validation can delete existing cache files when the document pipeline is re-entered. Use a new data directory for a changed corpus or configuration. |
| API failures | Some extraction loops can retry indefinitely when the model repeatedly returns no result. Monitor API usage and stop repeated failures; correct the key, endpoint, model, or quota before retrying. |
| Error reporting | Some build exception paths can replace the original error with a secondary exception. Check earlier console messages and local logs. |
| Input files | Use nonempty UTF-8 text or the documented corpus JSON schemas. Markdown handling and empty-text handling are incomplete. |
| Compatibility | Use Python 3.10 and the documented OpenAI-compatible providers. Python 3.12 and the legacy Gemini routes are not supported by this setup. |

Missing configuration files and invalid command-line arguments return a nonzero
exit code with a diagnostic. All build, query, and evaluation entrypoints
provide `--help`.
