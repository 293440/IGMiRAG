"""Shared command-line setup for the QA and explanatory-QA demos."""
import argparse
import asyncio
import json
import time

from IGMiRAG import IGMiConfig, IGMiRAG_build, IGMiRAG_query
from IGMiRAG.query.utils.query_param import EvalParam, PathParam, QueryParam


async def run_pipeline(config, params, questions, *, build_index):
    # The model clients are shared by both stages and must use one event loop.
    if build_index:
        await IGMiRAG_build(config)._run_async()
    return await IGMiRAG_query(config).query(questions, params)


def main(evaluation_type, argv=None):
    is_qa = evaluation_type == "qa"
    datasets = ("popqa", "musique", "hotpotqa", "2wikimultihopqa") if is_qa else ("mix", "pathology")
    parser = argparse.ArgumentParser(description=f"Build, query and evaluate IGMiRAG ({evaluation_type}).")
    parser.add_argument("--config", required=True, help="Configuration for the selected dataset's corpus")
    parser.add_argument("--dataset", required=True, choices=datasets)
    parser.add_argument("--limit", type=int, default=1000 if is_qa else 100,
                        help="Number of evaluation questions (sampling seed: 77)")
    parser.add_argument("--save-name", help="Name of the query/evaluation output directory")
    parser.add_argument("--skip-build", action="store_true", help="Query an already built index")
    args = parser.parse_args(argv)
    if args.limit <= 0:
        parser.error("--limit must be a positive integer")
    try:
        config = IGMiConfig.from_file(args.config)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    name = args.save_name or f"{args.dataset}_{evaluation_type}"
    params = QueryParam(mode="answer", is_eval=True, opt_mode="record", query_name=name,
                        eval_param=EvalParam(dataset=args.dataset, type=evaluation_type, metric=["EM", "F1"]),
                        path_param=PathParam(save_path=name))
    if is_qa:
        from .eval_for_qa.evaluator4qa import Evaluator4qa
        evaluator = Evaluator4qa(config, params, sample_size=args.limit)
    else:
        from .llm_config import LLM_API_KEY
        if not LLM_API_KEY:
            parser.error("Set IGMIRAG_JUDGE_API_KEY or OPENAI_API_KEY for the AIGC evaluator")
        from .eval_for_AIGC.evaluator4aigc import Evaluator4aigc
        evaluator = Evaluator4aigc(config, params, sample_size=args.limit)
    start = time.monotonic()
    print(f"{args.dataset}: evaluating {len(evaluator.all_queries)} questions")
    results = asyncio.run(run_pipeline(config, params, evaluator.all_queries,
                                      build_index=not args.skip_build))
    if results is None or len(results) != len(evaluator.all_queries):
        raise RuntimeError("Query failed; evaluation was not run. See the preceding error")
    metrics = evaluator.get_eval_results(results)
    print(json.dumps({args.dataset: metrics}, ensure_ascii=False, indent=2))
    print(f"Elapsed: {time.monotonic() - start:.2f} seconds")
