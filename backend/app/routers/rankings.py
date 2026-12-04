from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import CollegeSummary
from app.services.rankings import get_ranked_colleges

router = APIRouter(prefix="/api", tags=["rankings"])


@router.get("/rankings", response_model=list[CollegeSummary])
def get_rankings(
    city: Optional[str] = None,
    district: Optional[str] = None,
    branch: Optional[str] = None,
    autonomous: Optional[bool] = None,
    w_cutoff: float = Query(0.35, ge=0.0, le=1.0),
    w_placements: float = Query(0.25, ge=0.0, le=1.0),
    w_accred: float = Query(0.20, ge=0.0, le=1.0),
    w_auto: float = Query(0.10, ge=0.0, le=1.0),
    w_fees: float = Query(0.10, ge=0.0, le=1.0),
    limit: int = Query(100, ge=1, le=450),
    db: Session = Depends(get_db),
):
    rows = get_ranked_colleges(
        db,
        district=district,
        city=city,
        branch_group=branch,
        autonomous=autonomous,
        sort="score",
        w_cutoff=w_cutoff,
        w_placements=w_placements,
        w_accred=w_accred,
        w_auto=w_auto,
        w_fees=w_fees,
    )
    return rows[:limit]
