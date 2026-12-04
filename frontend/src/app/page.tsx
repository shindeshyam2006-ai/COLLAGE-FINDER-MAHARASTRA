"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, BarChart3, BookmarkCheck, Building2, Compass, ShieldCheck, Sparkles, Trophy } from "lucide-react";
import { api } from "@/lib/api";
import { useApp } from "@/components/AppContext";
import type { CollegeSummary, InsightItem, MetaResponse } from "@/lib/types";
import { CollegeAvatar } from "@/components/CollegeAvatar";

export default function HomePage() {
  const { t } = useApp();
  const [meta, setMeta] = useState<MetaResponse | null>(null);
  const [topColleges, setTopColleges] = useState<CollegeSummary[]>([]);
  const [insights, setInsights] = useState<InsightItem[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      api.getMeta(),
      api.getRankings({ limit: 6 }),
      api.getInsights({ insight_type: "NEWLY_AUTONOMOUS" }),
    ])
      .then(([m, r, ins]) => {
        setMeta(m);
        setTopColleges(r);
        setInsights(ins.slice(0, 4));
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load backend data"));
  }, []);

  const districtCountMap = new Map((meta?.districts || []).map((d) => [d.name, d.count]));
  const cityCards = [
    { name: "Pune", count: districtCountMap.get("Pune") || 79 },
    {
      name: "Mumbai",
      count: (districtCountMap.get("Mumbai City") || 5) + (districtCountMap.get("Mumbai Suburban") || 20),
    },
    { name: "Nagpur", count: districtCountMap.get("Nagpur") || 29 },
    { name: "Nashik", count: districtCountMap.get("Nashik") || 25 },
    { name: "Chhatrapati Sambhajinagar", count: districtCountMap.get("Chhatrapati Sambhajinagar") || 16 },
    { name: "Kolhapur", count: districtCountMap.get("Kolhapur") || 21 },
    { name: "Thane", count: districtCountMap.get("Thane") || 24 },
    { name: "Sangli", count: districtCountMap.get("Sangli") || 9 },
  ];

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 sm:py-12">
      {error && (
        <div className="mb-6 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          Backend API unreachable ({error}). Start FastAPI on port 8000 to view live data.
        </div>
      )}

      {/* Hero Section */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs sm:p-10">
        <div className="max-w-3xl">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-orange-200 bg-orange-50 px-3 py-1 text-xs font-semibold text-[#c2410c]">
            <ShieldCheck className="h-3.5 w-3.5" />
            {t.heroBadge}
          </span>
          <h1 className="mt-4 text-3xl font-extrabold tracking-tight text-slate-900 sm:text-4xl lg:text-[42px] lg:leading-[1.15]">
            {t.heroTitle}
          </h1>
          <p className="mt-4 text-base leading-relaxed text-slate-600 sm:text-lg">{t.heroDesc}</p>

          <div className="mt-7 flex flex-wrap items-center gap-3">
            <Link
              href="/predict"
              className="inline-flex items-center gap-2 rounded-xl bg-[#c2410c] px-5 py-3 text-sm font-semibold text-white shadow-xs transition hover:bg-[#9a3412]"
            >
              <span>{t.ctaFind}</span>
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              href="/rankings"
              className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-5 py-3 text-sm font-semibold text-slate-800 transition hover:bg-slate-50"
            >
              <Trophy className="h-4 w-4 text-[#1e3a8a]" />
              <span>{t.ctaRankings}</span>
            </Link>
            <Link
              href="/predict?preset=obc80pune"
              className="inline-flex items-center gap-1.5 rounded-xl border border-dashed border-indigo-300 bg-indigo-50/60 px-4 py-3 text-xs font-semibold text-[#1e3a8a] transition hover:bg-indigo-100/70"
            >
              <span>{t.quickTestTitle}</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>

        {/* Live Data Stats Bar */}
        <div className="mt-8 grid grid-cols-2 gap-3 border-t border-slate-100 pt-6 sm:grid-cols-4">
          <div className="rounded-xl bg-slate-50 px-4 py-3">
            <div className="text-xs font-medium text-slate-500">Engineering Colleges</div>
            <div className="mt-1 text-2xl font-bold text-slate-900 tabular-nums">
              {meta ? meta.stats.total_colleges : "391"}
            </div>
            <div className="text-[11px] text-slate-500">CAP + IITB / VNIT / IIITs</div>
          </div>
          <div className="rounded-xl bg-slate-50 px-4 py-3">
            <div className="text-xs font-medium text-slate-500">Active Branches</div>
            <div className="mt-1 text-2xl font-bold text-slate-900 tabular-nums">
              {meta ? meta.stats.total_branches.toLocaleString() : "2,374"}
            </div>
            <div className="text-[11px] text-slate-500">Across 34 Maharashtra districts</div>
          </div>
          <div className="rounded-xl bg-slate-50 px-4 py-3">
            <div className="text-xs font-medium text-slate-500">Official Cutoff Rows</div>
            <div className="mt-1 text-2xl font-bold text-slate-900 tabular-nums">
              {meta ? meta.stats.total_cutoffs.toLocaleString() : "381,169"}
            </div>
            <div className="text-[11px] text-slate-500">2022–2026 CAP &amp; JoSAA rounds</div>
          </div>
          <div className="rounded-xl bg-orange-50/70 px-4 py-3">
            <div className="text-xs font-medium text-orange-800">Newly Autonomous</div>
            <div className="mt-1 text-2xl font-bold text-[#c2410c] tabular-nums">
              {meta ? meta.stats.newly_autonomous_colleges : "64"}
            </div>
            <div className="text-[11px] text-orange-700">2025–2026 autonomy transitions</div>
          </div>
        </div>
      </section>

      {/* City & District Shortcuts */}
      <section className="mt-10">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold text-slate-900 sm:text-xl">Browse by City &amp; District</h2>
          <Link href="/colleges" className="text-xs font-semibold text-[#1e3a8a] hover:underline">
            All {meta?.districts.length || 34} districts →
          </Link>
        </div>
        <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-8">
          {cityCards.map((c) => (
            <Link
              key={c.name}
              href={`/rankings?district=${encodeURIComponent(c.name)}`}
              className="group rounded-xl border border-slate-200 bg-white p-3.5 transition hover:border-[#c2410c] hover:shadow-xs"
            >
              <div className="text-sm font-bold text-slate-900 group-hover:text-[#c2410c] truncate">{c.name}</div>
              <div className="mt-1 text-xs text-slate-500 tabular-nums">{c.count} colleges</div>
            </Link>
          ))}
        </div>
      </section>

      {/* Top Ranked Colleges & Hidden Factor Insights */}
      <div className="mt-12 grid gap-8 lg:grid-cols-3">
        <section className="lg:col-span-2">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold text-slate-900 sm:text-xl">Top Ranked Engineering Colleges</h2>
            <Link href="/rankings" className="text-xs font-semibold text-[#1e3a8a] hover:underline">
              Customize ranking weights →
            </Link>
          </div>
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            {topColleges.map((col, idx) => (
              <Link
                key={col.id}
                href={`/colleges/${col.dte_code}`}
                className="flex items-start gap-3.5 rounded-xl border border-slate-200 bg-white p-4 transition hover:border-slate-300 hover:shadow-xs"
              >
                <CollegeAvatar name={col.name} dteCode={col.dte_code} imageUrl={col.cover_image_url} size="md" />
                <div className="min-w-0 flex-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[11px] font-bold uppercase tracking-wide text-[#1e3a8a] tabular-nums">
                      #{idx + 1} · {col.dte_code}
                    </span>
                    {col.nirf_rank ? (
                      <span className="rounded bg-indigo-50 px-1.5 py-0.5 text-[10px] font-semibold text-[#1e3a8a]">
                        NIRF #{col.nirf_rank}
                      </span>
                    ) : col.nirf_band ? (
                      <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold text-slate-700">
                        NIRF {col.nirf_band}
                      </span>
                    ) : null}
                  </div>
                  <h3 className="mt-1 text-sm font-bold text-slate-900 line-clamp-2">{col.name}</h3>
                  <div className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-600">
                    <span>{col.district}</span>
                    {col.median_package_lpa && (
                      <span className="font-semibold text-emerald-700 tabular-nums">
                        Median ₹{col.median_package_lpa} LPA
                      </span>
                    )}
                    {col.fees_per_year && (
                      <span className="tabular-nums">Fee ₹{(col.fees_per_year / 100000).toFixed(2)}L/yr</span>
                    )}
                  </div>
                </div>
              </Link>
            ))}
          </div>
        </section>

        <section>
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold text-slate-900 sm:text-xl flex items-center gap-1.5">
              <Sparkles className="h-4 w-4 text-[#c2410c]" />
              <span>Autonomy Radar</span>
            </h2>
            <Link href="/insights" className="text-xs font-semibold text-[#1e3a8a] hover:underline">
              View all →
            </Link>
          </div>
          <p className="mt-1 text-xs text-slate-500">
            Colleges that gained Autonomous status in 2025–2026 shift to 100% State Level seats and often see sharper cutoff rises.
          </p>
          <div className="mt-4 space-y-3">
            {insights.map((item) => (
              <Link
                key={item.id}
                href={item.dte_code ? `/colleges/${item.dte_code}` : "/insights"}
                className="block rounded-xl border border-slate-200 bg-white p-3.5 transition hover:border-orange-200"
              >
                <div className="flex items-center justify-between gap-2 text-[11px] font-semibold text-[#c2410c]">
                  <span>NEWLY AUTONOMOUS · {item.year}</span>
                  <span>{item.district}</span>
                </div>
                <div className="mt-1 text-sm font-bold text-slate-900">{item.title}</div>
                <p className="mt-1 text-xs text-slate-600 line-clamp-2">{item.description}</p>
              </Link>
            ))}
          </div>
        </section>
      </div>

      {/* Feature Highlights */}
      <section className="mt-12 grid gap-4 sm:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <Compass className="h-5 w-5 text-[#c2410c]" />
          <h3 className="mt-3 text-sm font-bold text-slate-900">CET + JEE Main + JoSAA</h3>
          <p className="mt-1 text-xs leading-relaxed text-slate-600">
            Matches Maharashtra State (HU/OHU/State Level), All India (JEE Main CAP), NIT/IIIT, and IIT Bombay (JEE Advanced) in one place.
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <BarChart3 className="h-5 w-5 text-[#1e3a8a]" />
          <h3 className="mt-3 text-sm font-bold text-slate-900">5-Year Trend &amp; Forecast</h3>
          <p className="mt-1 text-xs leading-relaxed text-slate-600">
            Tracks official 2022–2026 closing cutoffs per branch with a weighted linear trend forecast and clear estimate band.
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <BookmarkCheck className="h-5 w-5 text-emerald-700" />
          <h3 className="mt-3 text-sm font-bold text-slate-900">No Login · PDF &amp; Checklist</h3>
          <p className="mt-1 text-xs leading-relaxed text-slate-600">
            Save your CAP option shortlist, compare up to 3 colleges side-by-side, check required CAP documents, and export as PDF.
          </p>
        </div>
      </section>
    </div>
  );
}
