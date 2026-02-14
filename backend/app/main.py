from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.utils.logging import get_logger

logger = get_logger(__name__)

app = FastAPI(
    title="ANPR System",
    description="Automatic Number Plate Recognition - MVP",
    version="1.0.0",
)

# CORS -- allow React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.on_event("startup")
def startup():
    logger.info("ANPR backend starting up")


@app.on_event("shutdown")
def shutdown():
    logger.info("ANPR backend shutting down")


@app.get("/")
def health_check():
    return {"status": "ANPR backend running", "version": "1.0.0"}
