"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  ArrowLeft,
  Bookmark,
  Building2,
  CloudSun,
  ExternalLink,
  GitCompare,
  Globe,
  MapPin,
  ShieldCheck,
  Sparkles,
  TrendingDown,
  TrendingUp,
} from "lucide-react";
import { api } from "@/lib/api";
import { useApp } from "@/components/AppContext";
import { CollegeAvatar } from "@/components/CollegeAvatar";
import { CutoffTrendChart } from "@/components/CutoffTrendChart";
import { getCompareIds, getShortlist, toggleCompareId, toggleShortlist } from "@/lib/storage";
import type { CollegeProfile } from "@/lib/types";

export default function CollegeProfilePage() {
  const { id } = useParams<{ id: string }>();
  const { t } = useApp();
  const [profile, setProfile] = useState<CollegeProfile | null>(null);
  const [selectedBranchIdx, setSelectedBranchIdx] = useState(0);
  const [weather, setWeather] = useState<{ available: boolean; temp_c?: number; description?: string; city?: string } | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isSaved, setIsSaved] = useState(false);
  const [isCompared, setIsCompared] = useState(false);

  useEffect(() => {
    if (!id) return;
    setLoading(true);
    api
      .getCollege(id)
      .then((data) => {
        setProfile(data);
        setSelectedBranchIdx(0);
        if (data.college.city || data.college.district) {
          api.getWeather(data.college.city || data.college.district || "Pune").then(setWeather).catch(() => {});
        }
        const sync = () => {
          setIsSaved(getShortlist().some((x) => x.dte_code === data.college.dte_code));
          setIsCompared(getCompareIds().includes(data.college.dte_code));
        };
        sync();
        window.addEventListener("maha-storage-change", sync);
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load college"))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) {
    return (
      <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
        <div className="h-44 animate-pulse rounded-2xl border border-slate-200 bg-white" />
      </div>
    );
  }

  if (error || !profile) {
    return (
      <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-6 text-sm text-rose-800">
          {error || "College not found."}
        </div>
        <Link href="/colleges" className="mt-4 inline-flex items-center gap-1 text-sm font-semibold text-[#1e3a8a]">
          <ArrowLeft className="h-4 w-4" /> Back to Colleges
        </Link>
      </div>
    );
  }

  const col = profile.college;
  const activeBranch = profile.branches[selectedBranchIdx] || profile.branches[0];

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <Link href="/colleges" className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 hover:text-[#c2410c]">
        <ArrowLeft className="h-3.5 w-3.5" /> Back to Directory
      </Link>

      {/* Header Card */}
      <section className="mt-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
        <div className="flex flex-col gap-5 sm:flex-row sm:items-start sm:justify-between">
          <div className="flex items-start gap-4">
            <CollegeAvatar name={col.name} dteCode={col.dte_code} imageUrl={col.cover_image_url} size="lg" />
            <div>
              <div className="flex flex-wrap items-center gap-2 text-xs font-semibold">
                <span className="rounded-md bg-slate-100 px-2 py-0.5 text-slate-700 tabular-nums">
                  {col.admission_portal} · {col.dte_code}
                </span>
                {col.newly_autonomous ? (
                  <span className="rounded-md bg-orange-50 px-2 py-0.5 text-[#c2410c]">
                    Newly Autonomous (since {col.autonomous_since})
                  </span>
                ) : col.autonomous ? (
                  <span className="rounded-md bg-indigo-50 px-2 py-0.5 text-[#1e3a8a]">Autonomous</span>
                ) : (
                  <span className="rounded-md bg-slate-100 px-2 py-0.5 text-slate-600">Non-Autonomous</span>
                )}
                {col.momentum_tag === "Rising" && (
                  <span className="inline-flex items-center gap-1 rounded-md bg-orange-50 px-2 py-0.5 text-[#c2410c]">
                    <TrendingUp className="h-3.5 w-3.5" /> Rising Cutoffs
                  </span>
                )}
                {col.momentum_tag === "Falling" && (
                  <span className="inline-flex items-center gap-1 rounded-md bg-sky-50 px-2 py-0.5 text-sky-800">
                    <TrendingDown className="h-3.5 w-3.5" /> Easing Cutoffs
                  </span>
                )}
              </div>

              <h1 className="mt-2 text-xl font-extrabold text-slate-900 sm:text-2xl">{col.name}</h1>
              <p className="mt-1 text-sm text-slate-600">
                {profile.address || `${col.city}, ${col.district}`} · {col.university || "Maharashtra"}
              </p>
              <div className="mt-2 flex flex-wrap gap-3 text-xs text-slate-500">
                <span>Status: {col.status}</span>
                {col.minority_status && col.minority_status !== "Non-Minority" && (
                  <span className="font-semibold text-amber-800">{col.minority_status}</span>
                )}
                {col.established_year && <span>Est. {col.established_year}</span>}
                {weather?.available && (
                  <span className="inline-flex items-center gap-1 text-slate-600">
                    <CloudSun className="h-3.5 w-3.5 text-amber-600" />
                    {weather.city}: {weather.temp_c}°C, {weather.description}
                  </span>
                )}
              </div>
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => toggleCompareId(col.dte_code)}
              className={`inline-flex items-center gap-1.5 rounded-xl border px-3.5 py-2 text-xs font-semibold ${
                isCompared ? "border-indigo-300 bg-indigo-50 text-[#1e3a8a]" : "border-slate-300 text-slate-700 hover:bg-slate-50"
              }`}
            >
              <GitCompare className="h-3.5 w-3.5" />
              {isCompared ? "In Compare" : t.addCompare}
            </button>
            <button
              type="button"
              onClick={() =>
                toggleShortlist({
                  college_id: col.id,
                  dte_code: col.dte_code,
                  college_name: col.name,
                  city: col.city,
                  district: col.district,
                  fees_per_year: col.fees_per_year,
                  median_package_lpa: col.median_package_lpa,
                  autonomous: col.autonomous,
                })
              }
              className={`inline-flex items-center gap-1.5 rounded-xl border px-3.5 py-2 text-xs font-semibold ${
                isSaved ? "border-orange-300 bg-orange-50 text-[#c2410c]" : "border-slate-300 text-slate-700 hover:bg-slate-50"
              }`}
            >
              <Bookmark className="h-3.5 w-3.5" />
              {isSaved ? t.shortlistedBtn : t.shortlistBtn}
            </button>
          </div>
        </div>

        {/* Official External Links */}
        <div className="mt-5 flex flex-wrap gap-2.5 border-t border-slate-100 pt-4 text-xs font-semibold">
          {col.website_url && (
            <a
              href={col.website_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-slate-800 hover:border-[#c2410c] hover:text-[#c2410c]"
            >
              <Globe className="h-3.5 w-3.5" /> Official Website <ExternalLink className="h-3 w-3" />
            </a>
          )}
          {profile.admission_url && (
            <a
              href={profile.admission_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-slate-800 hover:border-[#1e3a8a] hover:text-[#1e3a8a]"
            >
              <ShieldCheck className="h-3.5 w-3.5" /> Official CAP / JoSAA Record <ExternalLink className="h-3 w-3" />
            </a>
          )}
          {col.maps_url && (
            <a
              href={col.maps_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-slate-800 hover:border-emerald-700 hover:text-emerald-700"
            >
              <MapPin className="h-3.5 w-3.5" /> Google Maps <ExternalLink className="h-3 w-3" />
            </a>
          )}
        </div>

        {profile.description && (
          <p className="mt-4 text-sm leading-relaxed text-slate-600">{profile.description}</p>
        )}
      </section>

      {/* Metrics Summary */}
      <section className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="text-xs text-slate-500">Approved Annual Fee</div>
          <div className="mt-1 text-lg font-extrabold text-slate-900 tabular-nums">
            {col.fees_per_year ? `₹${col.fees_per_year.toLocaleString("en-IN")}` : t.notAvailable}
          </div>
          <div className="mt-0.5 text-[11px] text-slate-500 line-clamp-2">{col.fee_source || "Fee disclosure not listed"}</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="text-xs text-slate-500">NIRF Median Package</div>
          <div className="mt-1 text-lg font-extrabold text-emerald-700 tabular-nums">
            {col.median_package_lpa ? `₹${col.median_package_lpa} LPA` : t.notAvailable}
          </div>
          <div className="mt-0.5 text-[11px] text-slate-500 line-clamp-2">{col.placement_source || "Official NIRF UG 4-yr median"}</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="text-xs text-slate-500">NIRF &amp; NAAC</div>
          <div className="mt-1 text-lg font-extrabold text-[#1e3a8a]">
            {col.nirf_rank ? `NIRF #${col.nirf_rank}` : col.nirf_band ? `NIRF ${col.nirf_band}` : col.naac_grade ? `NAAC ${col.naac_grade}` : t.notAvailable}
          </div>
          <div className="mt-0.5 text-[11px] text-slate-500">
            {col.naac_grade ? `NAAC Grade ${col.naac_grade}` : "NAAC status not listed"}
          </div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="text-xs text-slate-500">Intake &amp; Campus Hostel</div>
          <div className="mt-1 text-lg font-extrabold text-slate-900 tabular-nums">
            {col.total_intake ? `${col.total_intake} seats` : `${profile.branches.length} branches`}
          </div>
          <div className="mt-0.5 text-[11px] text-slate-500">
            Hostel: {profile.hostel === true ? "Campus Hostel Available" : t.notAvailable}
          </div>
        </div>
      </section>

      {/* Momentum & Hidden Factor Insights */}
      {(col.momentum_reason || profile.insights.length > 0) && (
        <section className="mt-6 rounded-2xl border border-orange-200 bg-orange-50/50 p-5">
          <div className="flex items-center gap-2 text-sm font-bold text-[#c2410c]">
            <Sparkles className="h-4 w-4" />
            Hidden-Factor Insights &amp; Cutoff Momentum ({col.momentum_tag})
          </div>
          {col.momentum_reason && <p className="mt-1 text-sm text-slate-800">{col.momentum_reason}</p>}
          {profile.insights.length > 0 && (
            <div className="mt-3 space-y-2">
              {profile.insights.map((ins) => (
                <div key={ins.id} className="rounded-lg border border-orange-200/70 bg-white p-3 text-xs">
                  <div className="font-bold text-slate-900">{ins.title}</div>
                  <div className="mt-0.5 text-slate-600">{ins.description}</div>
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      {/* 5-Year Cutoff Trend Chart + Branch Selector */}
      <section className="mt-8 rounded-2xl border border-slate-200 bg-white p-5 sm:p-6">
        <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
          <div>
            <h2 className="text-lg font-bold text-slate-900">5-Year Cutoff Trend &amp; Next-Year Forecast</h2>
            <p className="text-xs text-slate-500">
              Historical closing cutoffs (2022–2026) and explainable linear trend estimate for 2027.
            </p>
          </div>
          {profile.branches.length > 0 && (
            <select
              value={selectedBranchIdx}
              onChange={(e) => setSelectedBranchIdx(Number(e.target.value))}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-800"
            >
              {profile.branches.map((br, idx) => (
                <option key={br.id} value={idx}>
                  {br.branch_name}
                </option>
              ))}
            </select>
          )}
        </div>
        <div className="mt-5">
          {activeBranch ? (
            <CutoffTrendChart
              points={activeBranch.trend_points}
              forecast={activeBranch.forecast}
              branchName={activeBranch.branch_name}
            />
          ) : (
            <div className="text-sm text-slate-500">No branch trend data available.</div>
          )}
        </div>
      </section>

      {/* Branch-wise Table */}
      <section className="mt-8 rounded-2xl border border-slate-200 bg-white p-5 sm:p-6">
        <h2 className="text-lg font-bold text-slate-900">Branch-Wise Intake &amp; Latest Cutoffs</h2>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th className="py-2.5 pr-3 font-semibold">Choice Code</th>
                <th className="py-2.5 pr-3 font-semibold">Branch</th>
                <th className="py-2.5 pr-3 font-semibold">Intake</th>
                <th className="py-2.5 pr-3 font-semibold">Latest Open</th>
                <th className="py-2.5 pr-3 font-semibold">Prev Open</th>
                <th className="py-2.5 pr-3 font-semibold">Latest OBC</th>
                <th className="py-2.5 font-semibold">All India (JEE)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {profile.branches.map((br, idx) => (
                <tr
                  key={br.id}
                  onClick={() => setSelectedBranchIdx(idx)}
                  className={`cursor-pointer transition hover:bg-slate-50 ${
                    idx === selectedBranchIdx ? "bg-orange-50/40" : ""
                  }`}
                >
                  <td className="py-2.5 pr-3 font-mono text-[11px] text-slate-500">{br.choice_code}</td>
                  <td className="py-2.5 pr-3 font-semibold text-slate-900">{br.branch_name}</td>
                  <td className="py-2.5 pr-3 tabular-nums text-slate-700">
                    {br.intake || t.notAvailable}
                    {br.tfws_intake ? ` (+${br.tfws_intake}T)` : ""}
                  </td>
                  <td className="py-2.5 pr-3 font-bold text-slate-900 tabular-nums">
                    {br.latest_open_percentile
                      ? `${br.latest_open_percentile}%`
                      : br.latest_josaa_open_cr
                      ? `CR #${br.latest_josaa_open_cr.toLocaleString()}`
                      : "N/A"}
                  </td>
                  <td className="py-2.5 pr-3 tabular-nums text-slate-600">
                    {br.prev_open_percentile ? `${br.prev_open_percentile}%` : "N/A"}
                  </td>
                  <td className="py-2.5 pr-3 tabular-nums text-slate-700">
                    {br.latest_obc_percentile ? `${br.latest_obc_percentile}%` : "N/A"}
                  </td>
                  <td className="py-2.5 tabular-nums text-slate-700">
                    {br.latest_ai_percentile ? `${br.latest_ai_percentile}%` : "N/A"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Official Placements Table */}
      <section className="mt-8 rounded-2xl border border-slate-200 bg-white p-5 sm:p-6">
        <div className="flex items-center gap-2">
          <Building2 className="h-5 w-5 text-emerald-700" />
          <h2 className="text-lg font-bold text-slate-900">Placement Records (Median-First Verified Data)</h2>
        </div>
        {profile.placements.length === 0 ? (
          <p className="mt-3 text-sm text-slate-500">
            Official NIRF / institutional placement records: <span className="font-semibold">{t.notAvailable}</span>.
          </p>
        ) : (
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500">
                  <th className="py-2.5 pr-4 font-semibold">Graduating Year</th>
                  <th className="py-2.5 pr-4 font-semibold">Median Package</th>
                  <th className="py-2.5 pr-4 font-semibold">Students Placed</th>
                  <th className="py-2.5 pr-4 font-semibold">Graduated Batch</th>
                  <th className="py-2.5 pr-4 font-semibold">Placement %</th>
                  <th className="py-2.5 font-semibold">Verified Source</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {profile.placements.map((pl, idx) => (
                  <tr key={idx}>
                    <td className="py-2.5 pr-4 font-bold text-slate-900 tabular-nums">{pl.year}</td>
                    <td className="py-2.5 pr-4 font-bold text-emerald-700 tabular-nums">
                      {pl.median_package_lpa ? `₹${pl.median_package_lpa.toFixed(2)} LPA` : t.notAvailable}
                    </td>
                    <td className="py-2.5 pr-4 tabular-nums">{pl.students_placed ?? t.notAvailable}</td>
                    <td className="py-2.5 pr-4 tabular-nums">{pl.graduated_count ?? t.notAvailable}</td>
                    <td className="py-2.5 pr-4 tabular-nums">
                      {pl.placement_rate_pct ? `${pl.placement_rate_pct}%` : t.notAvailable}
                    </td>
                    <td className="py-2.5 text-slate-600">{pl.source}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
