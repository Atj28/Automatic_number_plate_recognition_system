import cv2
import numpy as np
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse

from app.services.detection import detect_plate
from app.services.ocr import extract_text
from app.services.parking_service import process_vehicle
from app.db.redis_client import get_scan_logs, get_plate_history, get_data, ping
from app.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api")


@router.get("/health")
def health():
    """Health check with Redis status."""
    redis_ok = ping()
    logger.info("Health check called -- redis=%s", "connected" if redis_ok else "disconnected")
    return {
        "status": "ok",
        "redis": "connected" if redis_ok else "disconnected",
    }


@router.post("/detect")
async def detect(file: UploadFile = File(...)):
    """
    Main ANPR endpoint.

    Upload an image -> detect plate -> OCR -> return plate number.
    """
    logger.info("Received file: name=%s, type=%s", file.filename, file.content_type)

    # Validate file type
    if not file.content_type or not file.content_type.startswith("image/"):
        logger.warning("Rejected non-image file: type=%s", file.content_type)
        raise HTTPException(status_code=400, detail="File must be an image")

    # Read image bytes
    contents = await file.read()
    if len(contents) == 0:
        logger.warning("Rejected empty file: name=%s", file.filename)
        raise HTTPException(status_code=400, detail="Empty file")

    logger.info("Image read: %d bytes", len(contents))

    # Convert to OpenCV format
    nparr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if image is None:
        logger.error("Failed to decode image: name=%s", file.filename)
        raise HTTPException(status_code=400, detail="Could not decode image")

    logger.info("Image decoded: shape=%s", image.shape)

    # Step 1: Detect license plate(s)
    detections = detect_plate(image)

    if not detections:
        logger.info("No plates detected in image: name=%s", file.filename)
        return JSONResponse(
            status_code=200,
            content={
                "success": False,
                "message": "No license plate detected in the image",
                "plates": [],
            },
        )

    logger.info("Detected %d plate region(s)", len(detections))

    # Step 2: Process each detected plate
    plates = []
    for i, det in enumerate(detections):
        cropped = det["cropped"]
        logger.info(
            "Processing plate %d/%d: bbox=%s, confidence=%.3f",
            i + 1, len(detections), det["bbox"], det["confidence"],
        )

        # Step 3: Run OCR on cropped plate
        ocr_result = extract_text(cropped)

        plate_text = ocr_result["clean_text"]

        if not plate_text:
            logger.warning("OCR returned empty text for plate %d/%d", i + 1, len(detections))
            continue

        logger.info(
            "OCR result: raw='%s', clean='%s', ocr_confidence=%.3f",
            ocr_result["raw_text"], plate_text, ocr_result["ocr_confidence"],
        )

        # Step 4: Update parking log
        vehicle_info = process_vehicle(
            plate=plate_text,
            confidence=det["confidence"],
            image_filename=file.filename,
        )

        plates.append({
            "plate": plate_text,
            "raw_text": ocr_result["raw_text"],
            "detection_confidence": round(det["confidence"], 3),
            "ocr_confidence": ocr_result["ocr_confidence"],
            "bbox": det["bbox"],
            "vehicle": vehicle_info,
        })

    if not plates:
        logger.warning("All detected plates failed OCR extraction")
        return JSONResponse(
            status_code=200,
            content={
                "success": False,
                "message": "Plate detected but OCR could not extract text",
                "plates": [],
            },
        )

    logger.info("Returning %d plate(s) for file=%s", len(plates), file.filename)
    return {
        "success": True,
        "message": f"Detected {len(plates)} plate(s)",
        "plates": plates,
    }


@router.get("/logs")
def get_logs(limit: int = 50):
    """Get recent scan logs."""
    logs = get_scan_logs(limit)
    logger.info("Fetched %d scan logs", len(logs))
    return {"logs": logs, "count": len(logs)}


@router.get("/vehicle/{plate}")
def get_vehicle(plate: str):
    """Get info about a specific vehicle by plate number."""
    logger.info("Vehicle lookup: plate=%s", plate)
    vehicle = get_data(f"vehicle:{plate}")
    if not vehicle:
        logger.warning("Vehicle not found: plate=%s", plate)
        raise HTTPException(status_code=404, detail=f"Vehicle {plate} not found")

    history = get_plate_history(plate)
    logger.info("Vehicle found: plate=%s, history_count=%d", plate, len(history))
    return {"vehicle": vehicle, "history": history}
