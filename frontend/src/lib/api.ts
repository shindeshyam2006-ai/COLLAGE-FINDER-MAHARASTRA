import type { CollegeProfile, CollegeSummary, InsightItem, MetaResponse, PredictResponse } from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });
  if (!res.ok) {
    const msg = await res.text().catch(() => "Request failed");
    throw new Error(msg || `HTTP ${res.status}`);
  }
  return res.json();
}

export const api = {
  getMeta: () => fetchJson<MetaResponse>("/api/meta"),
  predict: (payload: Record<string, unknown>) =>
    fetchJson<PredictResponse>("/api/predict", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getColleges: (params: Record<string, string | number | boolean | undefined>) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "" && v !== null) qs.set(k, String(v));
    });
    return fetchJson<CollegeSummary[]>(`/api/colleges?${qs.toString()}`);
  },
  getCollege: (idOrCode: string) => fetchJson<CollegeProfile>(`/api/colleges/${encodeURIComponent(idOrCode)}`),
  getRankings: (params: Record<string, string | number | boolean | undefined>) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "" && v !== null) qs.set(k, String(v));
    });
    return fetchJson<CollegeSummary[]>(`/api/rankings?${qs.toString()}`);
  },
  compare: (ids: string[]) => fetchJson<CollegeProfile[]>(`/api/compare?ids=${encodeURIComponent(ids.join(","))}`),
  getInsights: (params?: { insight_type?: string; district?: string }) => {
    const qs = new URLSearchParams();
    if (params?.insight_type) qs.set("insight_type", params.insight_type);
    if (params?.district) qs.set("district", params.district);
    return fetchJson<InsightItem[]>(`/api/insights?${qs.toString()}`);
  },
  getAdvisor: (payload: Record<string, unknown>) =>
    fetchJson<{ source: string; advice: string }>("/api/advisor", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getNews: () =>
    fetchJson<{
      source: string;
      articles: { title: string; description: string; url: string; published_at: string; source_name: string }[];
    }>("/api/news"),
  getWeather: (city: string) =>
    fetchJson<{ available: boolean; city?: string; temp_c?: number; humidity?: number; condition?: string; description?: string }>(
      `/api/weather/${encodeURIComponent(city)}`
    ),
};
