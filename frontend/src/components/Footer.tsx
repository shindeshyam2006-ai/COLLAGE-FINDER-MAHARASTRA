"use client";

import React from "react";
import Link from "next/link";
import { useApp } from "./AppContext";

export function Footer() {
  const { t } = useApp();
  return (
    <footer className="no-print mt-16 border-t border-slate-200 bg-white">
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
        <div className="rounded-xl border border-amber-200 bg-amber-50/70 px-4 py-3 text-xs leading-relaxed text-amber-950">
          <span className="font-semibold">Official Verification Disclaimer: </span>
          {t.disclaimer}
        </div>
        <div className="mt-6 flex flex-col justify-between gap-4 text-xs text-slate-500 sm:flex-row sm:items-center">
          <div>
            Data sources: State CET Cell Maharashtra CAP (2022–2026), JoSAA Official OR/CR (2022–2026), MahaFRA Approved Fees (2026–27), &amp; NIRF MoE Reports.
          </div>
          <div className="flex flex-wrap gap-4 font-medium text-slate-600">
            <a href="https://cetcell.mahacet.org/" target="_blank" rel="noreferrer" className="hover:text-[#c2410c]">
              mahacet.org
            </a>
            <a href="https://josaa.admissions.nic.in/" target="_blank" rel="noreferrer" className="hover:text-[#c2410c]">
              josaa.nic.in
            </a>
            <a href="https://ay26-27.mahafraportal.org/ssi_prp_25/outer.php?q=fee_search_report" target="_blank" rel="noreferrer" className="hover:text-[#c2410c]">
              MahaFRA Fees
            </a>
            <Link href="/about" className="hover:text-[#c2410c]">
              Methodology
            </Link>
          </div>
        </div>
      </div>
    </footer>
  );
}
