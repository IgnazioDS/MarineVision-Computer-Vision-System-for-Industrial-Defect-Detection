#!/usr/bin/env python3
"""Demo data seeding script for MarineVision.

Populates a realistic demo dataset with synthetic defect images and inspections.
"""

import argparse
import logging
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

# Add backend directory to Python path
backend_dir = Path(__file__).parent.parent / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

import numpy as np

# Configure logging before any other imports
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def set_environment(database_url: str, data_dir: str) -> None:
    """Set environment variables for application config.

    Args:
        database_url: SQLAlchemy database URL.
        data_dir: Data directory path.
    """
    os.environ["MARINEVISION_DATABASE_URL"] = database_url
    os.environ["MARINEVISION_DATA_DIR"] = data_dir
    os.environ["MARINEVISION_AUTO_CREATE_TABLES"] = "true"
    os.environ["MARINEVISION_DETECTOR_BACKEND"] = "classical"
    logger.info(f"Environment set: db={database_url}, data_dir={data_dir}")


def initialize_database(reset: bool) -> None:
    """Initialize database tables.

    Args:
        reset: If True, drop and recreate all tables.
    """
    from app.core.config import get_settings
    from app.db.base import Base
    from app.db.session import get_engine

    # Clear cache to pick up new env vars
    get_settings.cache_clear()

    settings = get_settings()
    engine = get_engine()

    if reset:
        logger.info("Dropping all tables...")
        Base.metadata.drop_all(engine)

    logger.info("Creating all tables...")
    # Import models to register them
    import app.models  # noqa: F401
    Base.metadata.create_all(engine)
    logger.info("Database tables ready")


def seed_canonical_assets() -> int:
    """Seed canonical asset fleet.

    Returns:
        Count of assets created (0 if all already exist).
    """
    from app.db.session import SessionLocal
    from app.seed import seed_assets

    db = SessionLocal()
    try:
        count = seed_assets(db)
        logger.info(f"Seeded {count} canonical assets")
        return count
    finally:
        db.close()


def create_synthetic_images() -> dict:
    """Create synthetic defect images for testing.

    Returns:
        Dict mapping image name -> numpy BGR array.
    """
    try:
        from tests.helpers.images import (
            clean_plate_image,
            cracked_plate_image,
            rust_patch_image,
        )
    except ImportError:
        logger.error(
            "Could not import test image builders. "
            "Ensure backend is in PYTHONPATH."
        )
        raise

    images: dict[str, np.ndarray] = {}

    # Single defect images
    images["clean_plate_1"] = clean_plate_image()
    images["rust_patch_1"] = rust_patch_image()
    images["cracked_plate_1"] = cracked_plate_image()

    # Clean plate (no defects)
    images["clean_plate_2"] = clean_plate_image()

    # Rust with variations in location
    rust_img = rust_patch_image()
    images["rust_patch_2"] = rust_img

    # Cracked plate (second variant)
    images["cracked_plate_2"] = cracked_plate_image()

    # Composite images with multiple defects
    import cv2

    # Image with rust + crack
    composite1 = np.ones((480, 640, 3), dtype=np.uint8) * 180
    # Add rust blob
    cv2.circle(composite1, (200, 150), 40, (50, 100, 150), -1)
    # Add crack line
    crack_points = np.array(
        [[300, 100], [320, 150], [310, 200], [330, 250]],
        dtype=np.int32,
    )
    cv2.polylines(composite1, [crack_points], False, (30, 30, 30), 2)
    images["rust_and_crack"] = composite1

    # Image with rust + leak-like dark spot
    composite2 = np.ones((480, 640, 3), dtype=np.uint8) * 160
    # Add rust patch
    cv2.circle(composite2, (150, 100), 35, (50, 100, 150), -1)
    # Add dark blob (leak-like) in bottom area
    cv2.circle(composite2, (500, 350), 50, (20, 30, 40), -1)
    images["rust_and_leak"] = composite2

    # Light crack
    light_crack = np.ones((480, 640, 3), dtype=np.uint8) * 210
    crack_points2 = np.array(
        [[100, 150], [150, 200], [200, 180], [250, 220]],
        dtype=np.int32,
    )
    cv2.polylines(light_crack, [crack_points2], False, (50, 50, 50), 1)
    images["light_crack"] = light_crack

    logger.info(f"Generated {len(images)} synthetic images")
    return images


