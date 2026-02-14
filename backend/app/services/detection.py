import numpy as np
from ultralytics import YOLO
from app.utils.logging import get_logger

logger = get_logger(__name__)

# Load the custom license plate detection model
MODEL_PATH = "app/models/license_plate_detector.pt"
logger.info("Loading YOLO model from %s", MODEL_PATH)
model = YOLO(MODEL_PATH)
logger.info("YOLO model loaded successfully")


def detect_plate(image: np.ndarray) -> list[dict]:
    """
    Detect license plates in an image.

    Args:
        image: BGR numpy array (OpenCV format)

    Returns:
        List of detections, each with:
        - bbox: [x1, y1, x2, y2] pixel coordinates
        - confidence: float 0-1
        - cropped: numpy array of the cropped plate region
    """
    logger.debug("Running inference on image shape=%s", image.shape)
    results = model(image, conf=0.25)

    detections = []
    for result in results:
        boxes = result.boxes
        if boxes is None or len(boxes) == 0:
            continue

        for box in boxes:
            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
            conf = float(box.conf[0].cpu().numpy())

            # Add padding around the detected plate for better OCR
            h, w = image.shape[:2]
            pad_x = int((x2 - x1) * 0.05)
            pad_y = int((y2 - y1) * 0.1)
            x1_pad = max(0, x1 - pad_x)
            y1_pad = max(0, y1 - pad_y)
            x2_pad = min(w, x2 + pad_x)
            y2_pad = min(h, y2 + pad_y)

            cropped = image[y1_pad:y2_pad, x1_pad:x2_pad]

            logger.debug(
                "Detection: bbox=[%d,%d,%d,%d], conf=%.3f, crop_size=%s",
                x1, y1, x2, y2, conf, cropped.shape,
            )

            detections.append({
                "bbox": [int(x1), int(y1), int(x2), int(y2)],
                "confidence": conf,
                "cropped": cropped,
            })

    # Sort by confidence (highest first)
    detections.sort(key=lambda d: d["confidence"], reverse=True)
    logger.info("Detection complete: found %d plate(s)", len(detections))
    return detections
