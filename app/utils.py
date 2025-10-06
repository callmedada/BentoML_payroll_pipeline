from __future__ import annotations

from datetime import datetime, timezone, timedelta
from typing import Iterable

import numpy as np


def to_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def datetimes_to_days_since_start(times: Iterable[datetime]) -> np.ndarray:
    times_utc = [to_utc(t) for t in times]
    if not times_utc:
        return np.array([])
    t0 = min(times_utc)
    days = np.array([(t - t0).total_seconds() / 86400.0 for t in times_utc], dtype=float)
    return days


def isoformat_z(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def add_days(dt: datetime, days: int) -> datetime:
    return to_utc(dt) + timedelta(days=int(days))
