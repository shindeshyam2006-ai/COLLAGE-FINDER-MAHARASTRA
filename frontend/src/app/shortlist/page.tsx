"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { CheckSquare, FileCheck2, Printer, Square, Trash2 } from "lucide-react";
import {
  getDocChecklistState,
  getShortlist,
  removeShortlist,
  setDocChecked,
  type ShortlistItem,
} from "@/lib/storage";

const CAP_DOCUMENTS = [
  { id: "ssc", label: "10th (SSC) Marksheet & Passing Certificate", req: "All Students" },
  { id: "hsc", label: "12th (HSC) Marksheet (PCM >= 45% Open / 40% MH Reserved)", req: "All Students" },
  { id: "cet_jee", label: "MHT-CET 2026 / JEE Main / JEE Advanced Scorecard", req: "All Students" },
  { id: "lc", label: "School / College Leaving Certificate (LC / TC)", req: "All Students" },
  { id: "domicile", label: "Maharashtra Domicile / Nationality / Birth Certificate", req: "MH Candidature" },
  { id: "caste", label: "Caste Certificate (Competent Authority, Maharashtra)", req: "OBC / SC / ST / VJNT / SBC / SEBC" },
  { id: "validity", label: "Caste Validity Certificate (mandatory for reserved seat confirmation)", req: "OBC / SC / ST / VJNT / SBC / SEBC" },
  { id: "ncl", label: "Non-Creamy Layer (NCL) Certificate (valid up to 31 March next year)", req: "OBC / VJNT / SBC / SEBC (Not SC/ST)" },
  { id: "ews", label: "EWS Eligibility Certificate (Maharashtra Format)", req: "EWS" },
  { id: "income", label: "Annual Family Income Certificate (< ₹8 Lakh from Tahsildar)", req: "TFWS / EBC Scholarship" },
  { id: "aadhaar", label: "Aadhaar Card + APAAR ID / DigiLocker Verification", req: "All Students" },
];