def create_inspections_and_process(
    num_inspections: int,
) -> dict:
    """Create and process demo inspections.

    Args:
        num_inspections: Number of inspections to create.

    Returns:
        Dict with summary statistics.
    """
    from app.core.config import get_settings
    from app.db.session import SessionLocal
    from app.repositories import AssetRepository, InspectionRepository
    from app.services.inspection_service import InspectionService
    from tests.helpers.images import encode_jpg

    synthetic_images = create_synthetic_images()
    settings = get_settings()

    db = SessionLocal()
    try:
        asset_repo = AssetRepository(db)
        inspection_repo = InspectionRepository(db)

        # Get all seeded assets
        assets, total = asset_repo.list(page=1, page_size=100)
        if not assets:
            logger.error("No assets found. Seed assets first.")
            return {
                "assets_seeded": 0,
                "inspections_created": 0,
                "detections_by_severity": {},
                "error": "No assets found",
            }

        logger.info(f"Found {len(assets)} seeded assets")

        # Image -> asset mapping for demo variety
        image_names = list(synthetic_images.keys())
        inspections_created = 0
        processing_errors = []

        # Create ~8-12 inspections spread across assets
        num_to_create = min(num_inspections, len(image_names))
        for i in range(num_to_create):
            asset = assets[i % len(assets)]
            image_name = image_names[i % len(image_names)]
            image_bgr = synthetic_images[image_name]

            try:
                # Encode image to JPEG
                from tests.helpers.images import encode_jpg
                image_bytes = encode_jpg(image_bgr)

                # Create inspection
                filename = f"{image_name}.jpg"
                inspection = InspectionService.create_inspection(
                    db=db,
                    asset_id=asset.id,
                    filename=filename,
                    file_bytes=image_bytes,
                    title=f"Demo Inspection {i+1}: {image_name}",
                    notes=f"Synthetic defect image for testing. Asset: {asset.name}",
                )
                db.commit()

                logger.info(
                    f"Created inspection {i+1}/{num_to_create}: "
                    f"ID={inspection.id}, asset={asset.name}, image={image_name}"
                )
                inspections_created += 1

                # Process inspection synchronously
                try:
                    InspectionService.process_inspection(inspection.id)
                    logger.info(
                        f"Processed inspection {i+1}/{num_to_create}: "
                        f"ID={inspection.id}"
                    )
                except Exception as e:
                    logger.error(
                        f"Failed to process inspection {inspection.id}: {e}"
                    )
                    processing_errors.append((inspection.id, str(e)))

            except Exception as e:
                logger.error(
                    f"Failed to create inspection {i+1} for asset {asset.name}: {e}"
                )

        # Collect statistics
        all_inspections, _ = inspection_repo.list(page=1, page_size=1000)

        return {
            "assets_seeded": len(assets),
            "inspections_created": inspections_created,
            "total_inspections": len(all_inspections),
            "processing_errors": processing_errors,
        }

    finally:
        db.close()


def get_summary_statistics() -> dict:
    """Fetch summary statistics from the database.

    Returns:
        Dict with statistics.
    """
    from app.db.session import SessionLocal
    from app.repositories import (
        AssetRepository,
        DetectionRepository,
        InspectionRepository,
    )

    db = SessionLocal()
    try:
        asset_repo = AssetRepository(db)
        inspection_repo = InspectionRepository(db)
        detection_repo = DetectionRepository(db)

        # Asset counts
        assets, assets_total = asset_repo.list(page=1, page_size=1000)

        # Inspection counts by status
        inspections, inspections_total = inspection_repo.list(
            page=1, page_size=1000
        )
        pending = sum(
            1 for i in inspections if i.status == "pending"
        )
        processing = sum(
            1 for i in inspections if i.status == "processing"
        )
        completed = sum(
            1 for i in inspections if i.status == "completed"
        )
        failed = sum(
            1 for i in inspections if i.status == "failed"
        )

        # Detection counts by severity (from completed inspections)
        detections_by_severity = {
            "critical": 0,
            "high": 0,
            "medium": 0,
            "low": 0,
        }
        defects_found = []

        for inspection in inspections:
            if inspection.status == "completed":
                detections = detection_repo.list_for_inspection(inspection.id)
                for det in detections:
                    detections_by_severity[det.severity] += 1
                    if det.severity not in ["low"]:
                        defects_found.append(
                            f"  - {det.defect_class} ({det.severity}): "
                            f"conf={det.confidence:.2f}"
                        )

        return {
            "assets_total": assets_total,
            "inspections_total": inspections_total,
            "inspections_by_status": {
                "pending": pending,
                "processing": processing,
                "completed": completed,
                "failed": failed,
            },
            "detections_by_severity": detections_by_severity,
            "defects_found": defects_found,
        }

    finally:
        db.close()


