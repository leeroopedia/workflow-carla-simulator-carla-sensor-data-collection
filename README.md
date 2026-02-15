# CARLA Sensor Data Collection

> Collect synchronized multi-sensor data from a CARLA simulation for perception algorithm development.

## Overview

### What is this?

A ready-to-use pipeline for capturing temporally aligned data from multiple simulated sensors (cameras, LiDAR, radar, GNSS, IMU) in the CARLA autonomous driving simulator. It automates the entire process from connecting to a running CARLA server, spawning a vehicle with sensors, collecting frame-synchronized data, and saving it to disk in organized formats.

### Why use this?

Building perception systems for autonomous driving requires large, labeled datasets with multiple sensor modalities captured at the exact same instant. Manually orchestrating CARLA's synchronous mode, sensor spawning, callback registration, and frame-aligned data collection involves significant boilerplate. This pipeline handles all of that so you can focus on your perception algorithms.

### When to use this?

Use this workflow when you need to:
- Generate training data for object detection, segmentation, or depth estimation models
- Collect multi-modal sensor datasets with guaranteed temporal alignment
- Test sensor fusion algorithms with synchronized camera + LiDAR + radar data
- Create ground-truth labeled data using CARLA's semantic sensors

**Example use cases:**
- Generating a labeled driving dataset with RGB, depth, and semantic segmentation images
- Collecting LiDAR point clouds with matched camera frames for 3D object detection training
- Recording GPS/IMU trajectories alongside visual data for localization research
- Building evaluation datasets for sensor fusion pipelines

---

## Quick Start

### Prerequisites

