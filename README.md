# ANPR System -- Automatic Number Plate Recognition

Version 1 (MVP) -- YOLOv8 pretrained + PaddleOCR.  
100% free and open source. Works globally (not country-specific).

**Expected Accuracy: 80--88%**

---

## How It Works

```
Image Upload
     |
YOLOv8 --> Detect Number Plate
     |
Crop Plate Region (with padding)
     |
Preprocessing (grayscale, denoise, CLAHE, threshold)
     |
PaddleOCR --> Extract Text
     |
Clean Text (fix common OCR misreads)
     |
Return Plate Number + Log to Redis
```

---

## Architecture

```
            +----------------+
            |   React UI     |
            |  (Upload Img)  |
            +-------+--------+
                    | HTTP
                    v
           +------------------+
           |   FastAPI API    |
           |  (Backend + ML)  |
           +--------+---------+
                    |
       +------------+-------------+
       |                          |
       v                          v
YOLOv8 Plate Detection       Redis DB
PaddleOCR                    (Vehicle Logs)
(Inference Layer)
```

| Layer    | Technology                |
|----------|---------------------------|
| Frontend | React + Vite + Nginx      |
| Backend  | FastAPI + YOLO + PaddleOCR|
| Database | Redis                     |
| Infra    | Docker Compose            |

---

## Project Structure

```
anpr-system/
├── docker-compose.yml              # Production compose (3 services)
├── docker-compose.dev.yml          # Dev override (hot-reload)
├── .gitignore
│
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py                 # FastAPI app + CORS
│       ├── api/
│       │   └── routes.py           # POST /api/detect, GET /api/logs, GET /api/vehicle/{plate}
│       ├── db/
│       │   └── redis_client.py     # Redis operations
│       ├── models/
│       │   └── license_plate_detector.pt   # YOLOv8 pretrained plate model
│       ├── services/
│       │   ├── detection.py        # YOLO plate detection + cropping
│       │   ├── ocr.py              # PaddleOCR + text cleaning
│       │   └── parking_service.py  # Vehicle IN/OUT tracking
│       └── utils/
│           ├── logging.py          # Centralized logger
│           └── preprocessing.py    # Image preprocessing pipeline
│
└── frontend/
    ├── Dockerfile                  # Production (multi-stage, nginx)
    ├── Dockerfile.dev              # Dev (vite hot-reload)
    ├── nginx.conf                  # API proxy + SPA routing
    ├── package.json
    ├── vite.config.js
    ├── index.html
    └── src/
        ├── main.jsx
        ├── index.css               # Global styles (dark theme)
        ├── App.jsx                 # Main app with Scan/Logs tabs
        ├── App.css
        └── components/
            ├── ImageUpload.jsx     # Drag-and-drop upload
            ├── ResultDisplay.jsx   # Plate number, confidence bars, status
            └── ScanLogs.jsx        # Scan history table
```

---

## Quick Start

### With Docker (recommended)

```bash
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- Swagger docs: http://localhost:8000/docs

### Local Development (without Docker for code)

```bash
# Terminal 1 -- Redis
docker run -d -p 6379:6379 redis:7-alpine

# Terminal 2 -- Backend
cd backend
pip install -r requirements.txt
REDIS_HOST=localhost uvicorn app.main:app --reload --port 8000

# Terminal 3 -- Frontend
cd frontend
npm install
VITE_API_URL=http://localhost:8000 npm run dev
```

### Dev Mode with Docker (hot-reload)

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build
```

---

## API Endpoints

### `POST /api/detect`

Upload an image, detect plates, extract text.

**Request:** multipart/form-data with `file` field (image).

**Response:**
```json
{
  "success": true,
  "message": "Detected 1 plate(s)",
  "plates": [
    {
      "plate": "MH12AB1234",
      "raw_text": "MH 12 AB 1234",
      "detection_confidence": 0.873,
      "ocr_confidence": 0.911,
      "bbox": [458, 584, 651, 659],
      "vehicle": {
        "plate": "MH12AB1234",
        "status": "IN",
        "time_in": "2026-02-14T09:35:32",
        "time_out": null,
        "last_seen": "2026-02-14T09:35:32",
        "scan_count": 1
      }
    }
  ]
}
```

### `GET /api/logs?limit=50`

Get recent scan history.

### `GET /api/vehicle/{plate}`

Get info and history for a specific plate.

### `GET /api/health`

Health check with Redis status.

---

## Processing Pipeline Details

### 1. Detection (YOLOv8)

- YOLOv8 model fine-tuned via transfer learning on a license plate dataset (`license_plate_detector.pt`)
- Base model pretrained on COCO, then retrained specifically to detect number plates
- Confidence threshold: 0.25
- Adds 5% horizontal and 10% vertical padding around detected plate for better OCR

### 2. Preprocessing

Six-step pipeline applied to the cropped plate before OCR:

1. Resize to 100px height (maintain aspect ratio)
2. Convert to grayscale
3. Denoise (`fastNlMeansDenoising`)
4. CLAHE contrast enhancement
5. Adaptive Gaussian thresholding
6. Morphological close to connect broken characters

### 3. OCR (PaddleOCR)

- Runs on both preprocessed and original image
- Picks the result with highest confidence
- Applies text cleaning: removes non-alphanumeric characters, uppercases
- Fixes common OCR misreads (O->0, I->1, S->5, etc.) only when surrounded by digits

### 4. Vehicle Tracking

- Toggles IN/OUT status per plate
- Tracks `time_in`, `time_out`, `last_seen`, `scan_count`
- Stores scan logs as sorted sets in Redis (ordered by timestamp)

---

## Logging

All backend modules use a centralized logger (`app/utils/logging.py`).

**Format:**
```
2026-02-14 09:35:31 | INFO     | app.services.detection | Detection complete: found 1 plate(s)
```

**Control via environment variable:**
```bash
LOG_LEVEL=DEBUG  # DEBUG, INFO, WARNING, ERROR (default: INFO)
```

DEBUG level adds: Redis key operations, bounding box coordinates, preprocessing dimensions, per-variant OCR results.

---

## Environment Variables

| Variable       | Default   | Description                 |
|----------------|-----------|-----------------------------|
| `REDIS_HOST`   | `redis`   | Redis hostname              |
| `REDIS_PORT`   | `6379`    | Redis port                  |
| `LOG_LEVEL`    | `INFO`    | Logging level               |
| `VITE_API_URL` | `http://localhost:8000` | Backend URL for frontend |

---

## Tech Stack

| Component      | Technology          | Purpose                    |
|----------------|---------------------|----------------------------|
| Detection      | YOLOv8 (Ultralytics)| License plate localization |
| OCR            | PaddleOCR v2        | Text extraction            |
| Preprocessing  | OpenCV              | Image enhancement for OCR  |
| Backend        | FastAPI             | REST API                   |
| Frontend       | React 18 + Vite 5   | Upload UI + results display|
| Database       | Redis 7             | Vehicle logs + scan history|
| Serving        | Nginx               | Frontend static + API proxy|
| Infrastructure | Docker Compose      | Container orchestration    |

---

## Notes

- For best results, use images where the license plate is clearly visible and at least ~150px wide in the frame.
- Very small or low-resolution images may detect the plate region but fail OCR extraction.
- The NNPACK warnings in logs (`Could not initialize NNPACK! Reason: Unsupported hardware`) are harmless -- PyTorch falls back to standard computation automatically.
- PaddleOCR downloads its detection/recognition models on first startup (~16MB total). These are cached in the container at `/root/.paddleocr/`.
