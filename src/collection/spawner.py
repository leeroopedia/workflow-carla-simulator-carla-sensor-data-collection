"""Sensor spawning and callback registration.

Spawns sensor actors attached to a vehicle and registers
queue-based callbacks for synchronized data collection.
"""

import logging
from queue import Queue
from typing import Dict, List, Tuple

import carla

from src.sensors.blueprint import configure_sensor_blueprint
from src.sensors.mounting import create_sensor_transform

logger = logging.getLogger(__name__)


class SensorSpawner:
    """Manages spawning sensors and registering their data callbacks.

    Each sensor gets a callback that places received data into a shared
    thread-safe queue, tagged with the sensor name for identification.
    """

    def __init__(self, world: carla.World, vehicle: carla.Actor):
        """Initialize the sensor spawner.

        Args:
            world: CARLA world instance.
            vehicle: Vehicle actor to attach sensors to.
        """
        self.world = world
        self.vehicle = vehicle
        self.sensors: List[Tuple[str, carla.Sensor]] = []
        self.data_queue: Queue = Queue()

    def spawn_sensor(self, name: str, sensor_config: Dict) -> carla.Sensor:
        """Spawn a single sensor and register its callback.

        Args:
            name: Human-readable sensor name (e.g., 'front_rgb').
            sensor_config: Dictionary with 'type', 'attributes', and 'transform'.

        Returns:
            The spawned sensor actor.
        """
        bp = configure_sensor_blueprint(
            self.world,
            sensor_config["type"],
            sensor_config.get("attributes", {}),
        )
        transform = create_sensor_transform(sensor_config["transform"])

        sensor = self.world.spawn_actor(bp, transform, attach_to=self.vehicle)

        # Register queue-based callback for synchronized collection
        queue = self.data_queue
        sensor.listen(lambda data, q=queue, n=name: q.put((data.frame, n, data)))

        self.sensors.append((name, sensor))
        logger.info("Spawned sensor '%s' (%s)", name, sensor_config["type"])
        return sensor

    def spawn_all(self, sensors_config: Dict[str, Dict]) -> int:
        """Spawn all sensors defined in the configuration.

        Args:
            sensors_config: Mapping of sensor names to their configurations.

        Returns:
            Number of sensors spawned.
        """
        for name, config in sensors_config.items():
            self.spawn_sensor(name, config)

        logger.info("Spawned %d sensors total", len(self.sensors))
        return len(self.sensors)

    def get_sensor_names(self) -> List[str]:
        """Return list of spawned sensor names."""
        return [name for name, _ in self.sensors]

    def cleanup(self) -> None:
        """Stop and destroy all spawned sensors."""
        for name, sensor in self.sensors:
            try:
                sensor.stop()
            except RuntimeError:
                pass  # Sensor may already be stopped
            try:
                sensor.destroy()
                logger.debug("Destroyed sensor '%s'", name)
            except RuntimeError as e:
                logger.warning("Failed to destroy sensor '%s': %s", name, e)

        self.sensors.clear()
        logger.info("All sensors cleaned up")
