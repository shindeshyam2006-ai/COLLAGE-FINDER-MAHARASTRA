"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Bookmark, GitCompare, Search, SlidersHorizontal, TrendingUp } from "lucide-react";
import { api } from "@/lib/api";
import { useApp } from "@/components/AppContext";
import { CollegeAvatar } from "@/components/CollegeAvatar";
import { getCompareIds, getShortlist, toggleCompareId, toggleShortlist } from "@/lib/storage";
import type { CollegeSummary, MetaResponse } from "@/lib/types";

function CollegesDirectoryInner() {
  const params = useSearchParams();
  const { t } = useApp();
  const [meta, setMeta] = useState<MetaResponse | null>(null);
  const [colleges, setColleges] = useState<CollegeSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [q, setQ] = useState(params.get("q") || "");
  const [district, setDistrict] = useState(params.get("district") || "");
  const [branch, setBranch] = useState(params.get("branch") || "");
  const [autonomousOnly, setAutonomousOnly] = useState(false);
  const [sort, setSort] = useState("score");

  const [shortlisted, setShortlisted] = useState<Set<string>>(new Set());
  const [compareIds, setCompareIds] = useState<string[]>([]);

  useEffect(() => {
    api.getMeta().then(setMeta).catch(() => {});
    const sync = () => {
      setShortlisted(new Set(getShortlist().map((x) => `${x.dte_code}::${x.choice_code || "COLLEGE"}`)));
      setCompareIds(getCompareIds());
    };
    sync();
    window.addEventListener("maha-storage-change", sync);
    return () => window.removeEventListener("maha-storage-change", sync);
  }, []);

  useEffect(() => {
    setLoading(true);
    setError(null);
    const timer = setTimeout(() => {
      api
        .getColleges({
          q: q || undefined,
          district: district || undefined,
          branch: branch || undefined,
          autonomous: autonomousOnly ? true : undefined,
          sort,
          limit: 120,
        })
        .then(setColleges)
        .catch((e) => setError(e instanceof Error ? e.message : "Failed to fetch colleges"))
        .finally(() => setLoading(false));
    }, 180);
    return () => clearTimeout(timer);
  }, [q, district, branch, autonomousOnly, sort]);

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div>
        <h1 className="text-2xl font-extrabold text-slate-900 sm:text-3xl">Maharashtra Engineering Directory</h1>
        <p className="mt-1 text-sm text-slate-600">
          Search and filter across {meta?.stats.total_colleges || 391} official CAP &amp; JoSAA engineering colleges.
        </p>
      </div>

      {/* Filters */}
      <div className="mt-6 grid gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs sm:grid-cols-2 lg:grid-cols-5">
        <div className="relative lg:col-span-2">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search college name, DTE code (e.g. 16006, 06271), or city..."
            className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-[#1e3a8a] focus:outline-none"
          />
        </div>

        <select
          value={district}
          onChange={(e) => setDistrict(e.target.value)}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-700"
        >
          <option value="">All Districts (Maharashtra)</option>
          <option value="Mumbai">Mumbai (City &amp; Suburban)</option>
          {(meta?.districts || []).map((d) => (
            <option key={d.name} value={d.name}>
              {d.name} ({d.count})
            </option>
          ))}
        </select>

        <select
          value={branch}
          onChange={(e) => setBranch(e.target.value)}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-700"
        >
          <option value="">All Branch Groups</option>
          {(meta?.branch_groups || []).map((b) => (
            <option key={b.name} value={b.name}>
              {b.name}
            </option>
          ))}
        </select>

        <div className="flex items-center gap-2">
          <SlidersHorizontal className="h-4 w-4 shrink-0 text-slate-400" />
          <select
            value={sort}
            onChange={(e) => setSort(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-sm text-slate-700"
          >
            <option value="score">Best Overall Score</option>
            <option value="cutoff_desc">Highest Cutoff</option>
            <option value="median_desc">Highest Median Pkg</option>
            <option value="fees_asc">Lowest Annual Fees</option>
            <option value="name">Name (A–Z)</option>
          </select>
        </div>

        <label className="flex items-center gap-2 text-xs font-semibold text-slate-700 sm:col-span-2 lg:col-span-5">
          <input
            type="checkbox"
            checked={autonomousOnly}
            onChange={(e) => setAutonomousOnly(e.target.checked)}
            className="h-4 w-4 rounded border-slate-300"
          />
          Show Autonomous &amp; University Institutes Only
        </label>
      </div>

      {error && (
        <div className="mt-6 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">{error}</div>
      )}

      {loading ? (
        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="h-44 animate-pulse rounded-xl border border-slate-200 bg-white p-4" />
          ))}
        </div>
      ) : colleges.length === 0 ? (
        <div className="mt-8 rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-500">
          No colleges found matching your filters. Try clearing search or selecting All Districts.
        </div>
      ) : (
        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {colleges.map((col) => {
            const isSaved = shortlisted.has(`${col.dte_code}::COLLEGE`);
            const isCmp = compareIds.includes(col.dte_code);
            return (
              <div
                key={col.id}
                className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-4 shadow-2xs transition hover:border-slate-300"
              >
                <div>
                  <div className="flex items-start gap-3">
                    <CollegeAvatar
                      name={col.name}
                      dteCode={col.dte_code}
                      imageUrl={col.cover_image_url}
                      size="md"
                    />
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-1.5 text-[11px] font-semibold">
                        <span className="text-[#1e3a8a] tabular-nums">{col.dte_code}</span>
                        {col.newly_autonomous ? (
                          <span className="rounded bg-orange-50 px-1.5 py-0.5 text-[#c2410c]">
                            Autonomous ({col.autonomous_since})
                          </span>
                        ) : col.autonomous ? (
                          <span className="rounded bg-indigo-50 px-1.5 py-0.5 text-[#1e3a8a]">Autonomous</span>
                        ) : null}
                        {col.nirf_rank ? (
                          <span className="rounded bg-emerald-50 px-1.5 py-0.5 text-emerald-800">
                            NIRF #{col.nirf_rank}
                          </span>
                        ) : col.naac_grade ? (
                          <span className="rounded bg-slate-100 px-1.5 py-0.5 text-slate-700">
                            NAAC {col.naac_grade}
                          </span>
                        ) : null}
                      </div>
                      <Link
                        href={`/colleges/${col.dte_code}`}
                        className="mt-1 block text-sm font-bold text-slate-900 hover:text-[#c2410c] line-clamp-2"
                      >
                        {col.name}
                      </Link>
                      <div className="mt-0.5 text-xs text-slate-500">
                        {col.district} · {col.status}
                      </div>
                    </div>
                  </div>

                  <div className="mt-3 grid grid-cols-3 gap-2 rounded-lg bg-slate-50 p-2.5 text-xs">
                    <div>
                      <div className="text-[10px] text-slate-500">Top Cutoff</div>
                      <div className="font-bold text-slate-900 tabular-nums">
                        {col.top_open_cutoff ? `${col.top_open_cutoff}%` : col.admission_portal === "JoSAA" ? "JoSAA" : "N/A"}
                      </div>
                    </div>
                    <div>
                      <div className="text-[10px] text-slate-500">Fee / yr</div>
                      <div className="font-bold text-slate-900 tabular-nums">
                        {col.fees_per_year ? `₹${(col.fees_per_year / 100000).toFixed(2)}L` : "N/A"}
                      </div>
                    </div>
                    <div>
                      <div className="text-[10px] text-slate-500">Median</div>
                      <div className="font-bold text-emerald-700 tabular-nums">
                        {col.median_package_lpa ? `₹${col.median_package_lpa}L` : "N/A"}
                      </div>
                    </div>
                  </div>
                </div>

                <div className="mt-3 flex items-center justify-between gap-2 border-t border-slate-100 pt-3">
                  <div className="flex items-center gap-1.5">
                    <Link
                      href={`/colleges/${col.dte_code}`}
                      className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-semibold text-slate-800 hover:bg-slate-100"
                    >
                      {t.viewProfile}
                    </Link>
                    <button
                      type="button"
                      onClick={() => toggleCompareId(col.dte_code)}
                      className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1.5 text-xs font-semibold ${
                        isCmp ? "border-indigo-300 bg-indigo-50 text-[#1e3a8a]" : "border-slate-200 text-slate-600"
                      }`}
                    >
                      <GitCompare className="h-3 w-3" />
                      {isCmp ? "Added" : "Cmp"}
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
                      className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1.5 text-xs font-semibold ${
                        isSaved ? "border-orange-300 bg-orange-50 text-[#c2410c]" : "border-slate-200 text-slate-600"
                      }`}
                    >
                      <Bookmark className="h-3 w-3" />
                    </button>
                  </div>
                  {col.momentum_tag === "Rising" && (
                    <span className="inline-flex items-center gap-0.5 text-[11px] font-semibold text-[#c2410c]">
                      <TrendingUp className="h-3 w-3" /> Rising
                    </span>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

export default function CollegesPage() {
  return (
    <Suspense fallback={<div className="mx-auto max-w-7xl px-4 py-12 text-sm text-slate-500">Loading colleges...</div>}>
      <CollegesDirectoryInner />
    </Suspense>
  );
}
