"""Sensor mounting position definitions.

Creates CARLA Transform objects that define where each sensor
is mounted relative to the ego vehicle.
"""

import logging
from typing import Dict

import carla

logger = logging.getLogger(__name__)


def create_sensor_transform(transform_config: Dict) -> carla.Transform:
    """Create a CARLA Transform from a configuration dictionary.

    Args:
        transform_config: Dictionary with 'location' and 'rotation' sub-dicts.
            location: {x, y, z} in meters relative to vehicle origin.
            rotation: {pitch, yaw, roll} in degrees.

    Returns:
        carla.Transform for sensor mounting.
    """
    loc = transform_config.get("location", {})
    rot = transform_config.get("rotation", {})

    location = carla.Location(
        x=float(loc.get("x", 0.0)),
        y=float(loc.get("y", 0.0)),
        z=float(loc.get("z", 0.0)),
    )
    rotation = carla.Rotation(
        pitch=float(rot.get("pitch", 0.0)),
        yaw=float(rot.get("yaw", 0.0)),
        roll=float(rot.get("roll", 0.0)),
    )

    transform = carla.Transform(location, rotation)
    logger.debug(
        "Sensor transform: location=(%.1f, %.1f, %.1f) rotation=(%.1f, %.1f, %.1f)",
        location.x, location.y, location.z,
        rotation.pitch, rotation.yaw, rotation.roll,
    )
    return transform
