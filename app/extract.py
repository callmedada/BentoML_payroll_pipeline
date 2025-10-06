from __future__ import annotations

import os
from typing import Dict, List, Optional

import bentoml
from dotenv import load_dotenv

# 加载 .env（若存在）以获取 LANGEXTRACT_API_KEY
load_dotenv()

with bentoml.importing():
    import langextract as lx


_PROMPT = (
    "Extract the counterparty/merchant/vendor name from a bank transaction description. "
    "Use exact spans from the text. Return one best span only."
)

_EXAMPLES = [
    lx.data.ExampleData(
        text="ACME PAYROLL 2025-10-06 REF 12345",
        extractions=[
            lx.data.Extraction(
                extraction_class="counterparty",
                extraction_text="ACME",
                attributes={"type": "employer"},
            ),
        ],
    ),
    lx.data.ExampleData(
        text="Direct Deposit - Globex Corp Payroll",
        extractions=[
            lx.data.Extraction(
                extraction_class="counterparty",
                extraction_text="Globex Corp",
                attributes={"type": "employer"},
            ),
        ],
    ),
]


def _has_api_key() -> bool:
    return bool(os.getenv("LANGEXTRACT_API_KEY"))


def extract_counterparty(description: str) -> Optional[str]:
    if not description:
        return None
    # 若缺少 API KEY，则直接采用启发式降级
    if not _has_api_key():
        return _heuristic_counterparty(description)
    try:
        config = lx.data.Config(
            prompt=_PROMPT,
            classes=["counterparty"],
            examples=_EXAMPLES,
            options=lx.data.Options(max_extractions=1),
        )
        resp = lx.extract(text=description, config=config)
        for e in resp.extractions:
            if e.extraction_class == "counterparty" and e.extraction_text:
                return e.extraction_text.strip()
    except Exception:
        # 失败时降级为简单启发式
        return _heuristic_counterparty(description)
    return None


def _heuristic_counterparty(description: str) -> Optional[str]:
    tokens = [t for t in description.replace("-", " ").split() if t]
    best: List[str] = []
    for tok in tokens:
        if tok.isupper() or tok[0].isupper():
            best.append(tok)
        else:
            if best:
                break
    if best:
        return " ".join(best)
    return None


def group_by_counterparty(records: List[dict]) -> Dict[Optional[str], List[dict]]:
    grouped: Dict[Optional[str], List[dict]] = {}
    for r in records:
        cp = extract_counterparty(r.get("description", ""))
        grouped.setdefault(cp, []).append(r)
    return grouped
