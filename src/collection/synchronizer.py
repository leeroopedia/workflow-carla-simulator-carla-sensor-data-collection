"""Multi-sensor data synchronization.

Ensures all sensors report data for the same simulation frame
before proceeding. Uses a blocking queue pattern with timeout
to collect frame-aligned data from every sensor.
"""

import logging
from queue import Empty, Queue
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class SensorSynchronizer:
    """Collects and synchronizes data from multiple sensors per frame.

    After each world.tick(), waits for every sensor to report data
    for the current frame, verifying temporal alignment.
    """

    def __init__(self, data_queue: Queue, num_sensors: int, timeout: float = 2.0):
        """Initialize the synchronizer.

        Args:
            data_queue: Shared queue receiving (frame, name, data) tuples.
            num_sensors: Number of sensors to wait for per frame.
            timeout: Seconds to wait for each sensor's data before giving up.
        """
        self.data_queue = data_queue
        self.num_sensors = num_sensors
        self.timeout = timeout

    def collect_frame(self, expected_frame: int) -> Optional[Dict[str, Any]]:
        """Collect one frame of data from all sensors.

        Args:
            expected_frame: The simulation frame number to collect.

        Returns:
            Dictionary mapping sensor names to their data objects,
            or None if collection timed out.
        """
        frame_data: Dict[str, Any] = {}
        missing = self.num_sensors

        try:
            for _ in range(self.num_sensors):
                frame_id, sensor_name, data = self.data_queue.get(
                    block=True, timeout=self.timeout
                )
                frame_data[sensor_name] = data
                missing -= 1

                if frame_id != expected_frame:
                    logger.warning(
                        "Frame mismatch for '%s': expected %d, got %d",
                        sensor_name,
                        expected_frame,
                        frame_id,
                    )

        except Empty:
            logger.warning(
                "Timeout collecting sensor data for frame %d "
                "(%d of %d sensors responded)",
                expected_frame,
                self.num_sensors - missing,
                self.num_sensors,
            )
            return None

        logger.debug(
            "Frame %d: collected data from %d sensors",
            expected_frame,
            len(frame_data),
        )
        return frame_data
