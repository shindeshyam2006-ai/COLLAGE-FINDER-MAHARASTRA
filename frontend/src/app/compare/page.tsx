"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Plus, Trash2 } from "lucide-react";
import { api } from "@/lib/api";
import { CollegeAvatar } from "@/components/CollegeAvatar";
import { getCompareIds, toggleCompareId } from "@/lib/storage";
import type { CollegeProfile, CollegeSummary } from "@/lib/types";

export default function ComparePage() {
  const [ids, setIds] = useState<string[]>([]);
  const [profiles, setProfiles] = useState<CollegeProfile[]>([]);
  const [searchQ, setSearchQ] = useState("");
  const [suggestions, setSuggestions] = useState<CollegeSummary[]>([]);
  const [loading, setLoading] = useState(false);

  const loadProfiles = (codes: string[]) => {
    if (codes.length === 0) {
      setProfiles([]);
      return;
    }
    setLoading(true);
    api
      .compare(codes)
      .then(setProfiles)
      .catch(() => setProfiles([]))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    const sync = () => {
      const curr = getCompareIds();
      setIds(curr);
      loadProfiles(curr);
    };
    sync();
    window.addEventListener("maha-storage-change", sync);
    return () => window.removeEventListener("maha-storage-change", sync);
  }, []);

  useEffect(() => {
    if (searchQ.trim().length < 2) {
      setSuggestions([]);
      return;
    }
    const t = setTimeout(() => {
      api.getColleges({ q: searchQ, limit: 6 }).then(setSuggestions).catch(() => {});
    }, 180);
    return () => clearTimeout(t);
  }, [searchQ]);

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 sm:text-3xl">Compare Colleges Side-by-Side</h1>
          <p className="mt-1 text-sm text-slate-600">
            Select up to 3 engineering colleges to compare fees, NIRF/NAAC, autonomy, placements, and branch cutoffs.
          </p>
        </div>

        <button
          type="button"
          onClick={() => {
            localStorage.setItem("maha_engg_compare_v1", JSON.stringify(["16006", "06271", "03012"]));
            window.dispatchEvent(new Event("maha-storage-change"));
          }}
          className="self-start rounded-xl border border-indigo-200 bg-indigo-50 px-3.5 py-2 text-xs font-semibold text-[#1e3a8a] hover:bg-indigo-100"
        >
          Sample: COEP vs PICT vs VJTI
        </button>
      </div>

      {/* Add College Search */}
      {ids.length < 3 && (
        <div className="relative mt-6 max-w-md">
          <input
            type="text"
            value={searchQ}
            onChange={(e) => setSearchQ(e.target.value)}
            placeholder="Search college name or DTE code to add..."
            className="w-full rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm focus:border-[#1e3a8a] focus:outline-none"
          />
          {suggestions.length > 0 && (
            <div className="absolute z-20 mt-1 w-full rounded-xl border border-slate-200 bg-white shadow-lg">
              {suggestions.map((s) => (
                <button
                  key={s.id}
                  type="button"
                  onClick={() => {
                    toggleCompareId(s.dte_code);
                    setSearchQ("");
                    setSuggestions([]);
                  }}
                  className="flex w-full items-center justify-between px-3.5 py-2.5 text-left text-xs hover:bg-slate-50"
                >
                  <span className="font-semibold text-slate-800 line-clamp-1">{s.name}</span>
                  <Plus className="h-3.5 w-3.5 shrink-0 text-[#c2410c]" />
                </button>
              ))}
            </div>
          )}
        </div>
      )}

      {loading ? (
        <div className="mt-8 h-64 animate-pulse rounded-2xl border border-slate-200 bg-white" />
      ) : profiles.length === 0 ? (
        <div className="mt-8 rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center">
          <p className="text-sm text-slate-600">No colleges added to compare yet. Use the search box above or click Compare on any college card.</p>
        </div>
      ) : (
        <div className="mt-6 overflow-x-auto rounded-2xl border border-slate-200 bg-white shadow-2xs">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50">
                <th className="w-44 p-4 font-bold text-slate-600">Parameter</th>
                {profiles.map((p) => (
                  <th key={p.college.id} className="min-w-[220px] p-4 align-top">
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-center gap-2.5">
                        <CollegeAvatar
                          name={p.college.name}
                          dteCode={p.college.dte_code}
                          imageUrl={p.college.cover_image_url}
                          size="sm"
                        />
                        <Link href={`/colleges/${p.college.dte_code}`} className="text-sm font-bold text-slate-900 hover:text-[#c2410c]">
                          {p.college.name}
                        </Link>
                      </div>
                      <button
                        type="button"
                        onClick={() => toggleCompareId(p.college.dte_code)}
                        className="rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                        title="Remove"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {[
                { label: "DTE / Portal Code", fn: (p: CollegeProfile) => `${p.college.dte_code} (${p.college.admission_portal})` },
                { label: "District & City", fn: (p: CollegeProfile) => `${p.college.district} (${p.college.city})` },
                { label: "Status & Autonomy", fn: (p: CollegeProfile) => `${p.college.status} · ${p.college.autonomous ? (p.college.newly_autonomous ? `Autonomous (${p.college.autonomous_since})` : "Autonomous") : "Non-Autonomous"}` },
                { label: "University", fn: (p: CollegeProfile) => p.college.university || "Not available" },
                { label: "Annual Fee", fn: (p: CollegeProfile) => (p.college.fees_per_year ? `₹${p.college.fees_per_year.toLocaleString("en-IN")}` : "Not available") },
                { label: "NIRF Median Package", fn: (p: CollegeProfile) => (p.college.median_package_lpa ? `₹${p.college.median_package_lpa} LPA` : "Not available") },
                { label: "NIRF & NAAC", fn: (p: CollegeProfile) => `${p.college.nirf_rank ? `NIRF #${p.college.nirf_rank}` : p.college.nirf_band || "NIRF N/A"} · ${p.college.naac_grade ? `NAAC ${p.college.naac_grade}` : "NAAC N/A"}` },
                { label: "Momentum (2-Yr Trend)", fn: (p: CollegeProfile) => `${p.college.momentum_tag}${p.college.momentum_reason ? ` — ${p.college.momentum_reason}` : ""}` },
                { label: "Total Intake & Branches", fn: (p: CollegeProfile) => `${p.college.total_intake || "N/A"} seats across ${p.branches.length} branches` },
                { label: "Top Open Cutoff", fn: (p: CollegeProfile) => (p.college.top_open_cutoff ? `${p.college.top_open_cutoff}%` : p.college.admission_portal === "JoSAA" ? "JoSAA Ranks" : "Not available") },
              ].map((row) => (
                <tr key={row.label}>
                  <td className="p-4 font-semibold text-slate-600">{row.label}</td>
                  {profiles.map((p) => (
                    <td key={p.college.id} className="p-4 font-medium text-slate-900">
                      {row.fn(p)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
