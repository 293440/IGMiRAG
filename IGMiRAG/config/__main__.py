"""Create a portable configuration and an empty input directory."""
import argparse
from pathlib import Path

from .IGMi_config import IGMiConfig


def main(argv=None):
    parser = argparse.ArgumentParser(description="Create an IGMiRAG data directory.")
    parser.add_argument("-f", "--folder", required=True)
    args = parser.parse_args(argv)
    folder = Path(args.folder).expanduser().resolve()
    (folder / "input").mkdir(parents=True, exist_ok=True)
    IGMiConfig.create_config_file(str(folder))


if __name__ == "__main__":
    main()
