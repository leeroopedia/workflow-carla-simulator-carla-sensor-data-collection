"""CARLA server connection and world configuration."""

import logging
from typing import Tuple

import carla

logger = logging.getLogger(__name__)


def connect_to_carla(
    host: str = "localhost",
    port: int = 2000,
    timeout: float = 10.0,
) -> Tuple[carla.Client, carla.World]:
    """Connect to a running CARLA server.

    Args:
        host: Server hostname or IP address.
        port: Server TCP port.
        timeout: Connection timeout in seconds.

    Returns:
        Tuple of (client, world).

    Raises:
        RuntimeError: If connection fails.
    """
    logger.info("Connecting to CARLA server at %s:%d ...", host, port)
    client = carla.Client(host, port)
    client.set_timeout(timeout)

    world = client.get_world()
    map_name = world.get_map().name
    logger.info("Connected. Map: %s", map_name)

    return client, world


def setup_synchronous_mode(
    world: carla.World,
    client: carla.Client,
    fixed_delta_seconds: float = 0.05,
    no_rendering_mode: bool = False,
) -> carla.WorldSettings:
    """Enable synchronous mode on the world and traffic manager.

    Synchronous mode ensures all sensors produce data at the same
    simulation timestamp, which is essential for multi-sensor data
    collection.

    Args:
        world: CARLA world instance.
        client: CARLA client instance.
        fixed_delta_seconds: Simulation timestep in seconds.
        no_rendering_mode: Disable rendering for faster collection.

    Returns:
        The original WorldSettings (for restoring on cleanup).
    """
    original_settings = world.get_settings()

    settings = world.get_settings()
    settings.synchronous_mode = True
    settings.fixed_delta_seconds = fixed_delta_seconds
    settings.no_rendering_mode = no_rendering_mode
    world.apply_settings(settings)

    # Traffic manager must also be in sync mode
    traffic_manager = client.get_trafficmanager()
    traffic_manager.set_synchronous_mode(True)

    logger.info(
        "Synchronous mode enabled: dt=%.3fs, no_rendering=%s",
        fixed_delta_seconds,
        no_rendering_mode,
    )
    return original_settings
