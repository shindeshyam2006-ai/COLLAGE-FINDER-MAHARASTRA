"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Award, Sliders, Trophy } from "lucide-react";
import { api } from "@/lib/api";
import { CollegeAvatar } from "@/components/CollegeAvatar";
import type { CollegeSummary, MetaResponse } from "@/lib/types";

function RankingsInner() {
  const params = useSearchParams();
  const [meta, setMeta] = useState<MetaResponse | null>(null);
  const [district, setDistrict] = useState(params.get("district") || "");
  const [colleges, setColleges] = useState<CollegeSummary[]>([]);
  const [loading, setLoading] = useState(true);

  // Interactive customizable ranking weights
  const [wCutoff, setWCutoff] = useState(35);
  const [wPlacements, setWPlacements] = useState(25);
  const [wAccred, setWAccred] = useState(20);
  const [wAuto, setWAuto] = useState(10);
  const [wFees, setWFees] = useState(10);

  useEffect(() => {
    api.getMeta().then(setMeta).catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    const t = setTimeout(() => {
      api
        .getRankings({
          district: district || undefined,
          w_cutoff: wCutoff / 100,
          w_placements: wPlacements / 100,
          w_accred: wAccred / 100,
          w_auto: wAuto / 100,
          w_fees: wFees / 100,
          limit: 100,
        })
        .then(setColleges)
        .finally(() => setLoading(false));
    }, 150);
    return () => clearTimeout(t);
  }, [district, wCutoff, wPlacements, wAccred, wAuto, wFees]);

  const bestCollege = colleges[0];

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 sm:text-3xl">
            District-Wise &amp; State Engineering Rankings
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Weighted ranking across cutoffs, official NIRF median placements, accreditation, autonomy, and fees. Adjust weights below.
          </p>
        </div>
        <select
          value={district}
          onChange={(e) => setDistrict(e.target.value)}
          className="rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-800"
        >
          <option value="">All Maharashtra</option>
          <option value="Mumbai">Mumbai (City &amp; Suburban)</option>
          {(meta?.districts || []).map((d) => (
            <option key={d.name} value={d.name}>
              {d.name} ({d.count})
            </option>
          ))}
        </select>
      </div>

      {/* Customizable Weights */}
      <div className="mt-6 rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2 text-sm font-bold text-slate-900">
            <Sliders className="h-4 w-4 text-[#c2410c]" />
            Customize Ranking Weights
          </div>
          <button
            type="button"
            onClick={() => {
              setWCutoff(35);
              setWPlacements(25);
              setWAccred(20);
              setWAuto(10);
              setWFees(10);
            }}
            className="text-xs font-semibold text-[#1e3a8a] hover:underline"
          >
            Reset Defaults
          </button>
        </div>

        <div className="mt-4 grid gap-4 sm:grid-cols-5">
          {[
            { label: "Cutoff Demand", val: wCutoff, set: setWCutoff },
            { label: "Placements", val: wPlacements, set: setWPlacements },
            { label: "NIRF & NAAC", val: wAccred, set: setWAccred },
            { label: "Autonomy", val: wAuto, set: setWAuto },
            { label: "Fee Affordability", val: wFees, set: setWFees },
          ].map((w) => (
            <div key={w.label}>
              <div className="flex justify-between text-xs font-semibold text-slate-700">
                <span>{w.label}</span>
                <span className="tabular-nums text-[#c2410c]">{w.val}%</span>
              </div>
              <input
                type="range"
                min="0"
                max="100"
                value={w.val}
                onChange={(e) => w.set(Number(e.target.value))}
                className="mt-1.5 w-full accent-[#c2410c]"
              />
            </div>
          ))}
        </div>
      </div>

      {/* Best College Highlight */}
      {!loading && bestCollege && (
        <div className="mt-6 rounded-2xl border border-amber-200 bg-gradient-to-r from-amber-50/80 to-white p-5">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-[#c2410c]">
            <Trophy className="h-4 w-4" />
            Best College in {district || "Maharashtra"} (by current weights)
          </div>
          <div className="mt-3 flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
            <div className="flex items-center gap-3.5">
              <CollegeAvatar
                name={bestCollege.name}
                dteCode={bestCollege.dte_code}
                imageUrl={bestCollege.cover_image_url}
                size="lg"
              />
              <div>
                <Link
                  href={`/colleges/${bestCollege.dte_code}`}
                  className="text-lg font-extrabold text-slate-900 hover:text-[#c2410c]"
                >
                  {bestCollege.name}
                </Link>
                <div className="mt-1 flex flex-wrap gap-3 text-xs text-slate-600">
                  <span>{bestCollege.district}</span>
                  <span>Score: {bestCollege.custom_score?.toFixed(1)}/100</span>
                  {bestCollege.nirf_rank && <span>NIRF #{bestCollege.nirf_rank}</span>}
                  {bestCollege.median_package_lpa && (
                    <span className="font-semibold text-emerald-700">Median ₹{bestCollege.median_package_lpa} LPA</span>
                  )}
                </div>
              </div>
            </div>
            <Link
              href={`/colleges/${bestCollege.dte_code}`}
              className="self-start rounded-xl bg-slate-900 px-4 py-2.5 text-xs font-semibold text-white hover:bg-slate-800 sm:self-center"
            >
              Inspect Profile →
            </Link>
          </div>
        </div>
      )}

      {/* Full Ranked Table */}
      <div className="mt-6 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xs">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600">
              <tr className="border-b border-slate-200">
                <th className="px-4 py-3 font-semibold">Rank</th>
                <th className="px-4 py-3 font-semibold">College</th>
                <th className="px-4 py-3 font-semibold">District</th>
                <th className="px-4 py-3 font-semibold">Score</th>
                <th className="px-4 py-3 font-semibold">Top Cutoff</th>
                <th className="px-4 py-3 font-semibold">NIRF / NAAC</th>
                <th className="px-4 py-3 font-semibold">Median Pkg</th>
                <th className="px-4 py-3 font-semibold">Fee / yr</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading
                ? Array.from({ length: 8 }).map((_, i) => (
                    <tr key={i}>
                      <td colSpan={8} className="h-12 animate-pulse bg-slate-50/40 px-4" />
                    </tr>
                  ))
                : colleges.map((c, idx) => (
                    <tr key={c.id} className="hover:bg-slate-50">
                      <td className="px-4 py-3 font-extrabold text-[#1e3a8a] tabular-nums">#{idx + 1}</td>
                      <td className="px-4 py-3">
                        <Link href={`/colleges/${c.dte_code}`} className="font-bold text-slate-900 hover:text-[#c2410c]">
                          {c.name}
                        </Link>
                        <div className="text-[11px] text-slate-500">
                          {c.dte_code} · {c.autonomous ? "Autonomous" : "Non-Autonomous"}
                        </div>
                      </td>
                      <td className="px-4 py-3 text-slate-600">{c.district}</td>
                      <td className="px-4 py-3 font-bold text-slate-900 tabular-nums">{c.custom_score?.toFixed(1)}</td>
                      <td className="px-4 py-3 tabular-nums text-slate-700">
                        {c.top_open_cutoff ? `${c.top_open_cutoff}%` : c.admission_portal === "JoSAA" ? "JoSAA" : "N/A"}
                      </td>
                      <td className="px-4 py-3">
                        {c.nirf_rank ? (
                          <span className="inline-flex items-center gap-1 rounded bg-indigo-50 px-1.5 py-0.5 font-semibold text-[#1e3a8a]">
                            <Award className="h-3 w-3" /> #{c.nirf_rank}
                          </span>
                        ) : c.nirf_band ? (
                          <span className="rounded bg-slate-100 px-1.5 py-0.5 text-slate-700">{c.nirf_band}</span>
                        ) : c.naac_grade ? (
                          <span>NAAC {c.naac_grade}</span>
                        ) : (
                          <span className="text-slate-400">Not available</span>
                        )}
                      </td>
                      <td className="px-4 py-3 font-semibold text-emerald-700 tabular-nums">
                        {c.median_package_lpa ? `₹${c.median_package_lpa} LPA` : "Not available"}
                      </td>
                      <td className="px-4 py-3 tabular-nums text-slate-700">
                        {c.fees_per_year ? `₹${c.fees_per_year.toLocaleString("en-IN")}` : "Not available"}
                      </td>
                    </tr>
                  ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

export default function RankingsPage() {
  return (
    <Suspense fallback={<div className="mx-auto max-w-7xl px-4 py-12 text-sm text-slate-500">Loading rankings...</div>}>
      <RankingsInner />
    </Suspense>
  );
}
