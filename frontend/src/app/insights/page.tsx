"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowUpRight, Newspaper, Sparkles, TrendingDown, TrendingUp } from "lucide-react";
import { api } from "@/lib/api";
import type { InsightItem, MetaResponse } from "@/lib/types";

export default function InsightsPage() {
  const [insights, setInsights] = useState<InsightItem[]>([]);
  const [meta, setMeta] = useState<MetaResponse | null>(null);
  const [filterType, setFilterType] = useState("");
  const [district, setDistrict] = useState("");
  const [news, setNews] = useState<{ source: string; articles: { title: string; description: string; url: string; published_at: string; source_name: string }[] } | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getMeta().then(setMeta).catch(() => {});
    api.getNews().then(setNews).catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    api
      .getInsights({
        insight_type: filterType || undefined,
        district: district || undefined,
      })
      .then(setInsights)
      .finally(() => setLoading(false));
  }, [filterType, district]);

  const badgeForType = (t: string) => {
    if (t === "NEWLY_AUTONOMOUS") return "bg-orange-50 text-[#c2410c] border-orange-200";
    if (t === "SHARP_RISE") return "bg-rose-50 text-rose-800 border-rose-200";
    if (t === "SHARP_DROP") return "bg-sky-50 text-sky-800 border-sky-200";
    if (t === "NEW_INSTITUTE") return "bg-emerald-50 text-emerald-800 border-emerald-200";
    return "bg-indigo-50 text-[#1e3a8a] border-indigo-200";
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div>
        <h1 className="text-2xl font-extrabold text-slate-900 sm:text-3xl flex items-center gap-2">
          <Sparkles className="h-6 w-6 text-[#c2410c]" />
          Hidden-Factor Radar &amp; Admission Updates
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Factors students often miss: colleges that recently became Autonomous (shifting to 100% State Level quota), sharp 2-year cutoff spikes/drops, and live exam news.
        </p>
      </div>

      {/* Filters */}
      <div className="mt-6 flex flex-wrap items-center gap-3 rounded-2xl border border-slate-200 bg-white p-4">
        {[
          { key: "", label: "All Signals" },
          { key: "NEWLY_AUTONOMOUS", label: "Newly Autonomous (2025–26)" },
          { key: "SHARP_RISE", label: "Sharp Cutoff Surge" },
          { key: "SHARP_DROP", label: "Cutoff Easing" },
          { key: "NEW_INSTITUTE", label: "New 2026 Institutes" },
          { key: "CAP_UPDATE", label: "CAP Policy Notes" },
        ].map((b) => (
          <button
            key={b.key}
            type="button"
            onClick={() => setFilterType(b.key)}
            className={`rounded-full border px-3 py-1.5 text-xs font-semibold transition ${
              filterType === b.key
                ? "border-slate-900 bg-slate-900 text-white"
                : "border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100"
            }`}
          >
            {b.label}
          </button>
        ))}

        <select
          value={district}
          onChange={(e) => setDistrict(e.target.value)}
          className="ml-auto rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700"
        >
          <option value="">All Districts</option>
          {(meta?.districts || []).map((d) => (
            <option key={d.name} value={d.name}>
              {d.name}
            </option>
          ))}
        </select>
      </div>

      <div className="mt-8 grid gap-8 lg:grid-cols-3">
        <section className="lg:col-span-2 space-y-3">
          {loading ? (
            Array.from({ length: 5 }).map((_, i) => (
              <div key={i} className="h-24 animate-pulse rounded-xl border border-slate-200 bg-white" />
            ))
          ) : insights.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-500">
              No hidden-factor alerts match this filter.
            </div>
          ) : (
            insights.slice(0, 80).map((ins) => (
              <div key={ins.id} className="rounded-xl border border-slate-200 bg-white p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className={`rounded-md border px-2 py-0.5 text-[11px] font-bold ${badgeForType(ins.insight_type)}`}>
                    {ins.insight_type.replace("_", " ")} · {ins.year}
                  </span>
                  <div className="flex items-center gap-2 text-xs text-slate-500">
                    {ins.district && <span>{ins.district}</span>}
                    {ins.metric_value !== null && ins.metric_value !== undefined && ins.insight_type !== "NEW_INSTITUTE" && (
                      <span className="inline-flex items-center gap-0.5 font-bold text-slate-800 tabular-nums">
                        {ins.metric_value >= 0 ? <TrendingUp className="h-3 w-3 text-[#c2410c]" /> : <TrendingDown className="h-3 w-3 text-sky-700" />}
                        {ins.metric_value > 0 ? `+${ins.metric_value}` : ins.metric_value} pts
                      </span>
                    )}
                  </div>
                </div>
                <h3 className="mt-2 text-sm font-bold text-slate-900">
                  {ins.dte_code ? (
                    <Link href={`/colleges/${ins.dte_code}`} className="hover:text-[#c2410c]">
                      {ins.title}
                    </Link>
                  ) : (
                    ins.title
                  )}
                </h3>
                <p className="mt-1 text-xs leading-relaxed text-slate-600">{ins.description}</p>
                <div className="mt-2 flex items-center justify-between text-[11px] text-slate-400">
                  <span>Source: {ins.source}</span>
                  {ins.dte_code && (
                    <Link href={`/colleges/${ins.dte_code}`} className="font-semibold text-[#1e3a8a] hover:underline">
                      View College →
                    </Link>
                  )}
                </div>
              </div>
            ))
          )}
        </section>

        {/* Live Admission News */}
        <section>
          <div className="rounded-2xl border border-slate-200 bg-white p-5">
            <div className="flex items-center gap-2 text-base font-bold text-slate-900">
              <Newspaper className="h-4 w-4 text-[#1e3a8a]" />
              Exam &amp; Admission News
            </div>
            <p className="mt-0.5 text-[11px] text-slate-500">
              Source: {news?.source || "Official Admission Feeds"}
            </p>
            <div className="mt-4 space-y-3">
              {(news?.articles || []).map((art, i) => (
                <a
                  key={i}
                  href={art.url}
                  target="_blank"
                  rel="noreferrer"
                  className="block rounded-xl border border-slate-100 bg-slate-50/70 p-3 transition hover:border-slate-300 hover:bg-white"
                >
                  <div className="flex items-center justify-between text-[10px] font-semibold text-slate-500">
                    <span>{art.source_name}</span>
                    <span>{art.published_at}</span>
                  </div>
                  <div className="mt-1 text-xs font-bold text-slate-900 flex items-start justify-between gap-1">
                    <span>{art.title}</span>
                    <ArrowUpRight className="h-3.5 w-3.5 shrink-0 text-slate-400" />
                  </div>
                  {art.description && <p className="mt-1 text-[11px] text-slate-600 line-clamp-2">{art.description}</p>}
                </a>
              ))}
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
