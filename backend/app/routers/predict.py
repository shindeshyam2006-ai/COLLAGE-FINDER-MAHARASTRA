from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import PredictRequest, PredictResponse
from app.services.predictor import run_prediction

router = APIRouter(prefix="/api", tags=["predict"])


@router.post("/predict", response_model=PredictResponse)
def predict_colleges(payload: PredictRequest, db: Session = Depends(get_db)):
    return run_prediction(db, payload)
