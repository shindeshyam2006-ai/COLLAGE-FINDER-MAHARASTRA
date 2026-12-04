import sys
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.main import app
from app.schemas import PredictRequest
from app.services.analytics import linear_trend_forecast_percentile
from app.services.predictor import check_eligibility, load_rules, _weighted_two_year

client = TestClient(app)


def test_weighted_two_year_formula():
    assert round(_weighted_two_year(90.0, 80.0, 0.60, 0.40), 2) == 86.0
    assert _weighted_two_year(90.0, None, 0.60, 0.40) == 90.0


def test_eligibility_rules_from_brochure():
    rules = load_rules()
    # Open needs 45%
    ok_open, _, _, _ = check_eligibility(
        PredictRequest(pcm_percent=44.5, mht_cet_percentile=85.0, category="OPEN", gender="Male"),
        rules,
    )
    assert ok_open is False

    # OBC Maharashtra eligible at 40%+
    ok_obc, _, _, _ = check_eligibility(
        PredictRequest(pcm_percent=42.0, mht_cet_percentile=80.0, category="OBC", gender="Male", home_university="Home University"),
        rules,
    )
    assert ok_obc is True

    # Zero CET/JEE ineligible
    ok_zero, _, _, _ = check_eligibility(
        PredictRequest(pcm_percent=75.0, mht_cet_percentile=0.0, category="OPEN", gender="Male"),
        rules,
    )
    assert ok_zero is False

    # JoSAA requires 75% Open / 65% SC-ST
    _, _, josaa_low, _ = check_eligibility(
        PredictRequest(pcm_percent=72.0, mht_cet_percentile=95.0, jee_main_rank=12000, category="OPEN", gender="Male"),
        rules,
    )
    assert josaa_low is False
    _, _, josaa_sc, _ = check_eligibility(
        PredictRequest(pcm_percent=66.0, mht_cet_percentile=80.0, jee_main_rank=45000, category="SC", gender="Male"),
        rules,
    )
    assert josaa_sc is True


def test_linear_forecast_bounds():
    fc = linear_trend_forecast_percentile([(2022, 92.0), (2023, 94.0), (2024, 95.5), (2025, 96.5), (2026, 97.5)])
    assert fc is not None
    assert 90.0 <= fc.predicted_percentile <= 99.99
    assert fc.low_percentile < fc.predicted_percentile < fc.high_percentile

    fc_single = linear_trend_forecast_percentile([(2026, 85.0)])
    assert fc_single is not None
    assert fc_single.predicted_percentile == 85.0


def test_health_and_meta_endpoints():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    m = client.get("/api/meta")
    assert m.status_code == 200
    data = m.json()
    assert data["stats"]["total_colleges"] >= 385
    assert data["stats"]["total_cutoffs"] >= 300000
    assert data["stats"]["used_sample_data"] is False


def test_predict_obc_male_80_pune():
    payload = {
        "pcm_percent": 72.0,
        "mht_cet_percentile": 80.0,
        "category": "OBC",
        "gender": "Male",
        "home_university": "Home University",
        "districts": ["Pune"],
    }
    r = client.post("/api/predict", json=payload)
    assert r.status_code == 200
    data = r.json()
    assert data["eligible_cap"] is True
    assert data["total_matched"] > 20
    assert len(data["safe"]) > 0
    assert len(data["target"]) > 0
    assert len(data["dream"]) > 0

    # Verify Safe/Target/Dream margin invariants and no Female-only colleges for Male applicant
    for item in data["safe"]:
        assert item["margin_value"] >= 3.0
        assert "cummins" not in item["college_name"].lower()
        assert "women" not in item["college_name"].lower()
    for item in data["target"]:
        assert -3.0 <= item["margin_value"] < 3.0
    for item in data["dream"]:
        assert -8.0 <= item["margin_value"] < -3.0


def test_predict_jee_main_and_advanced_josaa():
    payload = {
        "pcm_percent": 88.0,
        "mht_cet_percentile": 98.5,
        "jee_main_percentile": 98.0,
        "jee_main_rank": 20000,
        "jee_advanced_cleared": True,
        "jee_advanced_rank": 2500,
        "category": "OPEN",
        "gender": "Male",
        "home_university": "Home University",
    }
    r = client.post("/api/predict", json=payload)
    assert r.status_code == 200
    data = r.json()
    assert data["eligible_josaa"] is True
    all_items = data["safe"] + data["target"] + data["dream"]
    pathways = {i["exam_pathway"] for i in all_items}
    assert "MHT-CET CAP" in pathways
    assert "JEE Main CAP (All India)" in pathways
    assert "JEE Advanced JoSAA" in pathways


def test_college_profile_rankings_compare_insights():
    prof = client.get("/api/colleges/16006")
    assert prof.status_code == 200
    pdata = prof.json()
    assert "COEP" in pdata["college"]["name"]
    assert len(pdata["branches"]) >= 8
    assert any(len(b["trend_points"]) >= 4 for b in pdata["branches"])
    assert len(pdata["placements"]) >= 1

    rnk = client.get("/api/rankings?district=Pune&limit=10")
    assert rnk.status_code == 200
    assert len(rnk.json()) == 10

    cmp = client.get("/api/compare?ids=16006,06271,03012")
    assert cmp.status_code == 200
    assert len(cmp.json()) == 3

    ins = client.get("/api/insights")
    assert ins.status_code == 200
    assert len(ins.json()) > 20
