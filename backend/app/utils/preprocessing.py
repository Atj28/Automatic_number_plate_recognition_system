import cv2
import numpy as np
from app.utils.logging import get_logger

logger = get_logger(__name__)


def preprocess_plate(image: np.ndarray) -> np.ndarray:
    """
    Preprocess a cropped license plate image for better OCR accuracy.

    Pipeline:
    1. Resize to standard height (keeps aspect ratio)
    2. Convert to grayscale
    3. Denoise
    4. Apply CLAHE for contrast enhancement
    5. Adaptive thresholding for clean binary image
    6. Slight dilation to connect broken characters

    Args:
        image: BGR numpy array of the cropped plate

    Returns:
        Preprocessed grayscale image ready for OCR
    """
    if image is None or image.size == 0:
        raise ValueError("Empty image passed to preprocessing")

    logger.debug("Preprocessing plate: input shape=%s", image.shape)

    # 1. Resize to standard height while keeping aspect ratio
    target_height = 100
    h, w = image.shape[:2]
    if h > 0:
        scale = target_height / h
        new_w = int(w * scale)
        image = cv2.resize(image, (new_w, target_height), interpolation=cv2.INTER_CUBIC)
        logger.debug("Resized to %dx%d", new_w, target_height)

    # 2. Convert to grayscale
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image.copy()

    # 3. Denoise
    denoised = cv2.fastNlMeansDenoising(gray, h=10)

    # 4. CLAHE (Contrast Limited Adaptive Histogram Equalization)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(denoised)

    # 5. Adaptive thresholding
    binary = cv2.adaptiveThreshold(
        enhanced, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        blockSize=11,
        C=2
    )

    # 6. Slight morphological operation to clean up
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
    cleaned = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)

    logger.debug("Preprocessing complete: output shape=%s", cleaned.shape)
    return cleaned
