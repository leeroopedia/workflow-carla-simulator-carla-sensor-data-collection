"""Sensor spawning, callback registration, and synchronized data collection."""

from src.collection.spawner import SensorSpawner
from src.collection.synchronizer import SensorSynchronizer

__all__ = ["SensorSpawner", "SensorSynchronizer"]
