
import os
import asyncio
import logging

from contextlib import asynccontextmanager
from threading import Thread

from fastapi import FastAPI, Request

from src.vision.pipeline import OccupancyPipeline


logger = logging.getLogger(__name__)

RTSP_URL = os.getenv(
    "RTSP_URL",
    "rtsp://127.0.0.1:8554/cafe"
)


@asynccontextmanager
async def lifespan(app: FastAPI):

    # Initialize the video processing pipeline.
    pipeline = OccupancyPipeline(
        rtsp_url=RTSP_URL
    )

    # Store the pipeline in application state.
    app.state.pipeline = pipeline

    # Start background video processing.
    worker = Thread(
        target=pipeline.run,
        name="occupancy-worker",
        daemon=True
    )

    worker.start()

    print("Occupancy pipeline started")

    try:
        yield

    finally:

        # Request graceful shutdown.
        pipeline.stop()

        await asyncio.to_thread(
            worker.join,
            10
        )

        if worker.is_alive():
            logger.warning(
                "Pipeline worker did not stop within 10 seconds"
            )
        else:
            print("Occupancy pipeline stopped")


app = FastAPI(
    title="Cafe Table Occupancy API",
    description=(
        "Real-time cafe table occupancy "
        "monitoring using computer vision"
    ),
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/")
def root():

    return {
        "service": "Cafe Table Occupancy",
        "version": "1.0.0",
        "endpoints": {
            "tables": "/tables",
            "health": "/health",
            "documentation": "/docs"
        }
    }


@app.get("/health")
def health(request: Request):

    pipeline = request.app.state.pipeline

    return pipeline.get_health()


@app.get("/tables")
def get_tables(request: Request):

    pipeline = request.app.state.pipeline

    return pipeline.get_tables()
