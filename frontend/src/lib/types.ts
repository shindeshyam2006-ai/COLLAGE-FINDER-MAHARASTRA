export interface PredictedOption {
  college_id: number;
  dte_code: string;
  college_name: string;
  short_name?: string | null;
  city?: string | null;
  district?: string | null;
  admission_portal: string;
  status?: string | null;
  autonomous: boolean;
  newly_autonomous: boolean;
  autonomous_since?: number | null;
  naac_grade?: string | null;
  nirf_rank?: number | null;
  nirf_band?: string | null;
  fees_per_year?: number | null;
  fee_source?: string | null;
  median_package_lpa?: number | null;
  logo_url?: string | null;
  cover_image_url?: string | null;
  momentum_tag: string;
  momentum_reason?: string | null;
  branch_id: number;
  choice_code: string;
  branch_name: string;
  branch_group: string;
  intake?: number | null;
  tfws_intake?: number | null;
  exam_pathway: string;
  seat_type_matched: string;
  quota_scope: string;
  latest_year: number;
  latest_cutoff_percentile?: number | null;
  latest_cutoff_rank?: number | null;
  previous_year?: number | null;
  previous_cutoff_percentile?: number | null;
  previous_cutoff_rank?: number | null;
  expected_cutoff_percentile?: number | null;
  expected_cutoff_rank?: number | null;
  forecast_next_percentile?: number | null;
  forecast_low?: number | null;
  forecast_high?: number | null;
  bucket: "Safe" | "Target" | "Dream";
  margin_value: number;
  margin_label: string;
  why_this_college: string;
  match_score: number;
}

export interface PredictResponse {
  eligible_cap: boolean;
  cap_eligibility_reason: string;
  eligible_josaa: boolean;
  josaa_eligibility_reason: string;
  used_sample_data: boolean;
  safe: PredictedOption[];
  target: PredictedOption[];
  dream: PredictedOption[];
  total_matched: number;
  applied_rules: Record<string, unknown>;
}

export interface CollegeSummary {
  id: number;
  dte_code: string;
  admission_portal: string;
  name: string;
  short_name?: string | null;
  city?: string | null;
  district?: string | null;
  region?: string | null;
  university?: string | null;
  status?: string | null;
  autonomous: boolean;
  autonomous_since?: number | null;
  newly_autonomous: boolean;
  is_new_2026: boolean;
  minority_status?: string | null;
  established_year?: number | null;
  naac_grade?: string | null;
  nirf_rank?: number | null;
  nirf_band?: string | null;
  nirf_year?: number | null;
  fees_per_year?: number | null;
  fee_source?: string | null;
  total_intake?: number | null;
  median_package_lpa?: number | null;
  placement_source?: string | null;
  website_url?: string | null;
  maps_url?: string | null;
  cover_image_url?: string | null;
  momentum_tag: string;
  momentum_reason?: string | null;
  cutoff_delta_2y?: number | null;
  base_score?: number | null;
  custom_score?: number | null;
  branch_count: number;
  top_open_cutoff?: number | null;
}

export interface TrendPoint {
  year: number;
  closing_percentile?: number | null;
  closing_rank?: number | null;
  opening_rank?: number | null;
  cap_round?: number | null;
  seat_type: string;
  exam_type: string;
  source: string;
}

export interface BranchForecast {
  method: string;
  next_year: number;
  predicted_percentile?: number | null;
  low_percentile?: number | null;
  high_percentile?: number | null;
  predicted_rank?: number | null;
  low_rank?: number | null;
  high_rank?: number | null;
  disclaimer: string;
}

export interface BranchDetail {
  id: number;
  choice_code: string;
  branch_name: string;
  branch_group: string;
  intake?: number | null;
  tfws_intake?: number | null;
  nba_accredited: boolean;
  gender_restriction?: string | null;
  latest_open_percentile?: number | null;
  prev_open_percentile?: number | null;
  latest_obc_percentile?: number | null;
  latest_ai_percentile?: number | null;
  latest_josaa_open_cr?: number | null;
  trend_points: TrendPoint[];
  forecast?: BranchForecast | null;
}

export interface PlacementRecord {
  year: number;
  intake_count?: number | null;
  graduated_count?: number | null;
  students_placed?: number | null;
  placement_rate_pct?: number | null;
  highest_package_lpa?: number | null;
  average_package_lpa?: number | null;
  median_package_lpa?: number | null;
  top_recruiters?: string | null;
  source: string;
}

export interface InsightItem {
  id: number;
  college_id?: number | null;
  dte_code?: string | null;
  college_name?: string | null;
  district?: string | null;
  insight_type: string;
  title: string;
  description: string;
  metric_value?: number | null;
  year: number;
  source: string;
}

export interface CollegeProfile {
  college: CollegeSummary;
  address?: string | null;
  tuition_fee?: number | null;
  development_fee?: number | null;
  admission_url?: string | null;
  cetcell_url?: string | null;
  hostel?: boolean | null;
  description?: string | null;
  lat?: number | null;
  lon?: number | null;
  data_source: string;
  data_year: number;
  branches: BranchDetail[];
  placements: PlacementRecord[];
  insights: InsightItem[];
}

export interface MetaResponse {
  stats: {
    total_colleges: number;
    total_branches: number;
    total_cutoffs: number;
    newly_autonomous_colleges: number;
    years_covered: number[];
    used_sample_data: boolean;
  };
  districts: { name: string; count: number }[];
  city_shortcuts: string[];
  branch_groups: { name: string; count: number }[];
  categories: { code: string; label: string }[];
}
