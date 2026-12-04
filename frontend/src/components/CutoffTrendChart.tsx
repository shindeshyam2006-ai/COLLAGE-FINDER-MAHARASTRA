"use client";

import React from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { BranchForecast, TrendPoint } from "@/lib/types";

export function CutoffTrendChart({
  points,
  forecast,
  branchName,
}: {
  points: TrendPoint[];
  forecast?: BranchForecast | null;
  branchName: string;
}) {
  if (!points || points.length === 0) {
    return (
      <div className="rounded-lg border border-dashed border-slate-200 bg-slate-50 p-4 text-xs text-slate-500">
        No multi-year trend history available for {branchName}.
      </div>
    );
  }

  const isRankMode = points.every((p) => p.closing_percentile === null || p.closing_percentile === undefined);

  const data = points.map((p) => ({
    year: String(p.year),
    actual: isRankMode ? p.closing_rank : p.closing_percentile,
    seat: p.seat_type,
    round: p.cap_round ? `R${p.cap_round}` : "",
  }));

  if (forecast) {
    const fcVal = isRankMode ? forecast.predicted_rank : forecast.predicted_percentile;
    if (fcVal !== null && fcVal !== undefined) {
      data.push({
        year: `${forecast.next_year} (Est.)`,
        actual: fcVal,
        seat: "Estimate",
        round: "",
      });
    }
  }

  return (
    <div className="w-full">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2 text-xs">
        <span className="font-semibold text-slate-700">{branchName}</span>
        {forecast && (
          <span className="rounded-md bg-orange-50 px-2 py-0.5 font-medium text-[#c2410c]">
            {forecast.next_year} Estimate:{" "}
            {isRankMode
              ? `Rank ${forecast.predicted_rank?.toLocaleString()} (${forecast.low_rank?.toLocaleString()}–${forecast.high_rank?.toLocaleString()})`
              : `${forecast.predicted_percentile?.toFixed(2)}% (${forecast.low_percentile?.toFixed(1)}–${forecast.high_percentile?.toFixed(1)}%)`}
          </span>
        )}
      </div>
      <div className="h-52 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 8, right: 16, left: 0, bottom: 4 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="year" tick={{ fontSize: 11, fill: "#475569" }} />
            <YAxis
              reversed={isRankMode}
              domain={isRankMode ? ["auto", "auto"] : ["dataMin - 2", 100]}
              tick={{ fontSize: 11, fill: "#475569" }}
              width={48}
            />
            <Tooltip
              contentStyle={{ fontSize: "12px", borderRadius: "8px", borderColor: "#cbd5e1" }}
              formatter={(value: unknown) => [
                isRankMode ? `Rank ${Number(value).toLocaleString()}` : `${Number(value).toFixed(2)}%`,
                "Closing Cutoff",
              ]}
            />
            {forecast && (
              <ReferenceLine x={`${forecast.next_year} (Est.)`} stroke="#c2410c" strokeDasharray="4 4" />
            )}
            <Line
              type="monotone"
              dataKey="actual"
              stroke="#1e3a8a"
              strokeWidth={2.5}
              dot={{ r: 4, fill: "#1e3a8a" }}
              activeDot={{ r: 6, fill: "#c2410c" }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
      {forecast && (
        <p className="mt-1 text-[11px] text-slate-500">
          Method: {forecast.method}. <span className="font-medium text-amber-800">{forecast.disclaimer}</span>
        </p>
      )}
    </div>
  );
}
