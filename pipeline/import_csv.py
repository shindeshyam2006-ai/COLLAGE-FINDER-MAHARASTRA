import csv
import os
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR / "backend"))

from app.database import Base, SessionLocal, engine
from app.models import Branch, College, CollegeInsight, Cutoff, Placement


def _to_bool(val: str | None) -> bool | None:
    if val is None or val == "":
        return None
    return str(val).strip().lower() in ("1", "true", "yes", "y")


def _to_int(val: str | None) -> int | None:
    if val is None or str(val).strip() == "":
        return None
    return int(float(str(val).strip()))


def _to_float(val: str | None) -> float | None:
    if val is None or str(val).strip() == "":
        return None
    return float(str(val).strip())


def import_from_dir(processed_dir: Path) -> dict[str, int]:
    """Recreates database tables and bulk-loads normalized CSVs into SQLite/PostgreSQL."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    counts = {"colleges": 0, "branches": 0, "cutoffs": 0, "placements": 0, "insights": 0}
    try:
        college_map: dict[str, int] = {}
        with open(processed_dir / "colleges.csv", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                c = College(
                    dte_code=row["dte_code"],
                    admission_portal=row["admission_portal"] or "MHT-CET CAP",
                    name=row["name"],
                    short_name=row.get("short_name") or None,
                    city=row.get("city") or None,
                    district=row.get("district") or None,
                    region=row.get("region") or None,
                    address=row.get("address") or None,
                    university=row.get("university") or None,
                    status=row.get("status") or None,
                    autonomous=bool(_to_bool(row.get("autonomous"))),
                    autonomous_since=_to_int(row.get("autonomous_since")),
                    newly_autonomous=bool(_to_bool(row.get("newly_autonomous"))),
                    is_new_2026=bool(_to_bool(row.get("is_new_2026"))),
                    minority_status=row.get("minority_status") or None,
                    established_year=_to_int(row.get("established_year")),
                    naac_grade=row.get("naac_grade") or None,
                    nirf_rank=_to_int(row.get("nirf_rank")),
                    nirf_band=row.get("nirf_band") or None,
                    nirf_year=_to_int(row.get("nirf_year")),
                    nirf_score=_to_float(row.get("nirf_score")),
                    tuition_fee=_to_int(row.get("tuition_fee")),
                    development_fee=_to_int(row.get("development_fee")),
                    fees_per_year=_to_int(row.get("fees_per_year")),
                    fee_source=row.get("fee_source") or None,
                    total_intake=_to_int(row.get("total_intake")),
                    website_url=row.get("website_url") or None,
                    admission_url=row.get("admission_url") or None,
                    maps_url=row.get("maps_url") or None,
                    cetcell_url=row.get("cetcell_url") or None,
                    hostel=_to_bool(row.get("hostel")),
                    description=row.get("description") or None,
                    logo_url=row.get("logo_url") or None,
                    cover_image_url=row.get("cover_image_url") or None,
                    lat=_to_float(row.get("lat")),
                    lon=_to_float(row.get("lon")),
                    momentum_tag=row.get("momentum_tag") or "Stable",
                    momentum_reason=row.get("momentum_reason") or None,
                    cutoff_delta_2y=_to_float(row.get("cutoff_delta_2y")),
                    base_score=_to_float(row.get("base_score")),
                    data_source=row["data_source"],
                    data_year=_to_int(row["data_year"]) or 2026,
                )
                db.add(c)
                db.flush()
                college_map[c.dte_code] = c.id
                counts["colleges"] += 1
        db.commit()

        branch_map: dict[tuple[str, str], int] = {}
        with open(processed_dir / "branches.csv", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                cid = college_map.get(row["college_dte_code"])
                if not cid:
                    continue
                b = Branch(
                    college_id=cid,
                    choice_code=row["choice_code"],
                    branch_name=row["branch_name"],
                    branch_group=row["branch_group"],
                    intake=_to_int(row.get("intake")),
                    tfws_intake=_to_int(row.get("tfws_intake")),
                    nba_accredited=bool(_to_bool(row.get("nba_accredited"))),
                    gender_restriction=row.get("gender_restriction") or "Co-Education",
                    university=row.get("university") or None,
                    data_source=row["data_source"],
                    data_year=_to_int(row["data_year"]) or 2026,
                )
                db.add(b)
                db.flush()
                branch_map[(row["college_dte_code"], row["choice_code"])] = b.id
                counts["branches"] += 1
        db.commit()

        # Bulk insert cutoffs in chunks for high speed
        cutoff_batch = []
        with open(processed_dir / "cutoffs.csv", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                bid = branch_map.get((row["college_dte_code"], row["choice_code"]))
                if not bid:
                    continue
                cutoff_batch.append(
                    {
                        "branch_id": bid,
                        "exam_type": row["exam_type"],
                        "year": int(row["year"]),
                        "cap_round": int(row["cap_round"]),
                        "is_final_for_category": bool(_to_bool(row.get("is_final_for_category"))),
                        "category": row["category"],
                        "gender": row["gender"],
                        "seat_type": row["seat_type"],
                        "quota_scope": row["quota_scope"],
                        "stage": row.get("stage") or None,
                        "closing_percentile": _to_float(row.get("closing_percentile")),
                        "opening_rank": _to_int(row.get("opening_rank")),
                        "closing_rank": _to_int(row.get("closing_rank")),
                        "source": row["source"],
                    }
                )
                counts["cutoffs"] += 1
                if len(cutoff_batch) >= 10000:
                    db.bulk_insert_mappings(Cutoff, cutoff_batch)
                    db.commit()
                    cutoff_batch.clear()
        if cutoff_batch:
            db.bulk_insert_mappings(Cutoff, cutoff_batch)
            db.commit()

        with open(processed_dir / "placements.csv", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                cid = college_map.get(row["college_dte_code"])
                if not cid:
                    continue
                bid = branch_map.get((row["college_dte_code"], row.get("choice_code") or ""))
                db.add(
                    Placement(
                        college_id=cid,
                        branch_id=bid,
                        year=int(row["year"]),
                        intake_count=_to_int(row.get("intake_count")),
                        graduated_count=_to_int(row.get("graduated_count")),
                        students_placed=_to_int(row.get("students_placed")),
                        higher_studies_count=_to_int(row.get("higher_studies_count")),
                        highest_package_lpa=_to_float(row.get("highest_package_lpa")),
                        average_package_lpa=_to_float(row.get("average_package_lpa")),
                        median_package_lpa=_to_float(row.get("median_package_lpa")),
                        top_recruiters=row.get("top_recruiters") or None,
                        source=row["source"],
                    )
                )
                counts["placements"] += 1
        db.commit()

        insights_file = processed_dir / "insights.csv"
        if insights_file.exists():
            with open(insights_file, encoding="utf-8", newline="") as f:
                for row in csv.DictReader(f):
                    cid = college_map.get(row["college_dte_code"]) if row.get("college_dte_code") else None
                    db.add(
                        CollegeInsight(
                            college_id=cid,
                            insight_type=row["insight_type"],
                            title=row["title"],
                            description=row["description"],
                            metric_value=_to_float(row.get("metric_value")),
                            year=int(row["year"]),
                            source=row["source"],
                        )
                    )
                    counts["insights"] += 1
            db.commit()
    finally:
        db.close()

    return counts


if __name__ == "__main__":
    proc = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT_DIR / "data" / "processed"
    stats = import_from_dir(proc)
    print("Imported into database:", stats)
