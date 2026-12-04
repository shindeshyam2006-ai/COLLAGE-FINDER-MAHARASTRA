import json
from collections import defaultdict
from pathlib import Path
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Branch, College, Cutoff, Placement
from app.schemas import PredictRequest, PredictResponse, PredictedOption
from app.services.analytics import linear_trend_forecast_percentile, linear_trend_forecast_rank

CONFIG_DIR = Path(__file__).resolve().parents[1] / "config"

DISTRICT_ALIASES = {
    "Mumbai": ["Mumbai City", "Mumbai Suburban"],
    "Mumbai (All)": ["Mumbai City", "Mumbai Suburban"],
    "Aurangabad": ["Chhatrapati Sambhajinagar"],
    "Chhatrapati Sambhajinagar": ["Chhatrapati Sambhajinagar"],
    "Ahmednagar": ["Ahilyanagar"],
    "Ahilyanagar": ["Ahilyanagar"],
    "Osmanabad": ["Dharashiv"],
    "Dharashiv": ["Dharashiv"],
}


def load_rules() -> dict:
    with open(CONFIG_DIR / "eligibility_rules.json", encoding="utf-8") as f:
        return json.load(f)


def load_pred_config() -> dict:
    with open(CONFIG_DIR / "prediction_config.json", encoding="utf-8") as f:
        return json.load(f)


def expand_districts(districts: list[str]) -> set[str]:
    out = set()
    for d in districts:
        d_clean = d.strip()
        if d_clean in DISTRICT_ALIASES:
            out.update(DISTRICT_ALIASES[d_clean])
        elif d_clean:
            out.add(d_clean)
    return out


def check_eligibility(req: PredictRequest, rules: dict) -> tuple[bool, str, bool, str]:
    cap_rules = rules["mht_cet_cap"]
    josaa_rules = rules["josaa"]

    cat_upper = req.category.upper().strip()
    is_mh = req.home_university != "Outside Maharashtra"
    is_reserved_mh = is_mh and (cat_upper in cap_rules["reserved_categories_mh"])
    min_pcm_cap = (
        cap_rules["min_12th_pcm_percent_reserved_mh"]
        if is_reserved_mh
        else cap_rules["min_12th_pcm_percent_open"]
    )
    has_cap_score = ((req.mht_cet_percentile or 0) > 0) or ((req.jee_main_percentile or 0) > 0)

    if req.pcm_percent < min_pcm_cap:
        cap_ok = False
        cap_msg = (
            f"Not eligible for MHT-CET CAP: 12th PCM {req.pcm_percent:.1f}% is below the "
            f"minimum {min_pcm_cap:.0f}% required for {cat_upper} ({'Maharashtra' if is_mh else 'Outside MH'}) "
            f"under CET Cell Brochure 2026-27."
        )
    elif not has_cap_score:
        cap_ok = False
        cap_msg = "Enter a non-zero MHT-CET percentile or JEE Main percentile to evaluate CAP eligibility."
    else:
        cap_ok = True
        cap_msg = f"Eligible for MHT-CET CAP (12th PCM {req.pcm_percent:.1f}% >= {min_pcm_cap:.0f}% threshold)."

    min_josaa_board = (
        josaa_rules["min_12th_board_percent_sc_st"]
        if cat_upper in ("SC", "ST")
        else josaa_rules["min_12th_board_percent_open"]
    )
    has_josaa_input = (req.jee_main_rank is not None and req.jee_main_rank > 0) or (
        req.jee_advanced_cleared and req.jee_advanced_rank is not None and req.jee_advanced_rank > 0
    )
    if not has_josaa_input:
        josaa_ok = False
        josaa_msg = "Provide JEE Main rank (for NIT/IIIT) or JEE Advanced rank (for IIT Bombay) to include JoSAA predictions."
    elif req.pcm_percent < min_josaa_board:
        josaa_ok = False
        josaa_msg = (
            f"Board percentage {req.pcm_percent:.1f}% is below the standard JoSAA {min_josaa_board:.0f}% criterion "
            f"(unless you fall in your board's Top 20 percentile)."
        )
    else:
        josaa_ok = True
        josaa_msg = f"Eligible for JoSAA evaluation (Board {req.pcm_percent:.1f}% >= {min_josaa_board:.0f}%)."

    return cap_ok, cap_msg, josaa_ok, josaa_msg


