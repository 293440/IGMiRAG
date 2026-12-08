"""Query an existing index from the project root with python -m."""
import argparse
import asyncio
import json

from IGMiRAG.config import IGMiConfig
from IGMiRAG.query.IGMiRAG_query import IGMiRAG_query
from IGMiRAG.query.utils.query_param import PathParam, QueryParam


def main(argv=None):
    parser = argparse.ArgumentParser(description="Search an IGMiRAG index or generate answers.")
    parser.add_argument("--config", required=True, help="Path to IGMi_config.yaml")
    parser.add_argument("--question", "-q", action="append", required=True,
                        help="Question to ask; repeat this option for multiple questions")
    parser.add_argument("--mode", choices=("search", "answer"), default="answer")
    parser.add_argument("--save-name", default="demo_query", help="Name of the query record directory")
    args = parser.parse_args(argv)
    if any(not question.strip() for question in args.question):
        parser.error("--question must not be empty")
    try:
        config = IGMiConfig.from_file(args.config)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    params = QueryParam(mode=args.mode, is_eval=False, opt_mode="record",
                        query_name=args.save_name, path_param=PathParam(save_path=args.save_name))
    results = asyncio.run(IGMiRAG_query(config).query(args.question, params))
    if results is None or len(results) != len(args.question):
        raise RuntimeError("Query failed to return the requested results; see the preceding error")
    print(json.dumps([{"question": question, "result": result}
                      for question, result in zip(args.question, results)], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