export default function ShortlistPage() {
  const [items, setItems] = useState<ShortlistItem[]>([]);
  const [checkedDocs, setCheckedDocs] = useState<Record<string, boolean>>({});

  useEffect(() => {
    const sync = () => setItems(getShortlist());
    sync();
    setCheckedDocs(getDocChecklistState());
    window.addEventListener("maha-storage-change", sync);
    return () => window.removeEventListener("maha-storage-change", sync);
  }, []);

  const readyCount = CAP_DOCUMENTS.filter((d) => checkedDocs[d.id]).length;

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 sm:text-3xl">
            My CAP Option Shortlist &amp; Document Checklist
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Saved locally in your browser (no login needed). Print or save as PDF for CAP option form filling.
          </p>
        </div>

        <button
          type="button"
          onClick={() => window.print()}
          className="no-print inline-flex items-center gap-2 self-start rounded-xl bg-[#1e3a8a] px-4 py-2.5 text-xs font-semibold text-white shadow-xs hover:bg-indigo-900"
        >
          <Printer className="h-4 w-4" />
          Export / Print PDF
        </button>
      </div>

      {/* Saved Shortlist */}
      <section className="mt-6 rounded-2xl border border-slate-200 bg-white p-5 sm:p-6">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold text-slate-900">Saved Colleges &amp; Branches ({items.length})</h2>
          <Link href="/predict" className="no-print text-xs font-semibold text-[#c2410c] hover:underline">
            + Add from Predictor
          </Link>
        </div>

        {items.length === 0 ? (
          <div className="mt-4 rounded-xl border border-dashed border-slate-300 bg-slate-50 p-8 text-center text-sm text-slate-600">
            Your shortlist is empty. Run the{" "}
            <Link href="/predict" className="font-semibold text-[#c2410c] underline">
              Predictor
            </Link>{" "}
            or browse{" "}
            <Link href="/colleges" className="font-semibold text-[#1e3a8a] underline">
              Colleges
            </Link>{" "}
            and click Shortlist to build your option list.
          </div>
        ) : (
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500">
                  <th className="py-2.5 pr-3 font-semibold">#</th>
                  <th className="py-2.5 pr-3 font-semibold">Code</th>
                  <th className="py-2.5 pr-3 font-semibold">College &amp; Branch</th>
                  <th className="py-2.5 pr-3 font-semibold">District</th>
                  <th className="py-2.5 pr-3 font-semibold">Group</th>
                  <th className="py-2.5 pr-3 font-semibold">Expected Cutoff</th>
                  <th className="py-2.5 pr-3 font-semibold">Fee / yr</th>
                  <th className="no-print py-2.5 font-semibold">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {items.map((it, idx) => (
                  <tr key={`${it.dte_code}::${it.choice_code || idx}`} className="print-break-inside">
                    <td className="py-3 pr-3 font-bold text-slate-500 tabular-nums">{idx + 1}</td>
                    <td className="py-3 pr-3 font-mono text-[11px] text-[#1e3a8a]">
                      {it.choice_code || it.dte_code}
                    </td>
                    <td className="py-3 pr-3">
                      <Link href={`/colleges/${it.dte_code}`} className="font-bold text-slate-900 hover:text-[#c2410c]">
                        {it.college_name}
                      </Link>
                      {it.branch_name && <div className="text-slate-600">{it.branch_name}</div>}
                    </td>
                    <td className="py-3 pr-3 text-slate-600">{it.district || "—"}</td>
                    <td className="py-3 pr-3">
                      {it.bucket ? (
                        <span
                          className={`rounded px-2 py-0.5 text-[11px] font-bold ${
                            it.bucket === "Safe"
                              ? "bg-emerald-50 text-emerald-800"
                              : it.bucket === "Target"
                              ? "bg-amber-50 text-amber-800"
                              : "bg-rose-50 text-rose-800"
                          }`}
                        >
                          {it.bucket}
                        </span>
                      ) : (
                        "—"
                      )}
                    </td>
                    <td className="py-3 pr-3 font-semibold tabular-nums">
                      {it.expected_cutoff_percentile ? `${it.expected_cutoff_percentile.toFixed(2)}%` : "—"}
                    </td>
                    <td className="py-3 pr-3 tabular-nums">
                      {it.fees_per_year ? `₹${it.fees_per_year.toLocaleString("en-IN")}` : "N/A"}
                    </td>
                    <td className="no-print py-3">
                      <button
                        type="button"
                        onClick={() => removeShortlist(it.dte_code, it.choice_code)}
                        className="rounded p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                        title="Remove"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Interactive Document Checklist */}
      <section className="mt-8 rounded-2xl border border-slate-200 bg-white p-5 sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <FileCheck2 className="h-5 w-5 text-emerald-700" />
            <h2 className="text-lg font-bold text-slate-900">Maharashtra CAP Document Readiness Checklist</h2>
          </div>
          <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-bold text-emerald-800 tabular-nums">
            {readyCount} / {CAP_DOCUMENTS.length} Ready
          </span>
        </div>
        <p className="mt-1 text-xs text-slate-500">
          Keep originals and scanned PDFs ready before CAP Scrutiny Center (e-Scrutiny / Physical Scrutiny) verification.
        </p>

        <div className="mt-4 divide-y divide-slate-100">
          {CAP_DOCUMENTS.map((doc) => {
            const checked = !!checkedDocs[doc.id];
            return (
              <button
                key={doc.id}
                type="button"
                onClick={() => setCheckedDocs(setDocChecked(doc.id, !checked))}
                className="flex w-full items-center justify-between gap-3 py-3 text-left transition hover:bg-slate-50 px-2 rounded-lg"
              >
                <div className="flex items-start gap-3">
                  {checked ? (
                    <CheckSquare className="h-5 w-5 shrink-0 text-emerald-700" />
                  ) : (
                    <Square className="h-5 w-5 shrink-0 text-slate-400" />
                  )}
                  <div>
                    <div className={`text-sm font-semibold ${checked ? "text-slate-500 line-through" : "text-slate-900"}`}>
                      {doc.label}
                    </div>
                    <div className="text-xs text-slate-500">Required for: {doc.req}</div>
                  </div>
                </div>
                <span
                  className={`shrink-0 rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                    checked ? "bg-emerald-50 text-emerald-800" : "bg-amber-50 text-amber-800"
                  }`}
                >
                  {checked ? "Ready" : "Pending"}
                </span>
              </button>
            );
          })}
        </div>
      </section>
    </div>
  );
}
