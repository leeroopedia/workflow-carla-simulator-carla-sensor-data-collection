"""Tests for configuration loading and validation."""

import os
import tempfile

import pytest
import yaml

from src.utils.config import load_config


def _write_config(config: dict) -> str:
    """Write a config dict to a temporary YAML file and return the path."""
    fd, path = tempfile.mkstemp(suffix=".yaml")
    with os.fdopen(fd, "w") as f:
        yaml.dump(config, f)
    return path


def test_load_valid_config():
    config = {
        "server": {"host": "localhost", "port": 2000},
        "simulation": {"synchronous_mode": True, "fixed_delta_seconds": 0.05},
        "sensors": {
            "front_rgb": {
                "type": "sensor.camera.rgb",
                "attributes": {"image_size_x": "640"},
                "transform": {
                    "location": {"x": 1.5, "y": 0.0, "z": 2.4},
                    "rotation": {"pitch": 0.0, "yaw": 0.0, "roll": 0.0},
                },
            }
        },
    }
    path = _write_config(config)
    try:
        loaded = load_config(path)
        assert loaded["server"]["host"] == "localhost"
        assert loaded["sensors"]["front_rgb"]["type"] == "sensor.camera.rgb"
    finally:
        os.unlink(path)


def test_load_missing_file():
    with pytest.raises(FileNotFoundError):
        load_config("/nonexistent/config.yaml")


def test_load_missing_sensors_section():
    config = {
        "server": {"host": "localhost"},
        "simulation": {"synchronous_mode": True},
    }
    path = _write_config(config)
    try:
        with pytest.raises(ValueError, match="sensors"):
            load_config(path)
    finally:
        os.unlink(path)


def test_load_empty_sensors():
    config = {
        "server": {"host": "localhost"},
        "simulation": {"synchronous_mode": True},
        "sensors": {},
    }
    path = _write_config(config)
    try:
        with pytest.raises(ValueError, match="At least one sensor"):
            load_config(path)
    finally:
        os.unlink(path)


def test_load_sensor_missing_type():
    config = {
        "server": {"host": "localhost"},
        "simulation": {"synchronous_mode": True},
        "sensors": {
            "broken": {
                "attributes": {},
                "transform": {"location": {"x": 0}, "rotation": {"yaw": 0}},
            }
        },
    }
    path = _write_config(config)
    try:
        with pytest.raises(ValueError, match="missing required 'type'"):
            load_config(path)
    finally:
        os.unlink(path)
