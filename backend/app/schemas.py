from typing import Optional
from pydantic import BaseModel, Field


class PredictRequest(BaseModel):
    pcm_percent: float = Field(..., ge=0, le=100)
    mht_cet_percentile: Optional[float] = Field(None, ge=0, le=100)
    jee_main_percentile: Optional[float] = Field(None, ge=0, le=100)
    jee_main_rank: Optional[int] = Field(None, ge=1)
    jee_advanced_cleared: bool = False
    jee_advanced_rank: Optional[int] = Field(None, ge=1)
    category: str = Field("OPEN")
    gender: str = Field("Male")
    home_university: str = Field("Home University")  # Home University | Other than Home University | Outside Maharashtra
    districts: list[str] = Field(default_factory=list)
    branch_groups: list[str] = Field(default_factory=list)
    max_fees: Optional[int] = Field(None, ge=0)
    hostel_required: Optional[bool] = None
    autonomous_only: bool = False


class PredictedOption(BaseModel):
    college_id: int
    dte_code: str
    college_name: str
    short_name: Optional[str] = None
    city: Optional[str] = None
    district: Optional[str] = None
    admission_portal: str
    status: Optional[str] = None
    autonomous: bool
    newly_autonomous: bool
    autonomous_since: Optional[int] = None
    naac_grade: Optional[str] = None
    nirf_rank: Optional[int] = None
    nirf_band: Optional[str] = None
    fees_per_year: Optional[int] = None
    fee_source: Optional[str] = None
    median_package_lpa: Optional[float] = None
    logo_url: Optional[str] = None
    cover_image_url: Optional[str] = None
    momentum_tag: str
    momentum_reason: Optional[str] = None

    branch_id: int
    choice_code: str
    branch_name: str
    branch_group: str
    intake: Optional[int] = None
    tfws_intake: Optional[int] = None

    exam_pathway: str
    seat_type_matched: str
    quota_scope: str

    latest_year: int
    latest_cutoff_percentile: Optional[float] = None
    latest_cutoff_rank: Optional[int] = None
    previous_year: Optional[int] = None
    previous_cutoff_percentile: Optional[float] = None
    previous_cutoff_rank: Optional[int] = None

    expected_cutoff_percentile: Optional[float] = None
    expected_cutoff_rank: Optional[int] = None
    forecast_next_percentile: Optional[float] = None
    forecast_low: Optional[float] = None
    forecast_high: Optional[float] = None

    bucket: str  # Safe | Target | Dream
    margin_value: float
    margin_label: str
    why_this_college: str
    match_score: float


class PredictResponse(BaseModel):
    eligible_cap: bool
    cap_eligibility_reason: str
    eligible_josaa: bool
    josaa_eligibility_reason: str
    used_sample_data: bool = False
    safe: list[PredictedOption]
    target: list[PredictedOption]
    dream: list[PredictedOption]
    total_matched: int
    applied_rules: dict


class CollegeSummary(BaseModel):
    id: int
    dte_code: str
    admission_portal: str
    name: str
    short_name: Optional[str] = None
    city: Optional[str] = None
    district: Optional[str] = None
    region: Optional[str] = None
    university: Optional[str] = None
    status: Optional[str] = None
    autonomous: bool
    autonomous_since: Optional[int] = None
    newly_autonomous: bool
    is_new_2026: bool
    minority_status: Optional[str] = None
    established_year: Optional[int] = None
    naac_grade: Optional[str] = None
    nirf_rank: Optional[int] = None
    nirf_band: Optional[str] = None
    nirf_year: Optional[int] = None
    fees_per_year: Optional[int] = None
    fee_source: Optional[str] = None
    total_intake: Optional[int] = None
    median_package_lpa: Optional[float] = None
    placement_source: Optional[str] = None
    website_url: Optional[str] = None
    maps_url: Optional[str] = None
    cover_image_url: Optional[str] = None
    momentum_tag: str
    momentum_reason: Optional[str] = None
    cutoff_delta_2y: Optional[float] = None
    base_score: Optional[float] = None
    custom_score: Optional[float] = None
    branch_count: int = 0
    top_open_cutoff: Optional[float] = None


class TrendPoint(BaseModel):
    year: int
    closing_percentile: Optional[float] = None
    closing_rank: Optional[int] = None
    opening_rank: Optional[int] = None
    cap_round: Optional[int] = None
    seat_type: str
    exam_type: str
    source: str


class BranchForecast(BaseModel):
    method: str
    next_year: int
    predicted_percentile: Optional[float] = None
    low_percentile: Optional[float] = None
    high_percentile: Optional[float] = None
    predicted_rank: Optional[int] = None
    low_rank: Optional[int] = None
    high_rank: Optional[int] = None
    disclaimer: str = "Statistical trend estimate only, not a guarantee."


class BranchDetail(BaseModel):
    id: int
    choice_code: str
    branch_name: str
    branch_group: str
    intake: Optional[int] = None
    tfws_intake: Optional[int] = None
    nba_accredited: bool
    gender_restriction: Optional[str] = None
    latest_open_percentile: Optional[float] = None
    prev_open_percentile: Optional[float] = None
    latest_obc_percentile: Optional[float] = None
    latest_ai_percentile: Optional[float] = None
    latest_josaa_open_cr: Optional[int] = None
    trend_points: list[TrendPoint] = Field(default_factory=list)
    forecast: Optional[BranchForecast] = None


class PlacementRecord(BaseModel):
    year: int
    intake_count: Optional[int] = None
    graduated_count: Optional[int] = None
    students_placed: Optional[int] = None
    placement_rate_pct: Optional[float] = None
    highest_package_lpa: Optional[float] = None
    average_package_lpa: Optional[float] = None
    median_package_lpa: Optional[float] = None
    top_recruiters: Optional[str] = None
    source: str


class InsightItem(BaseModel):
    id: int
    college_id: Optional[int] = None
    dte_code: Optional[str] = None
    college_name: Optional[str] = None
    district: Optional[str] = None
    insight_type: str
    title: str
    description: str
    metric_value: Optional[float] = None
    year: int
    source: str


class CollegeProfile(BaseModel):
    college: CollegeSummary
    address: Optional[str] = None
    tuition_fee: Optional[int] = None
    development_fee: Optional[int] = None
    admission_url: Optional[str] = None
    cetcell_url: Optional[str] = None
    hostel: Optional[bool] = None
    description: Optional[str] = None
    lat: Optional[float] = None
    lon: Optional[float] = None
    data_source: str
    data_year: int
    branches: list[BranchDetail]
    placements: list[PlacementRecord]
    insights: list[InsightItem]
