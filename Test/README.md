## Quick start

Follow the environment and API setup in the root README. Run these commands from
the repository root with Python 3.10:

```sh
python -m IGMiRAG.build.demo_build --config Test/IGMi_config.yaml
python -m IGMiRAG.query.demo_query --config Test/IGMi_config.yaml --question "In what year was the Aurora Project launched?"
```

The included text documents are fictional smoke-test inputs. The expected key
fact is **2019**. Building and querying use your configured API.

`main_folder: .` in this directory's YAML refers to `Test/`, so generated caches
and results stay alongside `input/`. For your own corpus, create a new directory
with `python -m IGMiRAG.config --folder runs/my_corpus` and use its configuration.
