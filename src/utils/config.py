"""Configuration loading from YAML files."""

import logging
from pathlib import Path
from typing import Any, Dict

import yaml

logger = logging.getLogger(__name__)


def load_config(config_path: str) -> Dict[str, Any]:
    """Load and validate a YAML configuration file.

    Args:
        config_path: Path to the YAML configuration file.

    Returns:
        Parsed configuration dictionary.

    Raises:
        FileNotFoundError: If the config file does not exist.
        ValueError: If required configuration sections are missing.
    """
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")

    with open(path, "r") as f:
        config = yaml.safe_load(f)

    _validate_config(config)
    logger.info("Loaded configuration from: %s", config_path)
    return config


def _validate_config(config: Dict[str, Any]) -> None:
    """Check that required configuration sections are present."""
    required_sections = ["server", "simulation", "sensors"]
    for section in required_sections:
        if section not in config:
            raise ValueError(f"Missing required configuration section: '{section}'")

    if not config["sensors"]:
        raise ValueError("At least one sensor must be configured")

    for name, sensor_cfg in config["sensors"].items():
        if "type" not in sensor_cfg:
            raise ValueError(f"Sensor '{name}' is missing required 'type' field")
        if "transform" not in sensor_cfg:
            raise ValueError(f"Sensor '{name}' is missing required 'transform' field")
