"""Sensor data processing and disk persistence.

Converts raw sensor data into usable formats and saves to disk:
- Camera images: PNG files with optional color conversion
- LiDAR point clouds: NumPy .npy files with (N, 4) shape (x, y, z, intensity)
- Radar detections: NumPy .npy files with (N, 4) shape (velocity, azimuth, altitude, depth)
- GNSS: CSV with latitude, longitude, altitude
- IMU: CSV with accelerometer and gyroscope readings
"""

import csv
import logging
import os
from pathlib import Path
from typing import Any, Dict

import numpy as np

logger = logging.getLogger(__name__)

# Sensor type prefixes used to determine processing method
_CAMERA_TYPES = {
    "sensor.camera.rgb",
    "sensor.camera.depth",
    "sensor.camera.semantic_segmentation",
    "sensor.camera.instance_segmentation",
    "sensor.camera.optical_flow",
    "sensor.camera.dvs",
}
_LIDAR_TYPES = {
    "sensor.lidar.ray_cast",
}
_SEMANTIC_LIDAR_TYPES = {
    "sensor.lidar.ray_cast_semantic",
}
_RADAR_TYPES = {
    "sensor.other.radar",
}
_GNSS_TYPES = {
    "sensor.other.gnss",
}
_IMU_TYPES = {
    "sensor.other.imu",
}

# Color converters for depth and semantic segmentation cameras
_COLOR_CONVERTERS = {
    "sensor.camera.depth": "Depth",
    "sensor.camera.semantic_segmentation": "CityScapesPalette",
}


