from __future__ import annotations

from typing import Optional


def apply_business_rule(
    is_payroll: bool,
    period_days: Optional[int],
    counterparty: Optional[str]
) -> tuple[bool, Optional[int], Optional[str]]:
    # 占位：当前不改变结果，后续可按组织规则覆盖
    return is_payroll, period_days, counterparty