- **CARLA Simulator** 0.9.15+ running and accessible (see [CARLA quickstart](https://carla.readthedocs.io/en/latest/start_quickstart/))
- **Python** 3.10+
- **CARLA Python API** installed (`pip install carla` or from your CARLA distribution)

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-carla-simulator-carla-sensor-data-collection.git
cd workflow-carla-simulator-carla-sensor-data-collection
pip install -r requirements.txt
```

### Basic Usage

```bash
# Start CARLA server first (in another terminal):
# ./CarlaUE4.sh  (Linux) or CarlaUE4.exe (Windows)

# Collect 200 frames with the default sensor suite (RGB + Depth + SegCam + LiDAR + GNSS + IMU):
python scripts/collect_data.py --config config/default.yaml

# Quick test with a single camera:
python scripts/collect_data.py --config config/minimal.yaml

# Custom frame count and output directory:
python scripts/collect_data.py --config config/default.yaml --num-frames 500 --output-dir my_dataset
```

---

## Project Structure

```
workflow-carla-simulator-carla-sensor-data-collection/
├── README.md
├── requirements.txt
├── .gitignore
├── config/
│   ├── default.yaml              # Full sensor suite (6 sensors)
│   └── minimal.yaml              # Single RGB camera for testing
├── src/
│   ├── __init__.py
│   ├── sensors/                  # Sensor configuration
│   │   ├── __init__.py
│   │   ├── blueprint.py          # Blueprint lookup and attribute setting
│   │   └── mounting.py           # Sensor mounting transforms
│   ├── collection/               # Data capture pipeline
│   │   ├── __init__.py
│   │   ├── spawner.py            # Sensor spawning and callback registration
│   │   └── synchronizer.py       # Frame-aligned multi-sensor collection
│   ├── processing/               # Data output
│   │   ├── __init__.py
│   │   └── saver.py              # Per-type data processing and disk I/O
│   └── utils/                    # Shared utilities
│       ├── __init__.py
│       ├── config.py             # YAML configuration loading
│       └── connection.py         # CARLA server connection and sync mode
├── scripts/
│   ├── collect_data.py           # Main entry point
│   └── inspect_data.py           # Inspect collected datasets
└── tests/
    ├── __init__.py
    └── test_config.py            # Configuration validation tests
```

**Why this structure?** The pipeline follows a data collection pattern with clear separation of concerns: `sensors/` handles what to capture, `collection/` handles how to capture it in sync, and `processing/` handles what to do with the data. This makes it straightforward to add new sensor types or output formats without modifying the collection loop.

---

## Configuration

All sensor and simulation settings are defined in YAML config files under `config/`.

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `simulation.fixed_delta_seconds` | Simulation timestep / capture interval | `0.05` (20 Hz) |
| `simulation.no_rendering_mode` | Disable rendering for faster collection | `false` |
| `vehicle.blueprint_filter` | Vehicle blueprint pattern | `vehicle.tesla.model3` |
| `num_frames` | Frames to collect (0 = unlimited) | `200` |
| `output_dir` | Where to save data | `output` |

### Sensor Configuration

Each sensor entry in the config specifies its type, attributes, and mounting position:

```yaml
sensors:
  front_rgb:
    type: "sensor.camera.rgb"
    attributes:
      image_size_x: "1280"
      image_size_y: "720"
      fov: "90"
    transform:
      location: { x: 1.5, y: 0.0, z: 2.4 }
      rotation: { pitch: 0.0, yaw: 0.0, roll: 0.0 }
```

### Supported Sensor Types

| Type | Blueprint ID | Output Format |
|------|-------------|---------------|
| RGB Camera | `sensor.camera.rgb` | PNG images |
| Depth Camera | `sensor.camera.depth` | PNG images (depth-encoded) |
| Semantic Segmentation | `sensor.camera.semantic_segmentation` | PNG images (CityScapes palette) |
| Instance Segmentation | `sensor.camera.instance_segmentation` | PNG images |
| LiDAR | `sensor.lidar.ray_cast` | NumPy arrays (N, 4): x, y, z, intensity |
| Semantic LiDAR | `sensor.lidar.ray_cast_semantic` | NumPy arrays (N, 6): x, y, z, cos_angle, obj_idx, obj_tag |
| Radar | `sensor.other.radar` | NumPy arrays (N, 4): velocity, azimuth, altitude, depth |
| GNSS | `sensor.other.gnss` | CSV: frame, latitude, longitude, altitude |
| IMU | `sensor.other.imu` | CSV: frame, accel_xyz, gyro_xyz, compass |

---

## Detailed Usage

### Step-by-Step Guide

The pipeline follows these steps (matching the [CARLA sensor workflow](https://carla.readthedocs.io/en/latest/core_sensors/)):

1. **Connect** to a running CARLA server
2. **Enable synchronous mode** with a fixed timestep to guarantee frame alignment
3. **Spawn an ego vehicle** with autopilot at a random map location
4. **Spawn sensors** attached to the vehicle at configured mounting positions
5. **Register callbacks** that place sensor data into a thread-safe queue
6. **Tick the simulation** and collect frame-aligned data from all sensors
7. **Process and save** each sensor's data in the appropriate format
8. **Clean up** sensors and restore original world settings

### Advanced Options

```bash
# Connect to a remote CARLA server
python scripts/collect_data.py --config config/default.yaml --host 192.168.1.100 --port 2000

# Inspect collected data
python scripts/inspect_data.py output/
python scripts/inspect_data.py output/ --sensor lidar
```

### Adding Custom Sensors

To add a new sensor, add an entry to your config file:

```yaml
sensors:
  rear_camera:
    type: "sensor.camera.rgb"
    attributes:
      image_size_x: "640"
      image_size_y: "480"
      fov: "110"
    transform:
      location: { x: -2.0, y: 0.0, z: 2.0 }
      rotation: { pitch: 0.0, yaw: 180.0, roll: 0.0 }
```

No code changes are needed. The pipeline automatically handles any supported sensor type.

---

## Development

### Running Tests

```bash
pip install pytest
pytest tests/ -v
```

### Code Style

The project uses type hints throughout. Format with:

```bash
pip install black
black src/ scripts/ tests/
```

---

## References

- [CARLA Simulator](https://github.com/carla-simulator/carla) - Source repository
- [CARLA Documentation - Sensors](https://carla.readthedocs.io/en/latest/core_sensors/) - Sensor concepts and lifecycle
- [CARLA Sensor Reference](https://carla.readthedocs.io/en/latest/ref_sensors/) - Complete sensor attribute reference
- [CARLA Synchronous Mode](https://carla.readthedocs.io/en/latest/adv_synchrony_timestep/) - Synchronization details

---

## License

MIT License. See the [CARLA project](https://github.com/carla-simulator/carla) for the simulator's license terms.