class DataSaver:
    """Processes and saves sensor data to disk in organized directories.

    Creates per-sensor subdirectories under the output root and writes
    data files with frame-number naming for post-processing alignment.
    """

    def __init__(self, output_dir: str, sensor_configs: Dict[str, Dict]):
        """Initialize the data saver.

        Args:
            output_dir: Root directory for output data.
            sensor_configs: Sensor configuration dict to determine types.
        """
        self.output_dir = Path(output_dir)
        self.sensor_configs = sensor_configs
        self._sensor_type_map: Dict[str, str] = {}
        self._csv_writers: Dict[str, Any] = {}
        self._csv_files: Dict[str, Any] = {}

        self._setup_directories()

    def _setup_directories(self) -> None:
        """Create output directories for each sensor."""
        for name, config in self.sensor_configs.items():
            sensor_dir = self.output_dir / name
            sensor_dir.mkdir(parents=True, exist_ok=True)
            self._sensor_type_map[name] = config["type"]
            logger.debug("Created output directory: %s", sensor_dir)

        logger.info("Output directories created under: %s", self.output_dir)

    def save_frame(self, frame_id: int, frame_data: Dict[str, Any]) -> None:
        """Save all sensor data for a single frame.

        Args:
            frame_id: Simulation frame number.
            frame_data: Mapping of sensor names to their data objects.
        """
        for sensor_name, data in frame_data.items():
            sensor_type = self._sensor_type_map.get(sensor_name, "")
            sensor_dir = self.output_dir / sensor_name

            if sensor_type in _CAMERA_TYPES:
                self._save_camera(sensor_dir, frame_id, data, sensor_type)
            elif sensor_type in _LIDAR_TYPES:
                self._save_lidar(sensor_dir, frame_id, data)
            elif sensor_type in _SEMANTIC_LIDAR_TYPES:
                self._save_semantic_lidar(sensor_dir, frame_id, data)
            elif sensor_type in _RADAR_TYPES:
                self._save_radar(sensor_dir, frame_id, data)
            elif sensor_type in _GNSS_TYPES:
                self._save_gnss(sensor_dir, frame_id, data)
            elif sensor_type in _IMU_TYPES:
                self._save_imu(sensor_dir, frame_id, data)
            else:
                logger.warning(
                    "Unknown sensor type '%s' for '%s', skipping",
                    sensor_type,
                    sensor_name,
                )

    def _save_camera(
        self, sensor_dir: Path, frame_id: int, image: Any, sensor_type: str
    ) -> None:
        """Save camera image to disk as PNG.

        Applies appropriate color conversion for depth and semantic
        segmentation cameras.
        """
        import carla

        converter_name = _COLOR_CONVERTERS.get(sensor_type)
        if converter_name:
            converter = getattr(carla.ColorConverter, converter_name)
            image.convert(converter)

        filepath = sensor_dir / f"{frame_id:06d}.png"
        image.save_to_disk(str(filepath))
        logger.debug("Saved camera image: %s", filepath)

    def _save_lidar(self, sensor_dir: Path, frame_id: int, measurement: Any) -> None:
        """Save LiDAR point cloud as NumPy array.

        Output shape: (N, 4) with columns [x, y, z, intensity].
        """
        points = np.frombuffer(measurement.raw_data, dtype=np.float32)
        points = points.reshape(-1, 4)

        filepath = sensor_dir / f"{frame_id:06d}.npy"
        np.save(str(filepath), points)
        logger.debug("Saved LiDAR cloud: %s (%d points)", filepath, len(points))

    def _save_semantic_lidar(
        self, sensor_dir: Path, frame_id: int, measurement: Any
    ) -> None:
        """Save semantic LiDAR point cloud as NumPy array.

        Output shape: (N, 6) with columns [x, y, z, cos_angle, obj_idx, obj_tag].
        """
        points = np.frombuffer(measurement.raw_data, dtype=np.float32)
        points = points.reshape(-1, 6)

        filepath = sensor_dir / f"{frame_id:06d}.npy"
        np.save(str(filepath), points)
        logger.debug(
            "Saved semantic LiDAR cloud: %s (%d points)", filepath, len(points)
        )

    def _save_radar(self, sensor_dir: Path, frame_id: int, measurement: Any) -> None:
        """Save radar detections as NumPy array.

        Output shape: (N, 4) with columns [velocity, azimuth, altitude, depth].
        """
        points = np.frombuffer(measurement.raw_data, dtype=np.float32)
        points = points.reshape(-1, 4)

        filepath = sensor_dir / f"{frame_id:06d}.npy"
        np.save(str(filepath), points)
        logger.debug("Saved radar data: %s (%d detections)", filepath, len(points))

    def _save_gnss(self, sensor_dir: Path, frame_id: int, measurement: Any) -> None:
        """Append GNSS measurement to a CSV file."""
        csv_path = sensor_dir / "gnss.csv"
        write_header = not csv_path.exists()

        with open(csv_path, "a", newline="") as f:
            writer = csv.writer(f)
            if write_header:
                writer.writerow(["frame", "latitude", "longitude", "altitude"])
            writer.writerow([
                frame_id,
                measurement.latitude,
                measurement.longitude,
                measurement.altitude,
            ])
        logger.debug("Saved GNSS: frame %d", frame_id)

    def _save_imu(self, sensor_dir: Path, frame_id: int, measurement: Any) -> None:
        """Append IMU measurement to a CSV file."""
        csv_path = sensor_dir / "imu.csv"
        write_header = not csv_path.exists()

        accel = measurement.accelerometer
        gyro = measurement.gyroscope

        with open(csv_path, "a", newline="") as f:
            writer = csv.writer(f)
            if write_header:
                writer.writerow([
                    "frame",
                    "accel_x", "accel_y", "accel_z",
                    "gyro_x", "gyro_y", "gyro_z",
                    "compass",
                ])
            writer.writerow([
                frame_id,
                accel.x, accel.y, accel.z,
                gyro.x, gyro.y, gyro.z,
                measurement.compass,
            ])
        logger.debug("Saved IMU: frame %d", frame_id)

    def close(self) -> None:
        """Close any open file handles."""
        for f in self._csv_files.values():
            f.close()
        self._csv_files.clear()
        self._csv_writers.clear()
