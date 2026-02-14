import re
import numpy as np
from paddleocr import PaddleOCR
from app.utils.preprocessing import preprocess_plate
from app.utils.logging import get_logger

logger = get_logger(__name__)

# Initialize PaddleOCR once (it's expensive to create)
logger.info("Initializing PaddleOCR engine")
ocr = PaddleOCR(use_angle_cls=True, lang="en", show_log=False)
logger.info("PaddleOCR engine ready")


def extract_text(image: np.ndarray) -> dict:
    """
    Extract text from a cropped license plate image.

    Runs preprocessing, then PaddleOCR, then text cleaning.

    Args:
        image: BGR numpy array of the cropped plate region

    Returns:
        dict with:
        - raw_text: what PaddleOCR returned (joined)
        - clean_text: cleaned plate number
        - ocr_confidence: average confidence from OCR
    """
    if image is None or image.size == 0:
        logger.warning("Empty image passed to OCR")
        return {"raw_text": "", "clean_text": "", "ocr_confidence": 0.0}

    # Preprocess for better OCR results
    try:
        processed = preprocess_plate(image)
        logger.debug("Preprocessing succeeded: output shape=%s", processed.shape)
    except Exception as e:
        logger.warning("Preprocessing failed, using original image: %s", e)
        processed = image

    # Run OCR on both original and preprocessed, pick best result
    results = []

    for label, img in [("preprocessed", processed), ("original", image)]:
        try:
            ocr_result = ocr.ocr(img, cls=True)
            if ocr_result and ocr_result[0]:
                texts = []
                confidences = []
                for line in ocr_result[0]:
                    text = line[1][0]
                    conf = line[1][1]
                    texts.append(text)
                    confidences.append(conf)

                raw = " ".join(texts)
                avg_conf = sum(confidences) / len(confidences) if confidences else 0
                logger.debug("OCR [%s]: raw='%s', avg_conf=%.3f", label, raw, avg_conf)
                results.append((raw, avg_conf))
            else:
                logger.debug("OCR [%s]: no text found", label)
        except Exception as e:
            logger.warning("OCR [%s] failed: %s", label, e)
            continue

    if not results:
        logger.warning("OCR produced no results from either image variant")
        return {"raw_text": "", "clean_text": "", "ocr_confidence": 0.0}

    # Pick the result with highest confidence
    best_raw, best_conf = max(results, key=lambda x: x[1])

    clean = clean_plate_text(best_raw)
    logger.info("OCR final: raw='%s' -> clean='%s', confidence=%.3f", best_raw, clean, best_conf)

    return {
        "raw_text": best_raw,
        "clean_text": clean,
        "ocr_confidence": round(best_conf, 3),
    }


def clean_plate_text(text: str) -> str:
    """
    Clean OCR output to produce a valid plate number.

    - Remove all non-alphanumeric characters
    - Convert to uppercase
    - Fix common OCR misreads (O->0, I->1, etc.)
    """
    # Remove everything except letters and digits
    text = re.sub(r"[^A-Za-z0-9]", "", text)
    text = text.upper().strip()

    # Common OCR corrections for license plates
    corrections = {
        "O": "0",
        "I": "1",
        "S": "5",
        "B": "8",
        "G": "6",
        "Z": "2",
    }

    # Only apply corrections when the character is surrounded by digits
    result = list(text)
    for i, char in enumerate(result):
        if char in corrections:
            left_is_digit = (i > 0 and result[i - 1].isdigit())
            right_is_digit = (i < len(result) - 1 and result[i + 1].isdigit())
            if left_is_digit and right_is_digit:
                result[i] = corrections[char]

    return "".join(result)
