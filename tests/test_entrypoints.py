"""Offline regression checks for the documented configuration and CLI contract."""
import copy
import asyncio
import importlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import yaml

from IGMiRAG.config import IGMiConfig
from IGMiRAG.config.load_config import load_config_dict
from IGMiRAG.evaluate.eval_for_qa.evaluator4qa import Evaluator4qa
from IGMiRAG.evaluate.eval_for_AIGC.evaluator4aigc import Evaluator4aigc
from IGMiRAG.query.utils.query_param import EvalParam, QueryParam

ROOT = Path(__file__).resolve().parents[1]
MODULES = ("IGMiRAG.build.demo_build", "IGMiRAG.query.demo_query",
           "IGMiRAG.evaluate.eval4qa_demo", "IGMiRAG.evaluate.eval4AIGC_demo")
TEMPLATE = {
    "config": {"main_folder": "."},
    "model_config": {"service_provider": "openai", "model_name": "gpt-4o-mini"},
    "embedding_config": {"service_provider": "openai_embedding", "embedding_model_name": "text-embedding-3-small"},
}


class ConfigurationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name) / "data with spaces"
        self.directory.mkdir()
        self.path = self.directory / "config.yaml"
        self.env = patch.dict(os.environ, {"OPENAI_API_KEY": "offline-test-key", "OPENAI_BASE_URL": "https://example.invalid/v1"})
        self.env.start()
        self.addCleanup(self.env.stop)

    def write(self, config):
        self.path.write_text(yaml.safe_dump(config, allow_unicode=True), encoding="utf-8")

    def test_relative_folder_uses_yaml_location_from_another_cwd(self):
        config = copy.deepcopy(TEMPLATE)
        config["config"]["main_folder"] = "../corpus"
        self.write(config)
        old = Path.cwd()
        try:
            os.chdir(Path(self.temp.name))
            actual = load_config_dict(self.path)["config"]["main_folder"]
        finally:
            os.chdir(old)
        self.assertEqual(Path(actual), (self.directory / "../corpus").resolve())

    def test_absolute_folder_is_preserved(self):
        config = copy.deepcopy(TEMPLATE)
        config["config"]["main_folder"] = str(self.directory)
        self.write(config)
        self.assertEqual(Path(load_config_dict(self.path)["config"]["main_folder"]), self.directory.resolve())

    def test_environment_fallback_and_yaml_precedence(self):
        config = copy.deepcopy(TEMPLATE)
        config["model_config"].update(api_keys="explicit-test-key", service_url="https://explicit.invalid/v1")
        self.write(config)
        actual = load_config_dict(self.path)
        self.assertEqual(actual["model_config"]["api_keys"], "explicit-test-key")
        self.assertEqual(actual["model_config"]["service_url"], "https://explicit.invalid/v1")
        self.assertEqual(actual["embedding_config"]["api_keys"], "offline-test-key")
        self.assertEqual(actual["embedding_config"]["service_url"], "https://example.invalid/v1")

    def test_missing_or_invalid_config_has_clear_error(self):
        with self.assertRaisesRegex(FileNotFoundError, "Configuration file not found"):
            load_config_dict(self.path)
        self.path.write_text("- invalid\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "YAML mapping"):
            load_config_dict(self.path)
        self.path.write_text("model_config: [", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Invalid YAML"):
            load_config_dict(self.path)

    def test_missing_key_is_rejected_before_client_initialization(self):
        self.write(TEMPLATE)
        with patch.dict(os.environ, {"OPENAI_API_KEY": ""}):
            with self.assertRaisesRegex(ValueError, "OPENAI_API_KEY"):
                load_config_dict(self.path)

    def test_generated_config_is_portable_and_existing_file_is_preserved(self):
        path = Path(IGMiConfig.create_config_file(str(self.directory)))
        self.assertEqual(yaml.safe_load(path.read_text(encoding="utf-8"))["config"]["main_folder"], ".")
        original = path.read_bytes()
        IGMiConfig.create_config_file(str(self.directory))
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(Path(load_config_dict(path)["config"]["main_folder"]), self.directory.resolve())


class EntrypointTests(unittest.TestCase):
    def run_module(self, module, *args):
        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        env.pop("OPENAI_API_KEY", None)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        return subprocess.run([sys.executable, "-m", module, *args], cwd=ROOT,
                              env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)

    def test_help_works_for_all_four_documented_commands(self):
        for module in MODULES:
            with self.subTest(module=module):
                result = self.run_module(module, "--help")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("--config", result.stdout)

    def test_missing_config_returns_failure_without_api_call(self):
        for module in MODULES:
            extra = ["--question", "test"] if ".query." in module else []
            if ".evaluate." in module:
                extra = ["--dataset", "mix" if "AIGC" in module else "popqa"]
            with self.subTest(module=module):
                result = self.run_module(module, "--config", "missing-audit-config.yaml", *extra)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Configuration file not found", result.stderr)

    def test_importing_entrypoints_does_not_parse_arguments_or_start_build(self):
        with patch.object(sys, "argv", ["test", "--not-a-real-argument"]):
            for module in MODULES:
                importlib.import_module(module)

    def test_invalid_sample_count_is_rejected_before_loading_config(self):
        result = self.run_module("IGMiRAG.evaluate.eval4qa_demo", "--config", "missing.yaml", "--dataset", "popqa", "--limit", "0")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--limit must be a positive integer", result.stderr)


class EvaluationSamplingTests(unittest.TestCase):
    def test_build_and_query_share_an_event_loop_and_skip_build_is_honored(self):
        from IGMiRAG.evaluate.cli import run_pipeline
        loops = []

        class Builder:
            def __init__(self, config):
                pass

            async def _run_async(self):
                loops.append(("build", asyncio.get_running_loop()))

        class Query:
            def __init__(self, config):
                pass

            async def query(self, questions, params):
                loops.append(("query", asyncio.get_running_loop()))
                return ["test answer"]

        with patch("IGMiRAG.evaluate.cli.IGMiRAG_build", Builder), patch("IGMiRAG.evaluate.cli.IGMiRAG_query", Query):
            result = asyncio.run(run_pipeline(None, None, ["question"], build_index=True))
            self.assertEqual(result, ["test answer"])
            self.assertEqual([kind for kind, _ in loops], ["build", "query"])
            self.assertIs(loops[0][1], loops[1][1])
            loops.clear()
            asyncio.run(run_pipeline(None, None, ["question"], build_index=False))
            self.assertEqual([kind for kind, _ in loops], ["query"])

    def test_qa_limit_uses_real_bundled_data_with_repeatable_sampling(self):
        params = QueryParam(eval_param=EvalParam(dataset="popqa"))
        first = Evaluator4qa(None, params, sample_size=2)
        second = Evaluator4qa(None, params, sample_size=2)
        self.assertEqual(len(first.all_queries), 2)
        self.assertEqual(len(first.gold_answers), 2)
        self.assertEqual(first.all_queries, second.all_queries)

    def test_aigc_limit_uses_real_bundled_data(self):
        params = QueryParam(eval_param=EvalParam(dataset="mix", type="AIGC"))
        evaluator = Evaluator4aigc(None, params, sample_size=2)
        self.assertEqual(len(evaluator.all_queries), 2)
        self.assertEqual(len(evaluator.gold_answers), 2)


if __name__ == "__main__":
    unittest.main()
