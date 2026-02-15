"""Sensor blueprint selection and attribute configuration.

Handles finding sensor blueprints from the CARLA blueprint library
and setting their attributes (resolution, FOV, point density, etc.).
"""

import logging
from typing import Dict

import carla

logger = logging.getLogger(__name__)


def configure_sensor_blueprint(
    world: carla.World,
    sensor_type: str,
    attributes: Dict[str, str],
) -> carla.ActorBlueprint:
    """Find a sensor blueprint and configure its attributes.

    Args:
        world: CARLA world instance.
        sensor_type: Blueprint ID (e.g., 'sensor.camera.rgb', 'sensor.lidar.ray_cast').
        attributes: Dictionary of attribute key-value pairs to set.

    Returns:
        Configured ActorBlueprint ready for spawning.

    Raises:
        ValueError: If the sensor type is not found in the blueprint library.
    """
    blueprint_library = world.get_blueprint_library()

    bp = blueprint_library.find(sensor_type)
    if bp is None:
        raise ValueError(f"Sensor type '{sensor_type}' not found in blueprint library")

    for key, value in attributes.items():
        if bp.has_attribute(key):
            bp.set_attribute(key, str(value))
            logger.debug("Set %s.%s = %s", sensor_type, key, value)
        else:
            logger.warning("Attribute '%s' not available for %s, skipping", key, sensor_type)

    logger.info(
        "Configured blueprint: %s with %d attributes",
        sensor_type,
        len(attributes),
    )
    return bp