def print_summary(stats: dict) -> None:
    """Print human-readable summary.

    Args:
        stats: Statistics dictionary.
    """
    print("\n" + "=" * 70)
    print("MARINEVISION DEMO DATA SEEDING SUMMARY")
    print("=" * 70)

    if "error" in stats:
        print(f"ERROR: {stats['error']}")
        return

    print(
        f"\nAssets seeded:       {stats['assets_total']}"
    )
    print(
        f"Inspections created: {stats['inspections_total']}"
    )

    status = stats.get("inspections_by_status", {})
    print(f"\nInspections by status:")
    print(f"  - Pending:    {status.get('pending', 0)}")
    print(f"  - Processing: {status.get('processing', 0)}")
    print(f"  - Completed:  {status.get('completed', 0)}")
    print(f"  - Failed:     {status.get('failed', 0)}")

    sev = stats.get("detections_by_severity", {})
    total_detections = sum(sev.values())
    print(f"\nTotal detections:    {total_detections}")
    print(f"Detections by severity:")
    print(f"  - Critical:  {sev.get('critical', 0)}")
    print(f"  - High:      {sev.get('high', 0)}")
    print(f"  - Medium:    {sev.get('medium', 0)}")
    print(f"  - Low:       {sev.get('low', 0)}")

    defects = stats.get("defects_found", [])
    if defects:
        print(f"\nTop defects detected:")
        for defect in defects[:10]:
            print(defect)
        if len(defects) > 10:
            print(f"  ... and {len(defects) - 10} more")

    print("\n" + "=" * 70)
    print("Next steps:")
    print("  1. Start the FastAPI server:")
    print("     cd backend && python -m uvicorn app.main:app --host 0.0.0.0 --port 8001")
    print("  2. Open http://localhost:5173 (frontend) to view the demo data")
    print("  3. Or visit http://localhost:8001/docs for API documentation")
    print("=" * 70 + "\n")


def main() -> int:
    """Main entry point.

    Returns:
        Exit code (0 for success, 1 for failure).
    """
    parser = argparse.ArgumentParser(
        description="Populate MarineVision with demo inspection data."
    )
    parser.add_argument(
        "--database-url",
        default="sqlite:///./data/marinevision.db",
        help="SQLAlchemy database URL (default: sqlite:///./data/marinevision.db)",
    )
    parser.add_argument(
        "--data-dir",
        default="./data",
        help="Data directory path (default: ./data)",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Drop and recreate all tables before seeding",
    )
    parser.add_argument(
        "--num-inspections",
        type=int,
        default=10,
        help="Number of inspections to create (default: 10)",
    )

    args = parser.parse_args()

    try:
        # Set environment
        set_environment(args.database_url, args.data_dir)

        # Initialize database
        initialize_database(reset=args.reset)

        # Seed canonical assets
        seed_canonical_assets()

        # Create and process inspections
        logger.info(f"Creating {args.num_inspections} inspections...")
        creation_stats = create_inspections_and_process(
            num_inspections=args.num_inspections
        )

        # Fetch and print summary
        logger.info("Fetching summary statistics...")
        summary = get_summary_statistics()

        print_summary(summary)

        # Verify at least one corrosion detection
        corrosion_count = 0
        for defect in summary.get("defects_found", []):
            if "corrosion" in defect.lower():
                corrosion_count += 1

        if corrosion_count > 0:
            logger.info(f"SUCCESS: Found {corrosion_count} corrosion detections")
            return 0
        else:
            logger.warning(
                "WARNING: No corrosion detections found. "
                "Classical detector may have low sensitivity."
            )
            if summary.get("detections_by_severity", {}).get("critical", 0) > 0:
                logger.info("But critical defects were found!")
                return 0
            return 1

    except Exception as e:
        logger.exception(f"Fatal error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
