"""Read a configuration file without depending on the working directory."""
import os
from pathlib import Path

import yaml


def load_config_dict(config_path: str | Path) -> dict:
    path = Path(config_path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Configuration file not found: {path}")
    try:
        with path.open(encoding="utf-8-sig") as stream:
            data = yaml.safe_load(stream)
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML configuration: {path}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"Configuration must be a YAML mapping: {path}")
    for section in ("config", "model_config", "embedding_config"):
        if not isinstance(data.get(section), dict):
            raise ValueError(f"Missing or invalid '{section}' section in {path}")
    main_folder = data["config"].get("main_folder")
    if not isinstance(main_folder, str) or not main_folder.strip():
        raise ValueError("config.main_folder must be a directory; use '.' for the YAML directory")
    folder = Path(main_folder).expanduser()
    if not folder.is_absolute():
        folder = path.parent / folder
    data["config"]["main_folder"] = str(folder.resolve())
    for section, model_field in (("model_config", "model_name"),
                                 ("embedding_config", "embedding_model_name")):
        options = data[section]
        for field in ("service_provider", model_field):
            if not options.get(field):
                raise ValueError(f"{section}.{field} is required")
        if options["service_provider"] in ("openai", "openai_embedding"):
            options["api_keys"] = options.get("api_keys") or os.getenv("OPENAI_API_KEY")
            options["service_url"] = options.get("service_url") or os.getenv("OPENAI_BASE_URL")
            if not options["api_keys"]:
                raise ValueError(f"Set {section}.api_keys or the OPENAI_API_KEY environment variable")
    return data
