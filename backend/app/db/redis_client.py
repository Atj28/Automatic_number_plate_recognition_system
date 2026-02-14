import redis
import json
import os
from datetime import datetime
from app.utils.logging import get_logger

logger = get_logger(__name__)

REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))

logger.info("Connecting to Redis at %s:%d", REDIS_HOST, REDIS_PORT)
r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)


def get_data(key: str):
    """Get JSON data from Redis by key."""
    data = r.get(key)
    if data:
        logger.debug("Redis GET %s: found", key)
        return json.loads(data)
    logger.debug("Redis GET %s: not found", key)
    return None


def set_data(key: str, data: dict, ttl: int = None):
    """Set JSON data in Redis with optional TTL (seconds)."""
    r.set(key, json.dumps(data))
    if ttl:
        r.expire(key, ttl)
    logger.debug("Redis SET %s (ttl=%s)", key, ttl)


def save_scan_log(plate: str, confidence: float, image_filename: str = None):
    """Save a scan log entry to Redis as a sorted set (by timestamp)."""
    now = datetime.utcnow().isoformat()
    entry = {
        "plate": plate,
        "confidence": round(confidence, 2),
        "timestamp": now,
        "image": image_filename,
    }
    score = datetime.utcnow().timestamp()
    r.zadd("scan_logs", {json.dumps(entry): score})
    r.zadd(f"plate:{plate}:history", {json.dumps(entry): score})
    logger.debug("Scan log saved: plate=%s, score=%.2f", plate, score)
    return entry


def get_scan_logs(limit: int = 50):
    """Get recent scan logs, newest first."""
    raw = r.zrevrange("scan_logs", 0, limit - 1)
    logger.debug("Fetched %d scan logs from Redis", len(raw))
    return [json.loads(entry) for entry in raw]


def get_plate_history(plate: str, limit: int = 20):
    """Get scan history for a specific plate."""
    raw = r.zrevrange(f"plate:{plate}:history", 0, limit - 1)
    logger.debug("Fetched %d history entries for plate=%s", len(raw), plate)
    return [json.loads(entry) for entry in raw]


def ping():
    """Check Redis connection."""
    try:
        result = r.ping()
        logger.debug("Redis ping: OK")
        return result
    except redis.ConnectionError as e:
        logger.error("Redis ping failed: %s", e)
        return False
