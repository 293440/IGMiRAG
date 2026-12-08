"""Build an index: python -m IGMiRAG.build.demo_build --config PATH."""
import argparse

from IGMiRAG.build.IGMiRAG_build import IGMiRAG_build
from IGMiRAG.config import IGMiConfig


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build the IGMiRAG HHHG and HNSW indexes.")
    parser.add_argument("--config", required=True, help="Path to IGMi_config.yaml")
    args = parser.parse_args(argv)
    try:
        config = IGMiConfig.from_file(args.config)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    IGMiRAG_build(config).run()


if __name__ == "__main__":
    main()
