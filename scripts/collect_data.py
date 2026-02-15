#!/usr/bin/env python3
"""
CARLA Sensor Data Collection

Collect synchronized multi-sensor data from a CARLA simulation.
Spawns an ego vehicle with configured sensors, captures frame-aligned
data, and saves to disk in organized directories.

Usage:
    python scripts/collect_data.py --config config/default.yaml
    python scripts/collect_data.py --config config/minimal.yaml --num-frames 100
    python scripts/collect_data.py --help
"""

import argparse
import logging
import random
import sys
import time
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import carla

from src.collection.spawner import SensorSpawner
from src.collection.synchronizer import SensorSynchronizer
from src.processing.saver import DataSaver
from src.utils.config import load_config
from src.utils.connection import connect_to_carla, setup_synchronous_mode

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def spawn_ego_vehicle(
    world: carla.World,
    blueprint_filter: str = "vehicle.tesla.model3",
    autopilot: bool = True,
) -> carla.Actor:
    """Spawn an ego vehicle at a random spawn point.

    Args:
        world: CARLA world instance.
        blueprint_filter: Vehicle blueprint filter string.
        autopilot: Enable Traffic Manager autopilot.

    Returns:
        Spawned vehicle actor.

    Raises:
        RuntimeError: If no vehicle could be spawned.
    """
    blueprint_library = world.get_blueprint_library()
    vehicle_bps = blueprint_library.filter(blueprint_filter)
    if not vehicle_bps:
        raise RuntimeError(f"No vehicle blueprints match filter: {blueprint_filter}")

    bp = random.choice(vehicle_bps)

    spawn_points = world.get_map().get_spawn_points()
    if not spawn_points:
        raise RuntimeError("No spawn points available on current map")

    random.shuffle(spawn_points)
    vehicle = None
    for sp in spawn_points:
        vehicle = world.try_spawn_actor(bp, sp)
        if vehicle is not None:
            break

    if vehicle is None:
        raise RuntimeError("Failed to spawn vehicle at any spawn point")

    if autopilot:
        vehicle.set_autopilot(True)

    logger.info("Spawned vehicle: %s (id=%d, autopilot=%s)", bp.id, vehicle.id, autopilot)
    return vehicle


def run_collection(config: dict) -> None:
    """Execute the sensor data collection pipeline.

    Steps:
        1. Connect to CARLA and enable synchronous mode
        2. Spawn ego vehicle
        3. Spawn and configure all sensors
        4. Collect synchronized data frame-by-frame
        5. Process and save each frame to disk
        6. Clean up sensors and restore settings

    Args:
        config: Parsed configuration dictionary.
    """
    server_cfg = config["server"]
    sim_cfg = config["simulation"]
    vehicle_cfg = config.get("vehicle", {})
    sensors_cfg = config["sensors"]
    num_frames = config.get("num_frames", 0)
    output_dir = config.get("output_dir", "output")

    # Step 1: Connect and configure synchronous mode
    client, world = connect_to_carla(
        host=server_cfg["host"],
        port=server_cfg["port"],
        timeout=server_cfg.get("timeout", 10.0),
    )

    original_settings = setup_synchronous_mode(
        world,
        client,
        fixed_delta_seconds=sim_cfg.get("fixed_delta_seconds", 0.05),
        no_rendering_mode=sim_cfg.get("no_rendering_mode", False),
    )

    vehicle = None
    spawner = None
    saver = None

    try:
        # Step 2: Spawn ego vehicle
        vehicle = spawn_ego_vehicle(
            world,
            blueprint_filter=vehicle_cfg.get("blueprint_filter", "vehicle.*"),
            autopilot=vehicle_cfg.get("autopilot", True),
        )

        # Step 3: Spawn sensors and register callbacks
        spawner = SensorSpawner(world, vehicle)
        num_sensors = spawner.spawn_all(sensors_cfg)
        logger.info("Sensors: %s", ", ".join(spawner.get_sensor_names()))

        # Step 4-5: Collect and save data
        synchronizer = SensorSynchronizer(
            data_queue=spawner.data_queue,
            num_sensors=num_sensors,
            timeout=2.0,
        )
        saver = DataSaver(output_dir, sensors_cfg)

        # Let simulation settle for a few ticks
        for _ in range(5):
            world.tick()

        logger.info(
            "Starting data collection: %s frames",
            num_frames if num_frames > 0 else "unlimited",
        )

        frame_count = 0
        start_time = time.time()

        while num_frames == 0 or frame_count < num_frames:
            # Tick the simulation
            world.tick()
            snapshot = world.get_snapshot()
            current_frame = snapshot.frame

            # Collect synchronized sensor data
            frame_data = synchronizer.collect_frame(current_frame)
            if frame_data is None:
                logger.warning("Skipping frame %d due to timeout", current_frame)
                continue

            # Save to disk
            saver.save_frame(current_frame, frame_data)
            frame_count += 1

            if frame_count % 50 == 0:
                elapsed = time.time() - start_time
                fps = frame_count / elapsed if elapsed > 0 else 0
                logger.info(
                    "Progress: %d/%s frames (%.1f fps)",
                    frame_count,
                    num_frames if num_frames > 0 else "inf",
                    fps,
                )

        elapsed = time.time() - start_time
        logger.info(
            "Collection complete: %d frames in %.1fs (%.1f fps)",
            frame_count,
            elapsed,
            frame_count / elapsed if elapsed > 0 else 0,
        )

    finally:
        # Step 7: Cleanup
        logger.info("Cleaning up...")
        if saver:
            saver.close()
        if spawner:
            spawner.cleanup()
        if vehicle:
            try:
                vehicle.destroy()
            except RuntimeError:
                pass
        world.apply_settings(original_settings)
        logger.info("Original world settings restored")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--config",
        type=str,
        default="config/default.yaml",
        help="Path to YAML configuration file (default: config/default.yaml)",
    )
    parser.add_argument(
        "--num-frames",
        type=int,
        default=None,
        help="Override number of frames to collect (0=unlimited)",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=None,
        help="Override output directory",
    )
    parser.add_argument(
        "--host",
        type=str,
        default=None,
        help="Override CARLA server host",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help="Override CARLA server port",
    )
    args = parser.parse_args()

    config = load_config(args.config)

    # Apply CLI overrides
    if args.num_frames is not None:
        config["num_frames"] = args.num_frames
    if args.output_dir is not None:
        config["output_dir"] = args.output_dir
    if args.host is not None:
        config["server"]["host"] = args.host
    if args.port is not None:
        config["server"]["port"] = args.port

    try:
        run_collection(config)
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
    except Exception as e:
        logger.error("Collection failed: %s", e, exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
