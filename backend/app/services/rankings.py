from typing import Optional
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Branch, College, Cutoff, Placement
from app.schemas import CollegeSummary
from app.services.predictor import expand_districts


def get_ranked_colleges(
    db: Session,
    district: Optional[str] = None,
    city: Optional[str] = None,
    branch_group: Optional[str] = None,
    autonomous: Optional[bool] = None,
    q: Optional[str] = None,
    sort: str = "score",
    w_cutoff: float = 0.35,
    w_placements: float = 0.25,
    w_accred: float = 0.20,
    w_auto: float = 0.10,
    w_fees: float = 0.10,
) -> list[CollegeSummary]:
    stmt = select(College)
    if district:
        dists = expand_districts([district])
        stmt = stmt.where(College.district.in_(dists))
    if city:
        stmt = stmt.where(College.city.ilike(f"%{city}%"))
    if autonomous is not None:
        stmt = stmt.where(College.autonomous.is_(autonomous))
    if q:
        q_like = f"%{q.strip()}%"
        stmt = stmt.where(
            College.name.ilike(q_like)
            | College.dte_code.ilike(q_like)
            | College.district.ilike(q_like)
            | College.city.ilike(q_like)
        )

    colleges = db.execute(stmt).scalars().all()
    if not colleges:
        return []

    cids = [c.id for c in colleges]
    if branch_group:
        matching_cids = set(
            db.execute(
                select(Branch.college_id).where(
                    Branch.college_id.in_(cids),
                    Branch.branch_group == branch_group,
                )
            )
            .scalars()
            .all()
        )
        colleges = [c for c in colleges if c.id in matching_cids]
        cids = [c.id for c in colleges]
        if not colleges:
            return []

    # Branch counts
    br_counts = dict(
        db.execute(
            select(Branch.college_id, func.count(Branch.id))
            .where(Branch.college_id.in_(cids))
            .group_by(Branch.college_id)
        ).all()
    )

    # Latest placement median package per college
    pl_map: dict[int, tuple[float, str]] = {}
    for pl in (
        db.execute(
            select(Placement)
            .where(Placement.college_id.in_(cids), Placement.median_package_lpa.is_not(None))
            .order_by(Placement.year.desc())
        )
        .scalars()
        .all()
    ):
        if pl.college_id not in pl_map:
            pl_map[pl.college_id] = (pl.median_package_lpa, pl.source)

    # Top open cutoff per college (latest available MHT-CET Open cutoff)
    open_cutoffs = dict(
        db.execute(
            select(Branch.college_id, func.max(Cutoff.closing_percentile))
            .join(Branch, Cutoff.branch_id == Branch.id)
            .where(
                Branch.college_id.in_(cids),
                Cutoff.exam_type == "MHT-CET",
                Cutoff.category == "OPEN",
                Cutoff.is_final_for_category.is_(True),
                Cutoff.year >= 2025,
            )
            .group_by(Branch.college_id)
        ).all()
    )

    # Normalize custom weights
    total_w = max(0.01, w_cutoff + w_placements + w_accred + w_auto + w_fees)
    wc, wp, wa, wau, wf = w_cutoff / total_w, w_placements / total_w, w_accred / total_w, w_auto / total_w, w_fees / total_w

    out: list[CollegeSummary] = []
    for c in colleges:
        med, psrc = pl_map.get(c.id, (None, None))
        top_cut = open_cutoffs.get(c.id)
        cutoff_strength = top_cut if top_cut is not None else (99.8 if c.admission_portal == "JoSAA" else 50.0)
        placement_score = min(100.0, (med / 15.0) * 100.0) if med else min(80.0, cutoff_strength * 0.65)
        nirf_bonus = (
            95.0
            if (c.nirf_rank and c.nirf_rank <= 50)
            else (85.0 if c.nirf_rank else (72.0 if c.nirf_band in ("101-150", "151-200", "201-300") else 45.0))
        )
        naac_bonus = {"A++": 98.0, "A+": 90.0, "A": 80.0}.get(c.naac_grade or "", 40.0)
        accred_score = 0.6 * nirf_bonus + 0.4 * naac_bonus
        auto_score = 90.0 if c.autonomous else 45.0
        fee_score = max(20.0, min(100.0, 100.0 - ((c.fees_per_year or 110000) - 50000) / 3000.0)) if c.fees_per_year else 60.0

        custom_score = round(
            wc * cutoff_strength + wp * placement_score + wa * accred_score + wau * auto_score + wf * fee_score,
            2,
        )

        out.append(
            CollegeSummary(
                id=c.id,
                dte_code=c.dte_code,
                admission_portal=c.admission_portal,
                name=c.name,
                short_name=c.short_name,
                city=c.city,
                district=c.district,
                region=c.region,
                university=c.university,
                status=c.status,
                autonomous=c.autonomous,
                autonomous_since=c.autonomous_since,
                newly_autonomous=c.newly_autonomous,
                is_new_2026=c.is_new_2026,
                minority_status=c.minority_status,
                established_year=c.established_year,
                naac_grade=c.naac_grade,
                nirf_rank=c.nirf_rank,
                nirf_band=c.nirf_band,
                nirf_year=c.nirf_year,
                fees_per_year=c.fees_per_year,
                fee_source=c.fee_source,
                total_intake=c.total_intake,
                median_package_lpa=med,
                placement_source=psrc,
                website_url=c.website_url,
                maps_url=c.maps_url,
                cover_image_url=c.cover_image_url,
                momentum_tag=c.momentum_tag or "Stable",
                momentum_reason=c.momentum_reason,
                cutoff_delta_2y=c.cutoff_delta_2y,
                base_score=c.base_score,
                custom_score=custom_score,
                branch_count=br_counts.get(c.id, 0),
                top_open_cutoff=round(top_cut, 2) if top_cut is not None else None,
            )
        )

    if sort == "fees_asc":
        out.sort(key=lambda x: (x.fees_per_year is None, x.fees_per_year or 9999999, -(x.custom_score or 0)))
    elif sort == "cutoff_desc":
        out.sort(key=lambda x: (x.top_open_cutoff is None, -(x.top_open_cutoff or 0), -(x.custom_score or 0)))
    elif sort == "median_desc":
        out.sort(key=lambda x: (x.median_package_lpa is None, -(x.median_package_lpa or 0), -(x.custom_score or 0)))
    elif sort == "name":
        out.sort(key=lambda x: x.name.lower())
    else:
        out.sort(key=lambda x: (-(x.custom_score or 0), -(x.top_open_cutoff or 0)))

    return out
