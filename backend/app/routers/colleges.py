from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Branch, College, CollegeInsight, Cutoff, Placement
from app.schemas import (
    BranchDetail,
    CollegeProfile,
    CollegeSummary,
    InsightItem,
    PlacementRecord,
    TrendPoint,
)
from app.services.analytics import linear_trend_forecast_percentile, linear_trend_forecast_rank
from app.services.rankings import get_ranked_colleges

router = APIRouter(prefix="/api", tags=["colleges"])


def _build_college_profile(db: Session, col: College) -> CollegeProfile:
    branches = (
        db.execute(select(Branch).where(Branch.college_id == col.id).order_by(Branch.branch_group, Branch.branch_name))
        .scalars()
        .all()
    )
    branch_ids = [b.id for b in branches]
    cutoffs_by_br: dict[int, list[Cutoff]] = {bid: [] for bid in branch_ids}
    if branch_ids:
        for c in (
            db.execute(select(Cutoff).where(Cutoff.branch_id.in_(branch_ids)).order_by(Cutoff.year, Cutoff.cap_round))
            .scalars()
            .all()
        ):
            cutoffs_by_br[c.branch_id].append(c)

    placements = (
        db.execute(select(Placement).where(Placement.college_id == col.id).order_by(Placement.year.desc()))
        .scalars()
        .all()
    )
    pl_records = [
        PlacementRecord(
            year=p.year,
            intake_count=p.intake_count,
            graduated_count=p.graduated_count,
            students_placed=p.students_placed,
            placement_rate_pct=round((p.students_placed / p.graduated_count) * 100.0, 1)
            if (p.students_placed and p.graduated_count)
            else None,
            highest_package_lpa=p.highest_package_lpa,
            average_package_lpa=p.average_package_lpa,
            median_package_lpa=p.median_package_lpa,
            top_recruiters=p.top_recruiters,
            source=p.source,
        )
        for p in placements
    ]

    insights_rows = (
        db.execute(select(CollegeInsight).where(CollegeInsight.college_id == col.id).order_by(CollegeInsight.year.desc()))
        .scalars()
        .all()
    )
    insight_items = [
        InsightItem(
            id=ins.id,
            college_id=col.id,
            dte_code=col.dte_code,
            college_name=col.short_name or col.name,
            district=col.district,
            insight_type=ins.insight_type,
            title=ins.title,
            description=ins.description,
            metric_value=ins.metric_value,
            year=ins.year,
            source=ins.source,
        )
        for ins in insights_rows
    ]

    br_details: list[BranchDetail] = []
    top_open_latest: Optional[float] = None

    for br in branches:
        crows = cutoffs_by_br.get(br.id, [])
        finals = [r for r in crows if r.is_final_for_category]

        # Extract canonical primary Open, OBC, AI, and JoSAA series across years
        open_pts: dict[int, Cutoff] = {}
        obc_pts: dict[int, Cutoff] = {}
        ai_pts: dict[int, Cutoff] = {}
        josaa_open_pts: dict[int, Cutoff] = {}

        for r in finals:
            if r.exam_type == "MHT-CET" and r.category == "OPEN" and r.gender == "General":
                if r.quota_scope in ("State Level", "Home University"):
                    if r.year not in open_pts or r.quota_scope == "State Level":
                        open_pts[r.year] = r
            elif r.exam_type == "MHT-CET" and r.category == "OBC" and r.gender == "General":
                if r.quota_scope in ("State Level", "Home University"):
                    if r.year not in obc_pts or r.quota_scope == "State Level":
                        obc_pts[r.year] = r
            elif r.exam_type == "JEE-Main-CAP":
                ai_pts[r.year] = r
            elif r.exam_type in ("JEE-Main-JoSAA", "JEE-Advanced-JoSAA") and r.category == "OPEN" and r.gender == "General":
                if r.quota_scope in ("All India", "Other State", "Home State"):
                    if r.year not in josaa_open_pts or r.quota_scope in ("All India", "Other State"):
                        josaa_open_pts[r.year] = r

        open_yrs = sorted(open_pts.keys(), reverse=True)
        latest_open = open_pts[open_yrs[0]].closing_percentile if open_yrs else None
        prev_open = open_pts[open_yrs[1]].closing_percentile if len(open_yrs) > 1 else None
        if latest_open is not None:
            top_open_latest = max(top_open_latest or 0.0, latest_open)

        obc_yrs = sorted(obc_pts.keys(), reverse=True)
        latest_obc = obc_pts[obc_yrs[0]].closing_percentile if obc_yrs else None

        ai_yrs = sorted(ai_pts.keys(), reverse=True)
        latest_ai = ai_pts[ai_yrs[0]].closing_percentile if ai_yrs else None

        j_yrs = sorted(josaa_open_pts.keys(), reverse=True)
        latest_j_cr = josaa_open_pts[j_yrs[0]].closing_rank if j_yrs else None

        # Build clean multi-year trend points (prefer Open MHT-CET or JoSAA Open)
        trend_points: list[TrendPoint] = []
        if open_pts:
            for yr in sorted(open_pts.keys()):
                r = open_pts[yr]
                trend_points.append(
                    TrendPoint(
                        year=yr,
                        closing_percentile=round(r.closing_percentile, 2) if r.closing_percentile is not None else None,
                        closing_rank=r.closing_rank,
                        cap_round=r.cap_round,
                        seat_type=r.seat_type,
                        exam_type=r.exam_type,
                        source=r.source,
                    )
                )
            fc = linear_trend_forecast_percentile(
                [(yr, open_pts[yr].closing_percentile) for yr in sorted(open_pts.keys()) if open_pts[yr].closing_percentile is not None]
            )
        elif josaa_open_pts:
            for yr in sorted(josaa_open_pts.keys()):
                r = josaa_open_pts[yr]
                trend_points.append(
                    TrendPoint(
                        year=yr,
                        closing_rank=r.closing_rank,
                        opening_rank=r.opening_rank,
                        cap_round=r.cap_round,
                        seat_type=r.seat_type,
                        exam_type=r.exam_type,
                        source=r.source,
                    )
                )
            fc = linear_trend_forecast_rank(
                [(yr, josaa_open_pts[yr].closing_rank) for yr in sorted(josaa_open_pts.keys()) if josaa_open_pts[yr].closing_rank]
            )
        else:
            fc = None

        br_details.append(
            BranchDetail(
                id=br.id,
                choice_code=br.choice_code,
                branch_name=br.branch_name,
                branch_group=br.branch_group,
                intake=br.intake,
                tfws_intake=br.tfws_intake,
                nba_accredited=br.nba_accredited,
                gender_restriction=br.gender_restriction,
                latest_open_percentile=round(latest_open, 2) if latest_open is not None else None,
                prev_open_percentile=round(prev_open, 2) if prev_open is not None else None,
                latest_obc_percentile=round(latest_obc, 2) if latest_obc is not None else None,
                latest_ai_percentile=round(latest_ai, 2) if latest_ai is not None else None,
                latest_josaa_open_cr=latest_j_cr,
                trend_points=trend_points,
                forecast=fc,
            )
        )

    med_lpa = next((p.median_package_lpa for p in pl_records if p.median_package_lpa is not None), None)
    pl_src = next((p.source for p in pl_records if p.median_package_lpa is not None), None)

    summary = CollegeSummary(
        id=col.id,
        dte_code=col.dte_code,
        admission_portal=col.admission_portal,
        name=col.name,
        short_name=col.short_name,
        city=col.city,
        district=col.district,
        region=col.region,
        university=col.university,
        status=col.status,
        autonomous=col.autonomous,
        autonomous_since=col.autonomous_since,
        newly_autonomous=col.newly_autonomous,
        is_new_2026=col.is_new_2026,
        minority_status=col.minority_status,
        established_year=col.established_year,
        naac_grade=col.naac_grade,
        nirf_rank=col.nirf_rank,
        nirf_band=col.nirf_band,
        nirf_year=col.nirf_year,
        fees_per_year=col.fees_per_year,
        fee_source=col.fee_source,
        total_intake=col.total_intake,
        median_package_lpa=med_lpa,
        placement_source=pl_src,
        website_url=col.website_url,
        maps_url=col.maps_url,
        cover_image_url=col.cover_image_url,
        momentum_tag=col.momentum_tag or "Stable",
        momentum_reason=col.momentum_reason,
        cutoff_delta_2y=col.cutoff_delta_2y,
        base_score=col.base_score,
        custom_score=col.base_score,
        branch_count=len(branches),
        top_open_cutoff=round(top_open_latest, 2) if top_open_latest is not None else None,
    )

    return CollegeProfile(
        college=summary,
        address=col.address,
        tuition_fee=col.tuition_fee,
        development_fee=col.development_fee,
        admission_url=col.admission_url,
        cetcell_url=col.cetcell_url,
        hostel=col.hostel,
        description=col.description,
        lat=col.lat,
        lon=col.lon,
        data_source=col.data_source,
        data_year=col.data_year,
        branches=br_details,
        placements=pl_records,
        insights=insight_items,
    )


