"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Bookmark, Compass, GitCompare, GraduationCap, Menu, Sparkles, Trophy, X } from "lucide-react";
import { useApp } from "./AppContext";

export function Navbar() {
  const pathname = usePathname();
  const { lang, setLang, t, shortlistCount, compareCount } = useApp();
  const [open, setOpen] = useState(false);

  const navLinks = [
    { href: "/", label: t.navHome, icon: Compass },
    { href: "/predict", label: t.navPredict, icon: GraduationCap },
    { href: "/colleges", label: t.navColleges, icon: null },
    { href: "/rankings", label: t.navRankings, icon: Trophy },
    { href: "/insights", label: t.navInsights, icon: Sparkles },
    { href: "/compare", label: t.navCompare, icon: GitCompare, badge: compareCount },
    { href: "/shortlist", label: t.navShortlist, icon: Bookmark, badge: shortlistCount },
    { href: "/about", label: t.navAbout, icon: null },
  ];

  return (
    <header className="no-print sticky top-0 z-40 border-b border-slate-200 bg-white/95 backdrop-blur">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6">
        <Link href="/" className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#1e3a8a] text-white font-bold text-sm tracking-tight">
            ME
          </div>
          <div>
            <div className="text-sm font-bold leading-tight text-slate-900 sm:text-base">{t.brandTitle}</div>
            <div className="text-[11px] font-medium text-slate-500">{t.brandSub}</div>
          </div>
        </Link>

        <nav className="hidden items-center gap-1 lg:flex">
          {navLinks.map((item) => {
            const active = item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-sm font-medium transition-colors ${
                  active
                    ? "bg-orange-50 text-[#c2410c] font-semibold"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`}
              >
                <span>{item.label}</span>
                {item.badge !== undefined && item.badge > 0 && (
                  <span className="rounded-full bg-[#1e3a8a] px-1.5 py-0.5 text-[10px] font-bold text-white tabular-nums">
                    {item.badge}
                  </span>
                )}
              </Link>
            );
          })}
        </nav>

        <div className="flex items-center gap-2">
          <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5 text-xs font-semibold">
            <button
              type="button"
              onClick={() => setLang("en")}
              className={`rounded-md px-2 py-1 transition ${
                lang === "en" ? "bg-white text-slate-900 shadow-xs" : "text-slate-500 hover:text-slate-800"
              }`}
            >
              EN
            </button>
            <button
              type="button"
              onClick={() => setLang("mr")}
              className={`rounded-md px-2 py-1 transition ${
                lang === "mr" ? "bg-white text-slate-900 shadow-xs" : "text-slate-500 hover:text-slate-800"
              }`}
            >
              मराठी
            </button>
          </div>

          <button
            type="button"
            aria-label="Toggle Menu"
            onClick={() => setOpen((v) => !v)}
            className="inline-flex items-center justify-center rounded-lg border border-slate-200 p-2 text-slate-700 hover:bg-slate-100 lg:hidden"
          >
            {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>

      {open && (
        <div className="border-t border-slate-200 bg-white px-4 py-3 lg:hidden">
          <div className="grid grid-cols-2 gap-2">
            {navLinks.map((item) => {
              const active = item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setOpen(false)}
                  className={`flex items-center justify-between rounded-lg border px-3 py-2 text-sm font-medium ${
                    active ? "border-orange-200 bg-orange-50 text-[#c2410c]" : "border-slate-200 text-slate-700"
                  }`}
                >
                  <span>{item.label}</span>
                  {item.badge !== undefined && item.badge > 0 && (
                    <span className="rounded-full bg-[#1e3a8a] px-1.5 py-0.5 text-[10px] font-bold text-white">
                      {item.badge}
                    </span>
                  )}
                </Link>
              );
            })}
          </div>
        </div>
      )}
    </header>
  );
}
