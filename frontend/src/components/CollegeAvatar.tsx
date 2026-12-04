"use client";

import React, { useState } from "react";

function getInitials(name: string): string {
  const stop = new Set(["of", "and", "for", "the", "in", "engineering", "technology", "institute", "college", "society", "trust", "trust's"]);
  const words = name
    .replace(/[^a-zA-Z0-9 ]/g, " ")
    .split(/\s+/)
    .filter((w) => w.length > 0 && !stop.has(w.toLowerCase()));
  const picked = (words.length >= 2 ? words : name.split(/\s+/)).slice(0, 2);
  return picked.map((w) => w[0]?.toUpperCase() || "").join("") || "ME";
}

const PALETTES = [
  "bg-slate-800 text-amber-50",
  "bg-indigo-900 text-indigo-50",
  "bg-emerald-900 text-emerald-50",
  "bg-amber-900 text-amber-50",
  "bg-rose-900 text-rose-50",
  "bg-sky-900 text-sky-50",
];

export function CollegeAvatar({
  name,
  dteCode,
  imageUrl,
  size = "md",
}: {
  name: string;
  dteCode: string;
  imageUrl?: string | null;
  size?: "sm" | "md" | "lg";
}) {
  const [imgErr, setImgErr] = useState(false);
  const initials = getInitials(name);
  const hash = dteCode.split("").reduce((a, c) => a + c.charCodeAt(0), 0);
  const colorCls = PALETTES[hash % PALETTES.length];
  const dims =
    size === "sm"
      ? "h-10 w-10 text-xs rounded-lg"
      : size === "lg"
      ? "h-20 w-20 text-xl rounded-2xl"
      : "h-12 w-12 text-sm rounded-xl";

  if (imageUrl && !imgErr) {
    return (
      <img
        src={imageUrl}
        alt={`${name} campus`}
        loading="lazy"
        onError={() => setImgErr(true)}
        className={`${dims} shrink-0 border border-slate-200 object-cover bg-slate-100`}
      />
    );
  }

  return (
    <div
      aria-label={`${name} initials`}
      className={`${dims} ${colorCls} shrink-0 flex items-center justify-center font-bold tracking-wider shadow-xs`}
    >
      {initials}
    </div>
  );
}