def _allowed_cap_categories(category: str) -> set[str]:
    cat = category.upper().strip()
    mapping = {
        "OPEN": {"OPEN"},
        "OBC": {"OBC", "OPEN"},
        "SC": {"SC", "OPEN"},
        "ST": {"ST", "OPEN"},
        "VJ": {"VJ", "OPEN"},
        "VJ/DT": {"VJ", "OPEN"},
        "NT1": {"NT1", "OPEN"},
        "NT-A": {"VJ", "OPEN"},
        "NT-B": {"NT1", "OPEN"},
        "NT2": {"NT2", "OPEN"},
        "NT-C": {"NT2", "OPEN"},
        "NT3": {"NT3", "OPEN"},
        "NT-D": {"NT3", "OPEN"},
        "SBC": {"SBC", "OPEN"},
        "SEBC": {"SEBC", "OPEN"},
        "EWS": {"EWS", "OPEN"},
        "TFWS": {"TFWS"},
    }
    return mapping.get(cat, {"OPEN"})


def _allowed_josaa_categories(category: str) -> set[str]:
    cat = category.upper().strip()
    if cat in ("OBC",):
        return {"OBC", "OPEN"}
    if cat in ("SC",):
        return {"SC", "OPEN"}
    if cat in ("ST",):
        return {"ST", "OPEN"}
    if cat in ("EWS",):
        return {"EWS", "OPEN"}
    return {"OPEN"}


def _weighted_two_year(latest_val: float, prev_val: Optional[float], w_latest: float, w_prev: float) -> float:
    if prev_val is None:
        return latest_val
    return w_latest * latest_val + w_prev * prev_val


