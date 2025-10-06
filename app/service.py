from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import bentoml
import numpy as np

from .schema import AnalyzeRequest, AnalyzeResponse
from .extract import group_by_counterparty
from .periodicity import analyze_periodicity
from .rules import apply_business_rule
from .utils import add_days


def fuse_signals(
    lomb_power: Optional[float],
    rayleigh_p: Optional[float],
    mode_days: Optional[int],
    candidate_period: Optional[float],
    power_threshold: float = 0.1,
    rayleigh_p_threshold: float = 0.05,
    mode_tolerance_days: int = 1,
) -> Tuple[bool, Optional[int]]:
    if candidate_period is None:
        return False, None
    period_rounded = int(round(candidate_period))

    votes = 0
    if lomb_power is not None and lomb_power >= power_threshold:
        votes += 1
    if rayleigh_p is not None and rayleigh_p <= rayleigh_p_threshold:
        votes += 1
    if mode_days is not None and abs(mode_days - period_rounded) <= mode_tolerance_days:
        votes += 1

    is_payroll = votes >= 2

    if mode_days is not None and abs(mode_days - period_rounded) <= mode_tolerance_days:
        period_final = mode_days
    else:
        period_final = period_rounded

    return is_payroll, int(period_final)


@bentoml.service(name="payroll_periodicity")
class AppService:
    def __init__(self) -> None:
        pass

    @bentoml.api(route="/analyze")
    def analyze(self, transactions: list[dict]) -> dict:
        # 解析为 Pydantic 模型
        req = AnalyzeRequest(transactions=[
            {"timestamp": t.get("timestamp"), "amount": t.get("amount"), "description": t.get("description")}
            for t in transactions
        ])

        records = [
            {"timestamp": t.timestamp, "amount": t.amount, "description": t.description}
            for t in req.transactions
        ]
        grouped = group_by_counterparty(records)

        best_score = -np.inf
        best_result: Optional[AnalyzeResponse] = None

        for counterparty, items in grouped.items():
            times = [i["timestamp"] for i in items]
            amounts = [i["amount"] for i in items]

            pr = analyze_periodicity(times, values=amounts, min_days=7.0, max_days=60.0)

            is_payroll, period_days = fuse_signals(
                pr.lomb_power, pr.rayleigh_pvalue, pr.interval_mode_days, pr.period_days
            )

            is_payroll, period_days, counterparty_final = apply_business_rule(
                is_payroll, period_days, counterparty
            )

            next_date: Optional[datetime] = None
            if period_days and len(times) > 0:
                last_date = max(times)
                next_date = add_days(last_date, period_days)

            score_components = [
                (pr.lomb_power or 0.0),
                (0.5 if pr.rayleigh_pvalue is not None and pr.rayleigh_pvalue <= 0.05 else 0.0),
                (0.3 if pr.interval_mode_days is not None and period_days is not None and abs(pr.interval_mode_days - period_days) <= 1 else 0.0),
            ]
            score = float(sum(score_components))

            resp = AnalyzeResponse(
                is_payroll=bool(is_payroll),
                period_days=period_days,
                counterparty=counterparty_final,
                next_expected_date=next_date,
            )

            if score > best_score:
                best_score = score
                best_result = resp

        if best_result is None:
            return {
                "is_payroll": False,
                "period_days": None,
                "counterparty": None,
                "next_expected_date": None,
            }

        return {
            "is_payroll": best_result.is_payroll,
            "period_days": best_result.period_days,
            "counterparty": best_result.counterparty,
            "next_expected_date": best_result.next_expected_date.isoformat().replace("+00:00", "Z") if best_result.next_expected_date else None,
        }