@router.get("/colleges", response_model=list[CollegeSummary])
def list_colleges(
    city: Optional[str] = None,
    district: Optional[str] = None,
    branch: Optional[str] = None,
    autonomous: Optional[bool] = None,
    q: Optional[str] = None,
    sort: str = Query("score", pattern="^(score|fees_asc|cutoff_desc|median_desc|name)$"),
    limit: int = Query(100, ge=1, le=450),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    rows = get_ranked_colleges(
        db,
        district=district,
        city=city,
        branch_group=branch,
        autonomous=autonomous,
        q=q,
        sort=sort,
    )
    return rows[offset : offset + limit]


@router.get("/compare", response_model=list[CollegeProfile])
def compare_colleges(ids: str = Query(..., description="Comma-separated college IDs or DTE codes"), db: Session = Depends(get_db)):
    tokens = [t.strip() for t in ids.split(",") if t.strip()][:3]
    if not tokens:
        raise HTTPException(status_code=400, detail="Provide 1 to 3 comma-separated college IDs.")
    profiles = []
    for tok in tokens:
        col = None
        if tok.isdigit():
            col = db.execute(select(College).where(College.id == int(tok))).scalar_one_or_none()
        if col is None:
            col = db.execute(select(College).where(College.dte_code == tok)).scalar_one_or_none()
        if col:
            profiles.append(_build_college_profile(db, col))
    if not profiles:
        raise HTTPException(status_code=404, detail="No matching colleges found.")
    return profiles


@router.get("/colleges/{college_key}", response_model=CollegeProfile)
def get_college_profile(college_key: str, db: Session = Depends(get_db)):
    col = None
    if college_key.isdigit():
        col = db.execute(select(College).where(College.id == int(college_key))).scalar_one_or_none()
    if col is None:
        col = db.execute(select(College).where(College.dte_code == college_key)).scalar_one_or_none()
    if not col:
        raise HTTPException(status_code=404, detail="College not found.")
    return _build_college_profile(db, col)