def run_prediction(db: Session, req: PredictRequest) -> PredictResponse:
    rules = load_rules()
    cfg = load_pred_config()
    cap_ok, cap_msg, josaa_ok, josaa_msg = check_eligibility(req, rules)

    w_latest = cfg["cutoff_weighting"]["latest_year_weight"]
    w_prev = cfg["cutoff_weighting"]["previous_year_weight"]
    p_safe = cfg["percentile_margins"]["safe_min_diff"]
    p_target = cfg["percentile_margins"]["target_min_diff"]
    p_dream = cfg["percentile_margins"]["dream_min_diff"]

    r_safe = cfg["rank_margins"]["safe_max_ratio"]
    r_target = cfg["rank_margins"]["target_max_ratio"]
    r_dream = cfg["rank_margins"]["dream_max_ratio"]

    target_districts = expand_districts(req.districts)
    target_branches = {b.strip() for b in req.branch_groups if b.strip()}

    # Load colleges & placements upfront (fast in-memory join over ~391 colleges)
    col_stmt = select(College)
    if target_districts:
        col_stmt = col_stmt.where(College.district.in_(target_districts))
    if req.autonomous_only:
        col_stmt = col_stmt.where(College.autonomous.is_(True))
    if req.max_fees is not None:
        col_stmt = col_stmt.where((College.fees_per_year <= req.max_fees) | (College.fees_per_year.is_(None)))
    if req.hostel_required is True:
        col_stmt = col_stmt.where((College.hostel.is_(True)) | (College.hostel.is_(None)))

    colleges = {c.id: c for c in db.execute(col_stmt).scalars().all()}
    if not colleges:
        return PredictResponse(
            eligible_cap=cap_ok,
            cap_eligibility_reason=cap_msg,
            eligible_josaa=josaa_ok,
            josaa_eligibility_reason=josaa_msg,
            safe=[],
            target=[],
            dream=[],
            total_matched=0,
            applied_rules={"cap": rules["mht_cet_cap"], "margins": cfg["percentile_margins"]},
        )

    med_pkg_map: dict[int, float] = {}
    for pl in db.execute(select(Placement).where(Placement.college_id.in_(colleges.keys()))).scalars().all():
        if pl.median_package_lpa is not None:
            med_pkg_map[pl.college_id] = max(med_pkg_map.get(pl.college_id, 0.0), pl.median_package_lpa)

    br_stmt = select(Branch).where(Branch.college_id.in_(colleges.keys()))
    if target_branches:
        br_stmt = br_stmt.where(Branch.branch_group.in_(target_branches))
    branches = {b.id: b for b in db.execute(br_stmt).scalars().all()}

    # Filter out Female-only colleges/branches for Male applicants
    if req.gender.lower() == "male":
        branches = {bid: b for bid, b in branches.items() if "female" not in (b.gender_restriction or "").lower()}

    if not branches:
        return PredictResponse(
            eligible_cap=cap_ok,
            cap_eligibility_reason=cap_msg,
            eligible_josaa=josaa_ok,
            josaa_eligibility_reason=josaa_msg,
            safe=[],
            target=[],
            dream=[],
            total_matched=0,
            applied_rules={"cap": rules["mht_cet_cap"], "margins": cfg["percentile_margins"]},
        )

    # Fetch all final-round cutoffs for matching branches
    cutoff_rows = db.execute(
        select(Cutoff).where(
            Cutoff.branch_id.in_(branches.keys()),
            Cutoff.is_final_for_category.is_(True),
        )
    ).scalars().all()

    # Organize cutoffs by branch_id -> exam_type -> (seat_type, quota_scope) -> {year: Cutoff}
    by_branch: dict[int, dict[str, dict[tuple[str, str], dict[int, Cutoff]]]] = defaultdict(
        lambda: defaultdict(lambda: defaultdict(dict))
    )
    for row in cutoff_rows:
        by_branch[row.branch_id][row.exam_type][(row.seat_type, row.quota_scope)][row.year] = row

    allowed_cats = _allowed_cap_categories(req.category)
    allowed_genders = {"General", "Both"} if req.gender.lower() == "male" else {"General", "Female", "Both"}
    if req.home_university == "Home University":
        allowed_quotas = {"Home University", "State Level"}
    elif req.home_university == "Other than Home University":
        allowed_quotas = {"Other than Home University", "State Level"}
    else:
        allowed_quotas = set()  # Outside MH uses AI & JoSAA

    safe_list: list[PredictedOption] = []
    target_list: list[PredictedOption] = []
    dream_list: list[PredictedOption] = []

    for bid, br in branches.items():
        col = colleges[br.college_id]
        # Skip if fee budget strictly exceeded when fee is known
        if req.max_fees is not None and col.fees_per_year is not None and col.fees_per_year > req.max_fees:
            continue

        branch_exams = by_branch.get(bid, {})

        # 1. MHT-CET CAP Pathway (State / HU / OHU)
        if cap_ok and col.admission_portal == "MHT-CET CAP" and (req.mht_cet_percentile or 0) > 0 and allowed_quotas:
            cet_seats = branch_exams.get("MHT-CET", {})
            # Group eligible series by (category, gender), preferring latest year (e.g. 2026)
            # and seamlessly stitching pre-autonomy HU/OHU 2025 data when college became State-Level in 2026.
            eligible_series = []
            max_branch_year = 0
            for (seat_type, quota_scope), yr_dict in cet_seats.items():
                if quota_scope not in allowed_quotas:
                    continue
                sample_c = next(iter(yr_dict.values()))
                if sample_c.category not in allowed_cats or sample_c.gender not in allowed_genders:
                    continue
                yrs = sorted(yr_dict.keys(), reverse=True)
                y1 = yrs[0]
                if y1 < 2024:
                    continue
                c1 = yr_dict[y1]
                if c1.closing_percentile is None:
                    continue
                max_branch_year = max(max_branch_year, y1)
                eligible_series.append((sample_c.category, sample_c.gender, seat_type, quota_scope, y1, c1, yrs, yr_dict))

            # Keep only series matching the latest active year on this branch (e.g. 2026 GOBCS instead of stale 2025 GOBCH)
            active_series = [s for s in eligible_series if s[4] == max_branch_year]
            best_candidate = None
            for cat_s, gen_s, seat_type, quota_scope, y1, c1, yrs, yr_dict in active_series:
                y0 = yrs[1] if len(yrs) > 1 else None
                c0 = yr_dict[y0] if y0 is not None else None
                # If State Level seat has only 1 year (newly autonomous), look up prior year from same category+gender HU/OHU
                if c0 is None and quota_scope == "State Level":
                    preferred_prior_q = "Home University" if req.home_university == "Home University" else "Other than Home University"
                    for (st2, qs2), yd2 in cet_seats.items():
                        if qs2 == preferred_prior_q:
                            sc2 = next(iter(yd2.values()))
                            if sc2.category == cat_s and sc2.gender == gen_s:
                                prior_yrs = [yy for yy in sorted(yd2.keys(), reverse=True) if yy < y1 and yd2[yy].closing_percentile is not None]
                                if prior_yrs:
                                    y0 = prior_yrs[0]
                                    c0 = yd2[y0]
                                    break

                p1 = c1.closing_percentile
                p0 = c0.closing_percentile if (c0 and c0.closing_percentile is not None) else None
                exp = _weighted_two_year(p1, p0, w_latest, w_prev)

                # Build stitched trend dict for forecast
                stitched_yr_dict = dict(yr_dict)
                if quota_scope == "State Level":
                    preferred_prior_q = "Home University" if req.home_university == "Home University" else "Other than Home University"
                    for (st2, qs2), yd2 in cet_seats.items():
                        if qs2 == preferred_prior_q:
                            sc2 = next(iter(yd2.values()))
                            if sc2.category == cat_s and sc2.gender == gen_s:
                                for yy, crow in yd2.items():
                                    if yy not in stitched_yr_dict:
                                        stitched_yr_dict[yy] = crow

                if best_candidate is None or exp < best_candidate[0]:
                    best_candidate = (exp, seat_type, quota_scope, y1, c1, y0, c0, stitched_yr_dict)

            if best_candidate is not None:
                exp, seat_type, quota_scope, y1, c1, y0, c0, yr_dict = best_candidate
                diff = req.mht_cet_percentile - exp
                if diff >= p_dream:
                    bucket = "Safe" if diff >= p_safe else ("Target" if diff >= p_target else "Dream")
                    trend_pts = [(yr, row.closing_percentile) for yr, row in yr_dict.items() if row.closing_percentile is not None]
                    fc = linear_trend_forecast_percentile(trend_pts)
                    med = med_pkg_map.get(col.id)
                    why_parts = [f"Your {req.mht_cet_percentile:.1f}% CET is {diff:+.1f} pts vs expected {seat_type} ({exp:.1f}%)"]
                    if col.newly_autonomous:
                        why_parts.append(f"Newly Autonomous ({col.autonomous_since})")
                    elif col.autonomous:
                        why_parts.append("Autonomous")
                    if col.nirf_rank:
                        why_parts.append(f"NIRF #{col.nirf_rank}")
                    elif col.naac_grade:
                        why_parts.append(f"NAAC {col.naac_grade}")
                    if med:
                        why_parts.append(f"Median ₹{med:.1f} LPA")

                    opt = PredictedOption(
                        college_id=col.id,
                        dte_code=col.dte_code,
                        college_name=col.name,
                        short_name=col.short_name,
                        city=col.city,
                        district=col.district,
                        admission_portal=col.admission_portal,
                        status=col.status,
                        autonomous=col.autonomous,
                        newly_autonomous=col.newly_autonomous,
                        autonomous_since=col.autonomous_since,
                        naac_grade=col.naac_grade,
                        nirf_rank=col.nirf_rank,
                        nirf_band=col.nirf_band,
                        fees_per_year=col.fees_per_year,
                        fee_source=col.fee_source,
                        median_package_lpa=med,
                        logo_url=col.logo_url,
                        cover_image_url=col.cover_image_url,
                        momentum_tag=col.momentum_tag or "Stable",
                        momentum_reason=col.momentum_reason,
                        branch_id=br.id,
                        choice_code=br.choice_code,
                        branch_name=br.branch_name,
                        branch_group=br.branch_group,
                        intake=br.intake,
                        tfws_intake=br.tfws_intake,
                        exam_pathway="MHT-CET CAP",
                        seat_type_matched=seat_type,
                        quota_scope=quota_scope,
                        latest_year=y1,
                        latest_cutoff_percentile=round(c1.closing_percentile, 2),
                        latest_cutoff_rank=c1.closing_rank,
                        previous_year=y0,
                        previous_cutoff_percentile=round(c0.closing_percentile, 2) if (c0 and c0.closing_percentile is not None) else None,
                        previous_cutoff_rank=c0.closing_rank if c0 else None,
                        expected_cutoff_percentile=round(exp, 2),
                        forecast_next_percentile=fc.predicted_percentile if fc else None,
                        forecast_low=fc.low_percentile if fc else None,
                        forecast_high=fc.high_percentile if fc else None,
                        bucket=bucket,
                        margin_value=round(diff, 2),
                        margin_label=f"{diff:+.2f} %ile",
                        why_this_college=" · ".join(why_parts),
                        match_score=round((col.base_score or 50.0) + (0.25 * exp), 2),
                    )
                    if bucket == "Safe":
                        safe_list.append(opt)
                    elif bucket == "Target":
                        target_list.append(opt)
                    else:
                        dream_list.append(opt)

        # 2. JEE Main CAP All India (`AI`) Pathway
        if cap_ok and col.admission_portal == "MHT-CET CAP" and (req.jee_main_percentile or 0) > 0:
            ai_seats = branch_exams.get("JEE-Main-CAP", {})
            best_ai = None
            for (seat_type, quota_scope), yr_dict in ai_seats.items():
                yrs = sorted(yr_dict.keys(), reverse=True)
                y1 = yrs[0]
                if y1 < 2024:
                    continue
                c1 = yr_dict[y1]
                if c1.closing_percentile is None:
                    continue
                y0 = yrs[1] if len(yrs) > 1 else None
                c0 = yr_dict[y0] if y0 is not None else None
                p1 = c1.closing_percentile
                p0 = c0.closing_percentile if (c0 and c0.closing_percentile is not None) else None
                exp = _weighted_two_year(p1, p0, w_latest, w_prev)
                if best_ai is None or exp < best_ai[0]:
                    best_ai = (exp, seat_type, quota_scope, y1, c1, y0, c0, yr_dict)

            if best_ai is not None:
                exp, seat_type, quota_scope, y1, c1, y0, c0, yr_dict = best_ai
                diff = req.jee_main_percentile - exp
                if diff >= p_dream:
                    bucket = "Safe" if diff >= p_safe else ("Target" if diff >= p_target else "Dream")
                    trend_pts = [(yr, row.closing_percentile) for yr, row in yr_dict.items() if row.closing_percentile is not None]
                    fc = linear_trend_forecast_percentile(trend_pts)
                    med = med_pkg_map.get(col.id)
                    opt = PredictedOption(
                        college_id=col.id,
                        dte_code=col.dte_code,
                        college_name=col.name,
                        short_name=col.short_name,
                        city=col.city,
                        district=col.district,
                        admission_portal=col.admission_portal,
                        status=col.status,
                        autonomous=col.autonomous,
                        newly_autonomous=col.newly_autonomous,
                        autonomous_since=col.autonomous_since,
                        naac_grade=col.naac_grade,
                        nirf_rank=col.nirf_rank,
                        nirf_band=col.nirf_band,
                        fees_per_year=col.fees_per_year,
                        fee_source=col.fee_source,
                        median_package_lpa=med,
                        logo_url=col.logo_url,
                        cover_image_url=col.cover_image_url,
                        momentum_tag=col.momentum_tag or "Stable",
                        momentum_reason=col.momentum_reason,
                        branch_id=br.id,
                        choice_code=br.choice_code,
                        branch_name=br.branch_name,
                        branch_group=br.branch_group,
                        intake=br.intake,
                        tfws_intake=br.tfws_intake,
                        exam_pathway="JEE Main CAP (All India)",
                        seat_type_matched=seat_type,
                        quota_scope="All India",
                        latest_year=y1,
                        latest_cutoff_percentile=round(c1.closing_percentile, 2),
                        latest_cutoff_rank=c1.closing_rank,
                        previous_year=y0,
                        previous_cutoff_percentile=round(c0.closing_percentile, 2) if (c0 and c0.closing_percentile is not None) else None,
                        previous_cutoff_rank=c0.closing_rank if c0 else None,
                        expected_cutoff_percentile=round(exp, 2),
                        forecast_next_percentile=fc.predicted_percentile if fc else None,
                        forecast_low=fc.low_percentile if fc else None,
                        forecast_high=fc.high_percentile if fc else None,
                        bucket=bucket,
                        margin_value=round(diff, 2),
                        margin_label=f"{diff:+.2f} JEE %ile",
                        why_this_college=f"Your {req.jee_main_percentile:.1f}% JEE Main is {diff:+.1f} pts vs expected All India CAP ({exp:.1f}%)",
                        match_score=round((col.base_score or 50.0) + (0.25 * exp), 2),
                    )
                    if bucket == "Safe":
                        safe_list.append(opt)
                    elif bucket == "Target":
                        target_list.append(opt)
                    else:
                        dream_list.append(opt)

        # 3. JoSAA (IIT Bombay via JEE Advanced, VNIT Nagpur & IIIT Pune/Nagpur via JEE Main Rank)
        if josaa_ok and col.admission_portal == "JoSAA":
            josaa_cats = _allowed_josaa_categories(req.category)
            # JEE Main JoSAA
            if req.jee_main_rank and req.jee_main_rank > 0 and "JEE-Main-JoSAA" in branch_exams:
                j_seats = branch_exams["JEE-Main-JoSAA"]
                valid_j_quotas = {"All India", "Home State"} if req.home_university != "Outside Maharashtra" else {"All India", "Other State"}
                best_j = None
                for (seat_type, quota_scope), yr_dict in j_seats.items():
                    if quota_scope not in valid_j_quotas:
                        continue
                    sc = next(iter(yr_dict.values()))
                    if sc.category not in josaa_cats or sc.gender not in allowed_genders:
                        continue
                    yrs = sorted(yr_dict.keys(), reverse=True)
                    y1 = yrs[0]
                    c1 = yr_dict[y1]
                    if not c1.closing_rank:
                        continue
                    y0 = yrs[1] if len(yrs) > 1 else None
                    c0 = yr_dict[y0] if y0 is not None else None
                    exp_rk = int(round(_weighted_two_year(float(c1.closing_rank), float(c0.closing_rank) if (c0 and c0.closing_rank) else None, w_latest, w_prev)))
                    if best_j is None or exp_rk > best_j[0]:
                        best_j = (exp_rk, seat_type, quota_scope, y1, c1, y0, c0, yr_dict)
                if best_j is not None:
                    exp_rk, seat_type, quota_scope, y1, c1, y0, c0, yr_dict = best_j
                    ratio = req.jee_main_rank / max(1, exp_rk)
                    if ratio <= r_dream:
                        bucket = "Safe" if ratio <= r_safe else ("Target" if ratio <= r_target else "Dream")
                        fc = linear_trend_forecast_rank([(yr, row.closing_rank) for yr, row in yr_dict.items() if row.closing_rank])
                        med = med_pkg_map.get(col.id)
                        opt = PredictedOption(
                            college_id=col.id,
                            dte_code=col.dte_code,
                            college_name=col.name,
                            short_name=col.short_name,
                            city=col.city,
                            district=col.district,
                            admission_portal=col.admission_portal,
                            status=col.status,
                            autonomous=col.autonomous,
                            newly_autonomous=col.newly_autonomous,
                            autonomous_since=col.autonomous_since,
                            naac_grade=col.naac_grade,
                            nirf_rank=col.nirf_rank,
                            nirf_band=col.nirf_band,
                            fees_per_year=col.fees_per_year,
                            fee_source=col.fee_source,
                            median_package_lpa=med,
                            logo_url=col.logo_url,
                            cover_image_url=col.cover_image_url,
                            momentum_tag=col.momentum_tag or "Stable",
                            momentum_reason=col.momentum_reason,
                            branch_id=br.id,
                            choice_code=br.choice_code,
                            branch_name=br.branch_name,
                            branch_group=br.branch_group,
                            intake=br.intake,
                            tfws_intake=br.tfws_intake,
                            exam_pathway="JEE Main JoSAA",
                            seat_type_matched=seat_type,
                            quota_scope=quota_scope,
                            latest_year=y1,
                            latest_cutoff_rank=c1.closing_rank,
                            previous_year=y0,
                            previous_cutoff_rank=c0.closing_rank if c0 else None,
                            expected_cutoff_rank=exp_rk,
                            bucket=bucket,
                            margin_value=round(exp_rk - req.jee_main_rank, 1),
                            margin_label=f"AIR {req.jee_main_rank:,} vs CR {exp_rk:,}",
                            why_this_college=f"JoSAA {quota_scope} {seat_type} expected closing rank {exp_rk:,}" + (f" · NIRF #{col.nirf_rank}" if col.nirf_rank else ""),
                            match_score=round((col.base_score or 80.0) + 25.0, 2),
                        )
                        if bucket == "Safe":
                            safe_list.append(opt)
                        elif bucket == "Target":
                            target_list.append(opt)
                        else:
                            dream_list.append(opt)

            # JEE Advanced JoSAA (IIT Bombay)
            if req.jee_advanced_cleared and req.jee_advanced_rank and req.jee_advanced_rank > 0 and "JEE-Advanced-JoSAA" in branch_exams:
                j_seats = branch_exams["JEE-Advanced-JoSAA"]
                best_j = None
                for (seat_type, quota_scope), yr_dict in j_seats.items():
                    sc = next(iter(yr_dict.values()))
                    if sc.category not in josaa_cats or sc.gender not in allowed_genders:
                        continue
                    yrs = sorted(yr_dict.keys(), reverse=True)
                    y1 = yrs[0]
                    c1 = yr_dict[y1]
                    if not c1.closing_rank:
                        continue
                    y0 = yrs[1] if len(yrs) > 1 else None
                    c0 = yr_dict[y0] if y0 is not None else None
                    exp_rk = int(round(_weighted_two_year(float(c1.closing_rank), float(c0.closing_rank) if (c0 and c0.closing_rank) else None, w_latest, w_prev)))
                    if best_j is None or exp_rk > best_j[0]:
                        best_j = (exp_rk, seat_type, quota_scope, y1, c1, y0, c0, yr_dict)
                if best_j is not None:
                    exp_rk, seat_type, quota_scope, y1, c1, y0, c0, yr_dict = best_j
                    ratio = req.jee_advanced_rank / max(1, exp_rk)
                    if ratio <= r_dream:
                        bucket = "Safe" if ratio <= r_safe else ("Target" if ratio <= r_target else "Dream")
                        med = med_pkg_map.get(col.id)
                        opt = PredictedOption(
                            college_id=col.id,
                            dte_code=col.dte_code,
                            college_name=col.name,
                            short_name=col.short_name,
                            city=col.city,
                            district=col.district,
                            admission_portal=col.admission_portal,
                            status=col.status,
                            autonomous=col.autonomous,
                            newly_autonomous=col.newly_autonomous,
                            autonomous_since=col.autonomous_since,
                            naac_grade=col.naac_grade,
                            nirf_rank=col.nirf_rank,
                            nirf_band=col.nirf_band,
                            fees_per_year=col.fees_per_year,
                            fee_source=col.fee_source,
                            median_package_lpa=med,
                            logo_url=col.logo_url,
                            cover_image_url=col.cover_image_url,
                            momentum_tag=col.momentum_tag or "Stable",
                            momentum_reason=col.momentum_reason,
                            branch_id=br.id,
                            choice_code=br.choice_code,
                            branch_name=br.branch_name,
                            branch_group=br.branch_group,
                            intake=br.intake,
                            tfws_intake=br.tfws_intake,
                            exam_pathway="JEE Advanced JoSAA",
                            seat_type_matched=seat_type,
                            quota_scope=quota_scope,
                            latest_year=y1,
                            latest_cutoff_rank=c1.closing_rank,
                            previous_year=y0,
                            previous_cutoff_rank=c0.closing_rank if c0 else None,
                            expected_cutoff_rank=exp_rk,
                            bucket=bucket,
                            margin_value=round(exp_rk - req.jee_advanced_rank, 1),
                            margin_label=f"Adv AIR {req.jee_advanced_rank:,} vs CR {exp_rk:,}",
                            why_this_college=f"IIT Bombay {seat_type} expected closing rank {exp_rk:,} · NIRF #{col.nirf_rank or 3}",
                            match_score=round((col.base_score or 95.0) + 35.0, 2),
                        )
                        if bucket == "Safe":
                            safe_list.append(opt)
                        elif bucket == "Target":
                            target_list.append(opt)
                        else:
                            dream_list.append(opt)

    safe_list.sort(key=lambda x: (-x.match_score, -(x.expected_cutoff_percentile or 0)))
    target_list.sort(key=lambda x: (-x.match_score, -(x.expected_cutoff_percentile or 0)))
    dream_list.sort(key=lambda x: (-x.match_score, -(x.expected_cutoff_percentile or 0)))

    return PredictResponse(
        eligible_cap=cap_ok,
        cap_eligibility_reason=cap_msg,
        eligible_josaa=josaa_ok,
        josaa_eligibility_reason=josaa_msg,
        used_sample_data=False,
        safe=safe_list,
        target=target_list,
        dream=dream_list,
        total_matched=len(safe_list) + len(target_list) + len(dream_list),
        applied_rules={
            "source": rules["source"],
            "cap_cutoff_formula": f"{int(w_latest*100)}% latest year + {int(w_prev*100)}% previous year",
            "percentile_margins": cfg["percentile_margins"],
            "rank_margins": cfg["rank_margins"],
        },
    )
