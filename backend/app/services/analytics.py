import math
from typing import Optional
from app.schemas import BranchForecast


def linear_trend_forecast_percentile(
    points: list[tuple[int, float]], target_year: int = 2027
) -> Optional[BranchForecast]:
    """
    Computes an explainable weighted linear regression forecast with residual uncertainty band
    for closing percentiles across historical years (e.g. 2022-2026).
    """
    if not points:
        return None
    pts = sorted(points, key=lambda x: x[0])
    n = len(pts)
    if n == 1:
        y0 = pts[0][1]
        return BranchForecast(
            method="Single-Year Carry-Forward (1 historical point)",
            next_year=target_year,
            predicted_percentile=round(y0, 2),
            low_percentile=round(max(0.0, y0 - 2.5), 2),
            high_percentile=round(min(100.0, y0 + 2.5), 2),
        )

    xs = [float(p[0]) for p in pts]
    ys = [float(p[1]) for p in pts]
    # Recency weights: newer years carry slightly more weight
    ws = [1.0 + 0.35 * idx for idx in range(n)]
    w_sum = sum(ws)
    x_bar = sum(w * x for w, x in zip(ws, xs)) / w_sum
    y_bar = sum(w * y for w, y in zip(ws, ys)) / w_sum

    denom = sum(w * (x - x_bar) ** 2 for w, x in zip(ws, xs))
    slope = sum(w * (x - x_bar) * (y - y_bar) for w, x, y in zip(ws, xs, ys)) / denom if denom > 0 else 0.0
    # Damp slope slightly so long-term linear extrapolation stays realistic
    slope = max(-4.0, min(4.0, slope * 0.75))
    intercept = y_bar - slope * x_bar

    pred = max(0.0, min(99.99, intercept + slope * target_year))
    residuals = [abs(y - (intercept + slope * x)) for x, y in zip(xs, ys)]
    std_err = math.sqrt(sum(r ** 2 for r in residuals) / max(1, n - 1)) if n > 2 else max(residuals + [1.2])
    band = max(1.0, min(6.0, std_err * 1.35))

    return BranchForecast(
        method="Weighted Linear Trend Regression (2022-2026)",
        next_year=target_year,
        predicted_percentile=round(pred, 2),
        low_percentile=round(max(0.0, pred - band), 2),
        high_percentile=round(min(100.0, pred + band), 2),
    )


def linear_trend_forecast_rank(
    points: list[tuple[int, int]], target_year: int = 2027
) -> Optional[BranchForecast]:
    """Computes an explainable weighted linear trend forecast for JoSAA closing ranks."""
    if not points:
        return None
    pts = sorted(points, key=lambda x: x[0])
    n = len(pts)
    if n == 1:
        r0 = pts[0][1]
        margin = max(20, int(r0 * 0.12))
        return BranchForecast(
            method="Single-Year Carry-Forward (1 historical point)",
            next_year=target_year,
            predicted_rank=r0,
            low_rank=max(1, r0 - margin),
            high_rank=r0 + margin,
        )

    xs = [float(p[0]) for p in pts]
    ys = [float(p[1]) for p in pts]
    ws = [1.0 + 0.35 * idx for idx in range(n)]
    w_sum = sum(ws)
    x_bar = sum(w * x for w, x in zip(ws, xs)) / w_sum
    y_bar = sum(w * y for w, y in zip(ws, ys)) / w_sum

    denom = sum(w * (x - x_bar) ** 2 for w, x in zip(ws, xs))
    slope = (sum(w * (x - x_bar) * (y - y_bar) for w, x, y in zip(ws, xs, ys)) / denom) * 0.7 if denom > 0 else 0.0
    intercept = y_bar - slope * x_bar
    pred = max(1, int(round(intercept + slope * target_year)))

    residuals = [abs(y - (intercept + slope * x)) for x, y in zip(xs, ys)]
    band = max(max(15, int(pred * 0.08)), int(sum(residuals) / len(residuals) * 1.3))

    return BranchForecast(
        method="Weighted Linear Rank Trend (2022-2026)",
        next_year=target_year,
        predicted_rank=pred,
        low_rank=max(1, pred - band),
        high_rank=pred + band,
    )
