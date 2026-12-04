"use client";

import React from "react";
import Link from "next/link";

export default function AboutPage() {
  return (
    <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6">
      <h1 className="text-2xl font-extrabold text-slate-900 sm:text-3xl">
        How It Works, Data Sources &amp; Methodology
      </h1>
      <p className="mt-2 text-sm text-slate-600">
        Transparency is critical when students make admission decisions. Here is exactly where every number comes from and how predictions are calculated.
      </p>

      <div className="mt-8 space-y-6">
        <section className="rounded-2xl border border-slate-200 bg-white p-6">
          <h2 className="text-base font-bold text-slate-900">1. Official Data Sources (Zero Invented Cutoffs)</h2>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-slate-700">
            <li>
              <strong>State CET Cell Maharashtra (2023–2026):</strong> All CAP Round I–IV official MH (Maharashtra State) and AI (All India / JEE Main) cutoff PDFs, plus 2024–2026 institute summary directories (`fe2026.mahacet.org`).
            </li>
            <li>
              <strong>2022 Baseline CAP Data:</strong> Historical 2022 CAP allotment dataset (`notcostheta/engineering-colleges-in-maharashtra`, 104,345 records) used to complete the 5-year 2022–2026 trend line.
            </li>
            <li>
              <strong>JoSAA Official Opening &amp; Closing Ranks (2022–2026):</strong> Directly collected from `josaa.admissions.nic.in` for IIT Bombay (JEE Advanced), VNIT Nagpur, IIIT Pune, and IIIT Nagpur (JEE Main).
            </li>
            <li>
              <strong>Maharashtra Fees Regulating Authority (MahaFRA 2026–27):</strong> Approved tuition &amp; development fees for unaided Maharashtra colleges (`mahafraportal.org`), plus official fee circulars for Govt/INI colleges.
            </li>
            <li>
              <strong>NIRF &amp; NAAC Disclosures:</strong> NIRF 2025 Engineering Rankings and official UG 4-Year placement reports (median salary displayed first, never inflated averages). Missing data is explicitly labeled <em>Not available</em>.
            </li>
          </ul>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-6">
          <h2 className="text-base font-bold text-slate-900">2. Prediction &amp; Safe / Target / Dream Formula</h2>
          <div className="mt-3 space-y-2 text-sm text-slate-700">
            <p>
              <strong>Eligibility Check:</strong> Enforced directly from Section 7(A)(1) of the <em>CET Cell Information Brochure 2026-27</em> (minimum 45% in 12th PCM for Open / Outside Maharashtra, 40% for Maharashtra Reserved/EWS/PwD; non-zero CET/JEE score). JoSAA checks the standard 75% (65% SC/ST) board rule.
            </p>
            <p>
              <strong>Expected Cutoff:</strong> For each eligible seat category (`GOBCH`, `GOBCS`, `LOPENH`, `TFWS`, `EWS`, `AI`, etc.), we compute <strong>60% × latest year + 40% × previous year</strong>. When a college recently gained Autonomy and switched from Home University (`*H`) to State Level (`*S`), the prior year is stitched seamlessly.
            </p>
            <p>
              <strong>Buckets:</strong> For MHT-CET / JEE Main CAP percentiles, <strong>Safe</strong> = ≥ +3.0 pts above expected cutoff; <strong>Target</strong> = within ±3.0 pts; <strong>Dream</strong> = 3.0 to 8.0 pts below expected cutoff. For JoSAA ranks, rank ratio `student_rank / expected_CR` uses ≤ 0.90 (Safe), ≤ 1.15 (Target), ≤ 1.45 (Dream).
            </p>
          </div>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-6">
          <h2 className="text-base font-bold text-slate-900">3. 5-Year Trend Forecast &amp; Hidden Factors</h2>
          <p className="mt-2 text-sm text-slate-700">
            Branch charts show real 2022–2026 closing cutoffs alongside a damped, recency-weighted linear regression estimate for 2027 with a residual confidence band. Forecasts are statistical estimates only — actual cutoffs vary with seat intake, exam difficulty, and autonomy changes.
          </p>
          <p className="mt-2 text-sm text-slate-700">
            <strong>Autonomy Radar:</strong> Comparing CET Cell institute directories from 2024, 2025, and 2026 automatically flags colleges that newly became Autonomous (64 colleges across 2025–2026), which often experience rising cutoffs when shifting to 100% State Level quota.
          </p>
        </section>

        <div className="flex gap-3">
          <Link href="/predict" className="rounded-xl bg-[#c2410c] px-5 py-2.5 text-sm font-semibold text-white hover:bg-[#9a3412]">
            Try the Predictor
          </Link>
          <Link href="/insights" className="rounded-xl border border-slate-300 bg-white px-5 py-2.5 text-sm font-semibold text-slate-800 hover:bg-slate-50">
            Explore Autonomy Radar
          </Link>
        </div>
      </div>
    </div>
  );
}
