from datetime import datetime
from app.db.redis_client import get_data, set_data, save_scan_log
from app.utils.logging import get_logger

logger = get_logger(__name__)


def process_vehicle(plate: str, confidence: float, image_filename: str = None) -> dict:
    """
    Process a detected vehicle plate:
    - Toggle IN/OUT parking status
    - Save to scan log

    Args:
        plate: cleaned plate number
        confidence: detection confidence
        image_filename: optional filename of the uploaded image

    Returns:
        dict with plate, status, timestamps, and confidence
    """
    key = f"vehicle:{plate}"
    vehicle = get_data(key)

    now = datetime.utcnow().isoformat()

    if not vehicle:
        logger.info("New vehicle registered: plate=%s, status=IN", plate)
        vehicle = {
            "plate": plate,
            "status": "IN",
            "time_in": now,
            "time_out": None,
            "last_seen": now,
            "scan_count": 1,
        }
    else:
        old_status = vehicle.get("status", "unknown")
        if old_status == "IN":
            vehicle["status"] = "OUT"
            vehicle["time_out"] = now
        else:
            vehicle["status"] = "IN"
            vehicle["time_in"] = now
            vehicle["time_out"] = None

        vehicle["last_seen"] = now
        vehicle["scan_count"] = vehicle.get("scan_count", 0) + 1
        logger.info(
            "Vehicle updated: plate=%s, status=%s->%s, scan_count=%d",
            plate, old_status, vehicle["status"], vehicle["scan_count"],
        )

    set_data(key, vehicle)

    # Also save to scan log
    save_scan_log(plate, confidence, image_filename)
    logger.debug("Scan log saved: plate=%s, confidence=%.3f", plate, confidence)

    return vehicle
