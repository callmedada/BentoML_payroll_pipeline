from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class Transaction(BaseModel):
    timestamp: datetime
    amount: float
    description: str


class AnalyzeRequest(BaseModel):
    transactions: List[Transaction]


class AnalyzeResponse(BaseModel):
    is_payroll: bool
    period_days: Optional[int]
    counterparty: Optional[str]
    next_expected_date: Optional[datetime]
