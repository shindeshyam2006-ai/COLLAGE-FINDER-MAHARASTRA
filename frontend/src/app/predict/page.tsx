"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  Bookmark,
  CheckCircle2,
  GitCompare,
  SlidersHorizontal,
  Sparkles,
  TrendingDown,
  TrendingUp,
} from "lucide-react";
import { api } from "@/lib/api";
import { useApp } from "@/components/AppContext";
import { CollegeAvatar } from "@/components/CollegeAvatar";
import { getCompareIds, getShortlist, toggleCompareId, toggleShortlist } from "@/lib/storage";
import type { MetaResponse, PredictedOption, PredictResponse } from "@/lib/types";

function PredictorInner() {
  const params = useSearchParams();
  const { lang, t } = useApp();
  const [meta, setMeta] = useState<MetaResponse | null>(null);
  const [step, setStep] = useState<1 | 2 | 3>(1);

  // Form state
  const [pcmPercent, setPcmPercent] = useState("75");
  const [cetPct, setCetPct] = useState("80");
  const [jeePct, setJeePct] = useState("");
  const [jeeRank, setJeeRank] = useState("");
  const [advCleared, setAdvCleared] = useState(false);
  const [advRank, setAdvRank] = useState("");
  const [category, setCategory] = useState("OBC");
  const [gender, setGender] = useState("Male");
  const [homeUniv, setHomeUniv] = useState("Home University");
  const [selectedDistricts, setSelectedDistricts] = useState<string[]>(["Pune"]);
  const [selectedBranches, setSelectedBranches] = useState<string[]>([]);
  const [maxFees, setMaxFees] = useState("");
  const [autonomousOnly, setAutonomousOnly] = useState(false);
  const [hostelRequired, setHostelRequired] = useState(false);

  // Results state
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [results, setResults] = useState<PredictResponse | null>(null);
  const [activeTab, setActiveTab] = useState<"all" | "Safe" | "Target" | "Dream">("all");
  const [pathwayFilter, setPathwayFilter] = useState<string>("all");
  const [advisorText, setAdvisorText] = useState<string | null>(null);
  const [advisorSource, setAdvisorSource] = useState<string | null>(null);
  const [advisorLoading, setAdvisorLoading] = useState(false);

  const [shortlistedKeys, setShortlistedKeys] = useState<Set<string>>(new Set());
  const [compareIds, setCompareIds] = useState<string[]>([]);

  useEffect(() => {
    api.getMeta().then(setMeta).catch(() => {});
    const syncStorage = () => {
      setShortlistedKeys(new Set(getShortlist().map((s) => `${s.dte_code}::${s.choice_code || "COLLEGE"}`)));
      setCompareIds(getCompareIds());
    };
    syncStorage();
    window.addEventListener("maha-storage-change", syncStorage);
    return () => window.removeEventListener("maha-storage-change", syncStorage);
  }, []);

  const runPredict = async (override?: Record<string, unknown>) => {
    setLoading(true);
    setError(null);
    setAdvisorText(null);
    try {
      const payload = override || {
        pcm_percent: Number(pcmPercent) || 0,
        mht_cet_percentile: cetPct ? Number(cetPct) : null,
        jee_main_percentile: jeePct ? Number(jeePct) : null,
        jee_main_rank: jeeRank ? Number(jeeRank) : null,
        jee_advanced_cleared: advCleared,
        jee_advanced_rank: advCleared && advRank ? Number(advRank) : null,
        category,
        gender,
        home_university: homeUniv,
        districts: selectedDistricts,
        branch_groups: selectedBranches,
        max_fees: maxFees ? Number(maxFees) : null,
        hostel_required: hostelRequired ? true : null,
        autonomous_only: autonomousOnly,
      };
      const res = await api.predict(payload);
      setResults(res);
      setActiveTab("all");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Prediction failed");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (params.get("preset") === "obc80pune") {
      setPcmPercent("72");
      setCetPct("80");
      setCategory("OBC");
      setGender("Male");
      setHomeUniv("Home University");
      setSelectedDistricts(["Pune"]);
      setSelectedBranches([]);
      setStep(3);
      runPredict({
        pcm_percent: 72,
        mht_cet_percentile: 80,
        category: "OBC",
        gender: "Male",
        home_university: "Home University",
        districts: ["Pune"],
        branch_groups: [],
        autonomous_only: false,
      });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params]);

  const askAdvisor = async () => {
    if (!results) return;
    setAdvisorLoading(true);
    try {
      const resp = await api.getAdvisor({
        pcm_percent: Number(pcmPercent) || 75,
        mht_cet_percentile: cetPct ? Number(cetPct) : null,
        jee_main_percentile: jeePct ? Number(jeePct) : null,
        category,
        gender,
        home_university: homeUniv,
        districts: selectedDistricts,
        language: lang,
        top_safe: results.safe.slice(0, 5).map((x) => `${x.short_name || x.college_name} - ${x.branch_name}`),
        top_target: results.target.slice(0, 5).map((x) => `${x.short_name || x.college_name} - ${x.branch_name}`),
        top_dream: results.dream.slice(0, 5).map((x) => `${x.short_name || x.college_name} - ${x.branch_name}`),
      });
      setAdvisorText(resp.advice);
      setAdvisorSource(resp.source);
    } catch {
      setAdvisorText("Unable to load advisor right now.");
    } finally {
      setAdvisorLoading(false);
    }
  };

  const toggleDistrict = (d: string) => {
    setSelectedDistricts((prev) => (prev.includes(d) ? prev.filter((x) => x !== d) : [...prev, d]));
  };

  const toggleBranchGroup = (b: string) => {
    setSelectedBranches((prev) => (prev.includes(b) ? prev.filter((x) => x !== b) : [...prev, b]));
  };

  const filterByPathway = (items: PredictedOption[]) =>
    pathwayFilter === "all" ? items : items.filter((i) => i.exam_pathway === pathwayFilter);

  const safeFiltered = results ? filterByPathway(results.safe) : [];
  const targetFiltered = results ? filterByPathway(results.target) : [];
  const dreamFiltered = results ? filterByPathway(results.dream) : [];

  const renderCard = (item: PredictedOption) => {
    const key = `${item.dte_code}::${item.choice_code}`;
    const isSaved = shortlistedKeys.has(key);
    const isCompared = compareIds.includes(item.dte_code);
    const bucketColors =
      item.bucket === "Safe"
        ? "border-emerald-200 bg-emerald-50 text-emerald-800"
        : item.bucket === "Target"
        ? "border-amber-200 bg-amber-50 text-amber-800"
        : "border-rose-200 bg-rose-50 text-rose-800";

    return (
      <div
        key={`${key}::${item.exam_pathway}::${item.seat_type_matched}`}
        className="rounded-xl border border-slate-200 bg-white p-4 shadow-2xs transition hover:border-slate-300"
      >
        <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div className="flex items-start gap-3">
            <CollegeAvatar
              name={item.college_name}
              dteCode={item.dte_code}
              imageUrl={item.cover_image_url}
              size="md"
            />
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-1.5">
                <span className={`rounded-md border px-2 py-0.5 text-[11px] font-bold ${bucketColors}`}>
                  {item.bucket} · {item.margin_label}
                </span>
                <span className="rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-700">
                  {item.exam_pathway} ({item.seat_type_matched})
                </span>
                {item.newly_autonomous ? (
                  <span className="rounded-md bg-orange-50 px-2 py-0.5 text-[11px] font-semibold text-[#c2410c]">
                    Newly Autonomous ({item.autonomous_since})
                  </span>
                ) : item.autonomous ? (
                  <span className="rounded-md bg-indigo-50 px-2 py-0.5 text-[11px] font-semibold text-[#1e3a8a]">
                    Autonomous
                  </span>
                ) : null}
                {item.momentum_tag === "Rising" && (
                  <span className="inline-flex items-center gap-0.5 rounded-md bg-orange-50 px-2 py-0.5 text-[11px] font-semibold text-[#c2410c]">
                    <TrendingUp className="h-3 w-3" /> Rising
                  </span>
                )}
                {item.momentum_tag === "Falling" && (
                  <span className="inline-flex items-center gap-0.5 rounded-md bg-sky-50 px-2 py-0.5 text-[11px] font-semibold text-sky-800">
                    <TrendingDown className="h-3 w-3" /> Easing
                  </span>
                )}
              </div>

              <h3 className="mt-1.5 text-base font-bold text-slate-900">
                <Link href={`/colleges/${item.dte_code}`} className="hover:text-[#c2410c]">
                  {item.college_name}
                </Link>
              </h3>
              <p className="text-sm font-semibold text-[#1e3a8a]">{item.branch_name}</p>
              <div className="mt-1 flex flex-wrap gap-x-3 gap-y-1 text-xs text-slate-500">
                <span>
                  {item.district} · Code: {item.dte_code}
                </span>
                {item.intake && <span>Intake: {item.intake}{item.tfws_intake ? ` (+${item.tfws_intake} TFWS)` : ""}</span>}
                {item.naac_grade && <span>NAAC {item.naac_grade}</span>}
                {item.nirf_rank && <span>NIRF #{item.nirf_rank}</span>}
              </div>
            </div>
          </div>

          <div className="flex shrink-0 flex-row gap-2 sm:flex-col sm:items-end">
            <div className="rounded-lg bg-slate-50 px-3 py-2 text-left sm:text-right">
              <div className="text-[11px] font-medium text-slate-500">
                {item.expected_cutoff_percentile !== null && item.expected_cutoff_percentile !== undefined
                  ? "Expected Cutoff"
                  : "Expected Closing Rank"}
              </div>
              <div className="text-lg font-extrabold text-slate-900 tabular-nums">
                {item.expected_cutoff_percentile !== null && item.expected_cutoff_percentile !== undefined
                  ? `${item.expected_cutoff_percentile.toFixed(2)}%`
                  : `#${item.expected_cutoff_rank?.toLocaleString()}`}
              </div>
              <div className="text-[11px] text-slate-500 tabular-nums">
                {item.latest_cutoff_percentile !== null && item.latest_cutoff_percentile !== undefined
                  ? `${item.latest_year}: ${item.latest_cutoff_percentile}%${
                      item.previous_cutoff_percentile ? ` · ${item.previous_year}: ${item.previous_cutoff_percentile}%` : ""
                    }`
                  : `${item.latest_year}: CR #${item.latest_cutoff_rank?.toLocaleString()}`}
              </div>
            </div>
          </div>
        </div>

        <div className="mt-3 grid grid-cols-2 gap-2 border-t border-slate-100 pt-3 text-xs sm:grid-cols-4">
          <div>
            <span className="text-slate-500">Annual Fee: </span>
            <span className="font-semibold text-slate-800 tabular-nums">
              {item.fees_per_year ? `₹${item.fees_per_year.toLocaleString("en-IN")}` : t.notAvailable}
            </span>
          </div>
          <div>
            <span className="text-slate-500">Median Pkg: </span>
            <span className="font-semibold text-emerald-700 tabular-nums">
              {item.median_package_lpa ? `₹${item.median_package_lpa} LPA` : t.notAvailable}
            </span>
          </div>
          <div className="col-span-2 text-slate-600">
            <span className="font-semibold text-slate-700">Why this college? </span>
            {item.why_this_college}
          </div>
        </div>

        <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3">
          <div className="flex flex-wrap gap-2">
            <Link
              href={`/colleges/${item.dte_code}`}
              className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-800 hover:bg-slate-100"
            >
              {t.viewProfile}
            </Link>
            <button
              type="button"
              onClick={() => toggleCompareId(item.dte_code)}
              className={`inline-flex items-center gap-1 rounded-lg border px-3 py-1.5 text-xs font-semibold transition ${
                isCompared
                  ? "border-indigo-300 bg-indigo-50 text-[#1e3a8a]"
                  : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              <GitCompare className="h-3.5 w-3.5" />
              <span>{isCompared ? "Comparing" : t.addCompare}</span>
            </button>
            <button
              type="button"
              onClick={() =>
                toggleShortlist({
                  college_id: item.college_id,
                  dte_code: item.dte_code,
                  college_name: item.college_name,
                  city: item.city,
                  district: item.district,
                  branch_name: item.branch_name,
                  choice_code: item.choice_code,
                  bucket: item.bucket,
                  expected_cutoff_percentile: item.expected_cutoff_percentile,
                  fees_per_year: item.fees_per_year,
                  median_package_lpa: item.median_package_lpa,
                  autonomous: item.autonomous,
                })
              }
              className={`inline-flex items-center gap-1 rounded-lg border px-3 py-1.5 text-xs font-semibold transition ${
                isSaved
                  ? "border-orange-300 bg-orange-50 text-[#c2410c]"
                  : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              <Bookmark className="h-3.5 w-3.5" />
              <span>{isSaved ? t.shortlistedBtn : t.shortlistBtn}</span>
            </button>
          </div>

          {item.forecast_next_percentile && (
            <span className="text-[11px] text-slate-500 tabular-nums">
              2027 Est: {item.forecast_next_percentile.toFixed(1)}% ({item.forecast_low?.toFixed(1)}–{item.forecast_high?.toFixed(1)}%)
            </span>
          )}
        </div>
      </div>
    );
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 sm:text-3xl">Engineering College Predictor</h1>
          <p className="mt-1 text-sm text-slate-600">
            Official 2022–2026 State CET Cell CAP &amp; JoSAA cutoffs. Results grouped into Safe, Target, and Dream.
          </p>
        </div>
        <button
          type="button"
          onClick={() => {
            setPcmPercent("72");
            setCetPct("80");
            setJeePct("");
            setJeeRank("");
            setAdvCleared(false);
            setAdvRank("");
            setCategory("OBC");
            setGender("Male");
            setHomeUniv("Home University");
            setSelectedDistricts(["Pune"]);
            setSelectedBranches([]);
            setStep(3);
            runPredict({
              pcm_percent: 72,
              mht_cet_percentile: 80,
              category: "OBC",
              gender: "Male",
              home_university: "Home University",
              districts: ["Pune"],
              branch_groups: [],
              autonomous_only: false,
            });
          }}
          className="self-start rounded-xl border border-indigo-200 bg-indigo-50 px-3.5 py-2 text-xs font-semibold text-[#1e3a8a] hover:bg-indigo-100"
        >
          Load Example: OBC Male · 80% CET · Pune
        </button>
      </div>

      {/* Multi-Step Form */}
      <div className="mt-6 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs sm:p-6">
        <div className="flex items-center gap-2 border-b border-slate-100 pb-4 text-xs font-semibold">
          {[
            { id: 1 as const, title: "1. Exam Scores" },
            { id: 2 as const, title: "2. Category & Quota" },
            { id: 3 as const, title: "3. Cities & Branches" },
          ].map((s) => (
            <button
              key={s.id}
              type="button"
              onClick={() => setStep(s.id)}
              className={`rounded-lg px-3 py-1.5 transition ${
                step === s.id ? "bg-[#1e3a8a] text-white" : "bg-slate-100 text-slate-600 hover:bg-slate-200"
              }`}
            >
              {s.title}
            </button>
          ))}
        </div>

        {step === 1 && (
          <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700">12th Board PCM % *</label>
              <input
                type="number"
                step="0.1"
                min="0"
                max="100"
                value={pcmPercent}
                onChange={(e) => setPcmPercent(e.target.value)}
                className="mt-1.5 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#1e3a8a] focus:outline-none"
                placeholder="e.g. 75"
              />
              <span className="mt-1 block text-[11px] text-slate-500">Min 45% Open / 40% MH Reserved for CAP</span>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">MHT-CET Percentile (PCM)</label>
              <input
                type="number"
                step="0.01"
                min="0"
                max="100"
                value={cetPct}
                onChange={(e) => setCetPct(e.target.value)}
                className="mt-1.5 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#1e3a8a] focus:outline-none"
                placeholder="e.g. 80.5"
              />
              <span className="mt-1 block text-[11px] text-slate-500">Leave blank if using JEE Main only</span>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">JEE Main Percentile (optional)</label>
              <input
                type="number"
                step="0.01"
                min="0"
                max="100"
                value={jeePct}
                onChange={(e) => setJeePct(e.target.value)}
                className="mt-1.5 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#1e3a8a] focus:outline-none"
                placeholder="For All India (AI) CAP seats"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">JEE Main CRL / Category Rank (optional)</label>
              <input
                type="number"
                min="1"
                value={jeeRank}
                onChange={(e) => setJeeRank(e.target.value)}
                className="mt-1.5 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#1e3a8a] focus:outline-none"
                placeholder="For VNIT Nagpur & IIIT Pune/Nagpur"
              />
            </div>

            <div className="sm:col-span-2">
              <label className="flex items-center gap-2 text-xs font-semibold text-slate-700">
                <input
                  type="checkbox"
                  checked={advCleared}
                  onChange={(e) => setAdvCleared(e.target.checked)}
                  className="h-4 w-4 rounded border-slate-300 text-[#c2410c]"
                />
                Cleared JEE Advanced Cutoff? (For IIT Bombay via JoSAA)
              </label>
              {advCleared && (
                <input
                  type="number"
                  min="1"
                  value={advRank}
                  onChange={(e) => setAdvRank(e.target.value)}
                  className="mt-2 w-full max-w-xs rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#1e3a8a] focus:outline-none"
                  placeholder="Enter JEE Advanced Rank"
                />
              )}
            </div>
          </div>
        )}

        {step === 2 && (
          <div className="mt-5 grid gap-5 sm:grid-cols-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700">Admission Category</label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-[#1e3a8a] focus:outline-none"
              >
                {(meta?.categories || [
                  { code: "OPEN", label: "Open / General" },
                  { code: "OBC", label: "OBC" },
                  { code: "EWS", label: "EWS" },
                  { code: "SEBC", label: "SEBC" },
                  { code: "SC", label: "SC" },
                  { code: "ST", label: "ST" },
                  { code: "VJ", label: "VJ / DT (NT-A)" },
                  { code: "NT1", label: "NT-B" },
                  { code: "NT2", label: "NT-C" },
                  { code: "NT3", label: "NT-D" },
                  { code: "SBC", label: "SBC" },
                  { code: "TFWS", label: "TFWS" },
                ]).map((c) => (
                  <option key={c.code} value={c.code}>
                    {c.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Gender (for Ladies reserved seats)</label>
              <div className="mt-1.5 grid grid-cols-2 gap-2">
                {["Male", "Female"].map((g) => (
                  <button
                    key={g}
                    type="button"
                    onClick={() => setGender(g)}
                    className={`rounded-lg border px-3 py-2 text-sm font-semibold ${
                      gender === g
                        ? "border-[#1e3a8a] bg-indigo-50 text-[#1e3a8a]"
                        : "border-slate-300 text-slate-700"
                    }`}
                  >
                    {g}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">University / Candidature Level</label>
              <select
                value={homeUniv}
                onChange={(e) => setHomeUniv(e.target.value)}
                className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-[#1e3a8a] focus:outline-none"
              >
                <option value="Home University">Home University (12th in same university area)</option>
                <option value="Other than Home University">Other than Home University (MH State)</option>
                <option value="Outside Maharashtra">Outside Maharashtra (All India / JoSAA)</option>
              </select>
            </div>
          </div>
        )}

        {step === 3 && (
          <div className="mt-5 space-y-5">
            <div>
              <div className="flex items-center justify-between">
                <label className="text-xs font-semibold text-slate-700">
                  Preferred Cities / Districts (leave empty for All Maharashtra)
                </label>
                {selectedDistricts.length > 0 && (
                  <button
                    type="button"
                    onClick={() => setSelectedDistricts([])}
                    className="text-xs font-semibold text-[#c2410c] hover:underline"
                  >
                    Clear ({selectedDistricts.length})
                  </button>
                )}
              </div>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {["Pune", "Mumbai", "Nagpur", "Nashik", "Thane", "Kolhapur", "Chhatrapati Sambhajinagar", "Sangli", "Amravati", "Solapur", "Raigad", "Ahilyanagar"].map(
                  (d) => (
                    <button
                      key={d}
                      type="button"
                      onClick={() => toggleDistrict(d)}
                      className={`rounded-full border px-3 py-1 text-xs font-semibold transition ${
                        selectedDistricts.includes(d)
                          ? "border-[#c2410c] bg-orange-50 text-[#c2410c]"
                          : "border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100"
                      }`}
                    >
                      {d}
                    </button>
                  )
                )}
              </div>
            </div>

            <div>
              <div className="flex items-center justify-between">
                <label className="text-xs font-semibold text-slate-700">
                  Preferred Branch Groups (optional)
                </label>
                {selectedBranches.length > 0 && (
                  <button
                    type="button"
                    onClick={() => setSelectedBranches([])}
                    className="text-xs font-semibold text-[#c2410c] hover:underline"
                  >
                    Clear
                  </button>
                )}
              </div>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {(meta?.branch_groups.map((b) => b.name) || [
                  "Computer & IT",
                  "AI & Data Science / ML",
                  "Electronics & Telecom",
                  "Mechanical & Production",
                  "Electrical",
                  "Civil",
                  "Robotics & Automation",
                  "Chemical",
                ]).map((b) => (
                  <button
                    key={b}
                    type="button"
                    onClick={() => toggleBranchGroup(b)}
                    className={`rounded-full border px-3 py-1 text-xs font-semibold transition ${
                      selectedBranches.includes(b)
                        ? "border-[#1e3a8a] bg-indigo-50 text-[#1e3a8a]"
                        : "border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100"
                    }`}
                  >
                    {b}
                  </button>
                ))}
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700">Max Annual Fee Budget (₹)</label>
                <input
                  type="number"
                  step="10000"
                  value={maxFees}
                  onChange={(e) => setMaxFees(e.target.value)}
                  placeholder="e.g. 150000"
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#1e3a8a] focus:outline-none"
                />
              </div>
              <label className="flex items-center gap-2 self-end pb-2 text-xs font-semibold text-slate-700">
                <input
                  type="checkbox"
                  checked={autonomousOnly}
                  onChange={(e) => setAutonomousOnly(e.target.checked)}
                  className="h-4 w-4 rounded border-slate-300"
                />
                Autonomous Colleges Only
              </label>
              <label className="flex items-center gap-2 self-end pb-2 text-xs font-semibold text-slate-700">
                <input
                  type="checkbox"
                  checked={hostelRequired}
                  onChange={(e) => setHostelRequired(e.target.checked)}
                  className="h-4 w-4 rounded border-slate-300"
                />
                Prioritize Campus Hostel Info
              </label>
            </div>
          </div>
        )}

        <div className="mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4">
          <div className="flex gap-2">
            {step > 1 && (
              <button
                type="button"
                onClick={() => setStep((s) => (s === 3 ? 2 : 1))}
                className="inline-flex items-center gap-1 rounded-xl border border-slate-300 px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50"
              >
                <ArrowLeft className="h-4 w-4" /> Back
              </button>
            )}
            {step < 3 && (
              <button
                type="button"
                onClick={() => setStep((s) => (s === 1 ? 2 : 3))}
                className="inline-flex items-center gap-1 rounded-xl border border-slate-300 px-4 py-2.5 text-sm font-semibold text-slate-800 hover:bg-slate-50"
              >
                Next Step <ArrowRight className="h-4 w-4" />
              </button>
            )}
          </div>

          <button
            type="button"
            disabled={loading}
            onClick={() => runPredict()}
            className="inline-flex items-center gap-2 rounded-xl bg-[#c2410c] px-6 py-2.5 text-sm font-semibold text-white shadow-xs transition hover:bg-[#9a3412] disabled:opacity-50"
          >
            {loading ? "Predicting..." : "Predict My Colleges"}
            <ArrowRight className="h-4 w-4" />
          </button>
        </div>
      </div>

      {error && (
        <div className="mt-6 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          {error}
        </div>
      )}

      {/* Prediction Results */}
      {results && (
        <div className="mt-8 space-y-6">
          {/* Eligibility Status Banner */}
          <div className="grid gap-3 sm:grid-cols-2">
            <div
              className={`flex items-start gap-2.5 rounded-xl border p-3.5 text-xs ${
                results.eligible_cap
                  ? "border-emerald-200 bg-emerald-50/70 text-emerald-900"
                  : "border-rose-200 bg-rose-50 text-rose-900"
              }`}
            >
              {results.eligible_cap ? (
                <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-700 mt-0.5" />
              ) : (
                <AlertCircle className="h-4 w-4 shrink-0 text-rose-700 mt-0.5" />
              )}
              <div>
                <div className="font-bold">State CET Cell CAP Eligibility</div>
                <div className="mt-0.5">{results.cap_eligibility_reason}</div>
              </div>
            </div>

            <div
              className={`flex items-start gap-2.5 rounded-xl border p-3.5 text-xs ${
                results.eligible_josaa
                  ? "border-indigo-200 bg-indigo-50/70 text-indigo-950"
                  : "border-slate-200 bg-slate-50 text-slate-700"
              }`}
            >
              <CheckCircle2 className="h-4 w-4 shrink-0 text-[#1e3a8a] mt-0.5" />
              <div>
                <div className="font-bold">JoSAA (IIT Bombay / VNIT / IIITs)</div>
                <div className="mt-0.5">{results.josaa_eligibility_reason}</div>
              </div>
            </div>
          </div>

          {/* AI Admission Advisor Trigger */}
          <div className="rounded-xl border border-slate-200 bg-white p-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="text-sm font-bold text-slate-900 flex items-center gap-1.5">
                  <Sparkles className="h-4 w-4 text-[#c2410c]" />
                  CAP Option-Form Strategy Guidance
                </div>
                <p className="text-xs text-slate-500">
                  Get a concise preference-order tip grounded in your matched colleges above.
                </p>
              </div>
              <button
                type="button"
                onClick={askAdvisor}
                disabled={advisorLoading}
                className="rounded-lg border border-orange-200 bg-orange-50 px-3.5 py-2 text-xs font-semibold text-[#c2410c] hover:bg-orange-100 disabled:opacity-50"
              >
                {advisorLoading ? "Generating..." : advisorText ? "Refresh Advice" : "Generate CAP Strategy"}
              </button>
            </div>
            {advisorText && (
              <div className="mt-3 rounded-lg border border-slate-100 bg-slate-50 p-3.5 text-xs leading-relaxed text-slate-800 whitespace-pre-line">
                {advisorText}
                {advisorSource && <div className="mt-2 text-[10px] font-semibold text-slate-500">Source: {advisorSource}</div>}
              </div>
            )}
          </div>

          {/* Group Tabs & Pathway Filter */}
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap gap-2">
              {[
                { key: "all" as const, label: `All (${results.total_matched})` },
                { key: "Safe" as const, label: `Safe (${safeFiltered.length})`, cls: "text-emerald-800" },
                { key: "Target" as const, label: `Target (${targetFiltered.length})`, cls: "text-amber-800" },
                { key: "Dream" as const, label: `Dream (${dreamFiltered.length})`, cls: "text-rose-800" },
              ].map((tab) => (
                <button
                  key={tab.key}
                  type="button"
                  onClick={() => setActiveTab(tab.key)}
                  className={`rounded-xl border px-3.5 py-2 text-xs font-bold transition ${
                    activeTab === tab.key
                      ? "border-slate-900 bg-slate-900 text-white"
                      : `border-slate-200 bg-white ${tab.cls || "text-slate-700"} hover:bg-slate-50`
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            <div className="flex items-center gap-2 text-xs">
              <SlidersHorizontal className="h-3.5 w-3.5 text-slate-500" />
              <select
                value={pathwayFilter}
                onChange={(e) => setPathwayFilter(e.target.value)}
                className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700"
              >
                <option value="all">All Pathways</option>
                <option value="MHT-CET CAP">MHT-CET CAP</option>
                <option value="JEE Main CAP (All India)">JEE Main CAP (AI)</option>
                <option value="JEE Main JoSAA">JEE Main JoSAA</option>
                <option value="JEE Advanced JoSAA">JEE Advanced JoSAA</option>
              </select>
            </div>
          </div>

          {results.total_matched === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center">
              <div className="text-base font-bold text-slate-800">No colleges matched these filters</div>
              <p className="mt-1 text-sm text-slate-500">
                Try clearing district or branch filters, raising your fee budget, or verifying your percentile/category.
              </p>
            </div>
          ) : (
            <div className="space-y-8">
              {(activeTab === "all" || activeTab === "Target") && targetFiltered.length > 0 && (
                <section>
                  <h2 className="mb-3 flex items-center gap-2 text-base font-bold text-amber-900">
                    <span className="h-2.5 w-2.5 rounded-full bg-amber-500" />
                    Target Options — Realistic Match (±3.0 %ile) · Showing {Math.min(targetFiltered.length, 40)} of {targetFiltered.length}
                  </h2>
                  <div className="space-y-3">{targetFiltered.slice(0, 40).map(renderCard)}</div>
                </section>
              )}

              {(activeTab === "all" || activeTab === "Safe") && safeFiltered.length > 0 && (
                <section>
                  <h2 className="mb-3 flex items-center gap-2 text-base font-bold text-emerald-900">
                    <span className="h-2.5 w-2.5 rounded-full bg-emerald-600" />
                    Safe Options — High Admission Chance (≥ +3.0 %ile) · Showing {Math.min(safeFiltered.length, 40)} of {safeFiltered.length}
                  </h2>
                  <div className="space-y-3">{safeFiltered.slice(0, 40).map(renderCard)}</div>
                </section>
              )}

              {(activeTab === "all" || activeTab === "Dream") && dreamFiltered.length > 0 && (
                <section>
                  <h2 className="mb-3 flex items-center gap-2 text-base font-bold text-rose-900">
                    <span className="h-2.5 w-2.5 rounded-full bg-rose-600" />
                    Dream Options — Reach Choices (-3.0 to -8.0 %ile) · Showing {Math.min(dreamFiltered.length, 40)} of {dreamFiltered.length}
                  </h2>
                  <div className="space-y-3">{dreamFiltered.slice(0, 40).map(renderCard)}</div>
                </section>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default function PredictPage() {
  return (
    <Suspense fallback={<div className="mx-auto max-w-7xl px-4 py-12 text-sm text-slate-500">Loading predictor...</div>}>
      <PredictorInner />
    </Suspense>
  );
}
