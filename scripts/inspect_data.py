#!/usr/bin/env python3
"""
Inspect collected sensor data.

Prints summary statistics for data collected by collect_data.py,
including frame counts, file sizes, and data dimensions.

Usage:
    python scripts/inspect_data.py output/
    python scripts/inspect_data.py output/ --sensor front_rgb
"""

import argparse
import logging
import sys
from pathlib import Path

import numpy as np

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


def inspect_sensor_dir(sensor_dir: Path) -> dict:
    """Inspect a single sensor's output directory.

    Args:
        sensor_dir: Path to sensor output directory.

    Returns:
        Summary dictionary with file counts and data info.
    """
    summary = {
        "name": sensor_dir.name,
        "files": {},
    }

    # Check for image files (PNG)
    png_files = sorted(sensor_dir.glob("*.png"))
    if png_files:
        total_size = sum(f.stat().st_size for f in png_files)
        summary["files"]["images"] = {
            "count": len(png_files),
            "format": "PNG",
            "total_size_mb": total_size / (1024 * 1024),
            "first_frame": png_files[0].stem,
            "last_frame": png_files[-1].stem,
        }

    # Check for NumPy files (LiDAR, Radar)
    npy_files = sorted(sensor_dir.glob("*.npy"))
    if npy_files:
        total_size = sum(f.stat().st_size for f in npy_files)
        # Load first file to get shape info
        sample = np.load(str(npy_files[0]))
        summary["files"]["arrays"] = {
            "count": len(npy_files),
            "format": "NumPy",
            "total_size_mb": total_size / (1024 * 1024),
            "sample_shape": list(sample.shape),
            "dtype": str(sample.dtype),
            "first_frame": npy_files[0].stem,
            "last_frame": npy_files[-1].stem,
        }

    # Check for CSV files (GNSS, IMU)
    csv_files = list(sensor_dir.glob("*.csv"))
    if csv_files:
        for csv_file in csv_files:
            line_count = sum(1 for _ in open(csv_file)) - 1  # Subtract header
            summary["files"][csv_file.stem] = {
                "count": line_count,
                "format": "CSV",
                "size_kb": csv_file.stat().st_size / 1024,
            }

    return summary


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "output_dir",
        type=str,
        help="Path to output directory from collect_data.py",
    )
    parser.add_argument(
        "--sensor",
        type=str,
        default=None,
        help="Inspect only a specific sensor by name",
    )
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    if not output_dir.exists():
        logger.error("Output directory not found: %s", output_dir)
        sys.exit(1)

    sensor_dirs = sorted(
        d for d in output_dir.iterdir() if d.is_dir()
    )
    if args.sensor:
        sensor_dirs = [d for d in sensor_dirs if d.name == args.sensor]

    if not sensor_dirs:
        logger.error("No sensor directories found in: %s", output_dir)
        sys.exit(1)

    print(f"\nSensor Data Summary: {output_dir}")
    print("=" * 60)

    for sensor_dir in sensor_dirs:
        summary = inspect_sensor_dir(sensor_dir)
        print(f"\n  Sensor: {summary['name']}")
        print(f"  {'─' * 50}")

        for data_type, info in summary["files"].items():
            if "count" in info:
                print(f"    {data_type}: {info['count']} entries ({info['format']})")
            if "total_size_mb" in info:
                print(f"    Size: {info['total_size_mb']:.1f} MB")
            if "sample_shape" in info:
                print(f"    Shape: {info['sample_shape']} ({info['dtype']})")
            if "first_frame" in info:
                print(f"    Frames: {info['first_frame']} → {info['last_frame']}")
            if "size_kb" in info:
                print(f"    Size: {info['size_kb']:.1f} KB")

    print()


if __name__ == "__main__":
    main()
