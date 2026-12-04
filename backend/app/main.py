import os
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from app.routers import colleges, extras, meta, predict, rankings

app = FastAPI(
    title="Maharashtra Engineering College Predictor API",
    version="1.0.0",
    description="Official MHT-CET CAP (2022-2026), JoSAA (2022-2026), MahaFRA Fees, and NIRF College Predictor & Rankings API",
)

allowed_origins = os.getenv("CORS_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(predict.router)
app.include_router(colleges.router)
app.include_router(rankings.router)
app.include_router(meta.router)
app.include_router(extras.router)


@app.get("/health")
def health_check():
    return {"status": "ok"}
