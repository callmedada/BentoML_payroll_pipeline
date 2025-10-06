from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Iterable, List, Optional, Tuple

import numpy as np
from astropy.timeseries import LombScargle
from astropy.stats import rayleightest

from .utils import datetimes_to_days_since_start


@dataclass
class PeriodicityResult:
    period_days: Optional[float]
    lomb_power: Optional[float]
    rayleigh_pvalue: Optional[float]
    interval_mode_days: Optional[int]


def compute_intervals_mode_days(times: List[datetime], bucket: float = 1.0) -> Optional[int]:
    if len(times) < 2:
        return None
    times_sorted = sorted(times)
    deltas = np.diff([t.timestamp() for t in times_sorted]) / 86400.0
    if len(deltas) == 0:
        return None
    # 桶化以抗噪
    buckets = np.round(deltas / bucket) * bucket
    values, counts = np.unique(buckets, return_counts=True)
    idx = int(np.argmax(counts))
    mode_val = values[idx]
    return int(round(float(mode_val)))


def search_lomb_scargle_period(
    times: List[datetime], values: Optional[Iterable[float]] = None,
    min_days: float = 7.0, max_days: float = 60.0, oversampling: int = 5
) -> Tuple[Optional[float], Optional[float]]:
    if len(times) < 3:
        return None, None
    t_days = datetimes_to_days_since_start(times)
    if t_days.size < 3:
        return None, None
    y = np.ones_like(t_days) if values is None else np.array(list(values), dtype=float)
    # 频率网格
    f_min, f_max = 1.0 / max_days, 1.0 / min_days
    n_freq = max(256, int(oversampling * (f_max - f_min) * (t_days.max() - t_days.min() + 1)))
    freqs = np.linspace(f_min, f_max, n_freq)
    ls = LombScargle(t_days, y)
    power = ls.power(freqs)
    if power.size == 0:
        return None, None
    k = int(np.argmax(power))
    best_freq = float(freqs[k])
    best_power = float(power[k])
    best_period = 1.0 / best_freq if best_freq > 0 else None
    return best_period, best_power


def rayleigh_pvalue_for_period(times: List[datetime], period_days: float) -> Optional[float]:
    if len(times) < 3 or not period_days or period_days <= 0:
        return None
    t_days = datetimes_to_days_since_start(times)
    if t_days.size < 3:
        return None
    phases = (t_days % period_days) / period_days  # [0,1)
    angles = 2.0 * np.pi * phases  # 转换为弧度
    pval = float(rayleightest(angles))
    return pval


def analyze_periodicity(
    times: List[datetime], values: Optional[Iterable[float]] = None,
    min_days: float = 7.0, max_days: float = 60.0
) -> PeriodicityResult:
    # Lomb-Scargle 搜索
    best_period, best_power = search_lomb_scargle_period(
        times, values=values, min_days=min_days, max_days=max_days
    )
    # Rayleigh 针对候选期（弧度）
    pval = rayleigh_pvalue_for_period(times, best_period) if best_period else None
    # 间隔众数
    mode_days = compute_intervals_mode_days(times)
    return PeriodicityResult(
        period_days=best_period,
        lomb_power=best_power,
        rayleigh_pvalue=pval,
        interval_mode_days=mode_days,
    )
