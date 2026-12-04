from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Branch, College, CollegeInsight, Cutoff
from app.schemas import InsightItem

router = APIRouter(prefix="/api", tags=["meta"])


@router.get("/meta")
def get_meta(db: Session = Depends(get_db)):
    districts_raw = (
        db.execute(
            select(College.district, func.count(College.id))
            .where(College.district.is_not(None))
            .group_by(College.district)
            .order_by(func.count(College.id).desc())
        )
        .all()
    )
    branch_groups = (
        db.execute(
            select(Branch.branch_group, func.count(Branch.id))
            .group_by(Branch.branch_group)
            .order_by(func.count(Branch.id).desc())
        )
        .all()
    )
    total_colleges = db.execute(select(func.count(College.id))).scalar_one()
    total_branches = db.execute(select(func.count(Branch.id))).scalar_one()
    total_cutoffs = db.execute(select(func.count(Cutoff.id))).scalar_one()
    newly_auto_count = db.execute(select(func.count(College.id)).where(College.newly_autonomous.is_(True))).scalar_one()
    years = sorted(db.execute(select(Cutoff.year).distinct()).scalars().all())

    return {
        "stats": {
            "total_colleges": total_colleges,
            "total_branches": total_branches,
            "total_cutoffs": total_cutoffs,
            "newly_autonomous_colleges": newly_auto_count,
            "years_covered": years,
            "used_sample_data": False,
        },
        "districts": [{"name": d, "count": cnt} for d, cnt in districts_raw],
        "city_shortcuts": ["Pune", "Mumbai", "Nagpur", "Nashik", "Chhatrapati Sambhajinagar", "Kolhapur", "Thane", "Sangli"],
        "branch_groups": [{"name": bg, "count": cnt} for bg, cnt in branch_groups],
        "categories": [
            {"code": "OPEN", "label": "Open / General"},
            {"code": "OBC", "label": "OBC (Other Backward Class)"},
            {"code": "EWS", "label": "EWS (Economically Weaker Section)"},
            {"code": "SEBC", "label": "SEBC"},
            {"code": "SC", "label": "SC"},
            {"code": "ST", "label": "ST"},
            {"code": "VJ", "label": "VJ / DT (NT-A)"},
            {"code": "NT1", "label": "NT-B (NT1)"},
            {"code": "NT2", "label": "NT-C (NT2)"},
            {"code": "NT3", "label": "NT-D (NT3)"},
            {"code": "SBC", "label": "SBC"},
            {"code": "TFWS", "label": "TFWS (Tuition Fee Waiver)"},
        ],
    }


@router.get("/insights", response_model=list[InsightItem])
def get_insights(
    insight_type: Optional[str] = None,
    district: Optional[str] = None,
    db: Session = Depends(get_db),
):
    stmt = (
        select(CollegeInsight, College)
        .outerjoin(College, CollegeInsight.college_id == College.id)
        .order_by(CollegeInsight.year.desc(), CollegeInsight.id.asc())
    )
    if insight_type:
        stmt = stmt.where(CollegeInsight.insight_type == insight_type)
    if district:
        stmt = stmt.where(College.district == district)

    rows = db.execute(stmt).all()
    return [
        InsightItem(
            id=ins.id,
            college_id=col.id if col else None,
            dte_code=col.dte_code if col else None,
            college_name=(col.short_name or col.name) if col else None,
            district=col.district if col else None,
            insight_type=ins.insight_type,
            title=ins.title,
            description=ins.description,
            metric_value=ins.metric_value,
            year=ins.year,
            source=ins.source,
        )
        for ins, col in rows
    ]
