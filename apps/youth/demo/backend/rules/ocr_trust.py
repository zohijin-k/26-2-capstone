"""Keep explicitly unverified OCR out of downstream factual assertions.

Missing confidence retains the established contract of legacy minimal facts.
Runtime projections always supply confidence; invalid supplied values are unverified.
This predicate does not change extraction, stored verdicts, or independent failures.
"""
import math
import re
from typing import Any

from engine import config as engine_config

_MISSING = object()
_VISIBILITY_REASON = re.compile(r"(?:^|[\s/])(?:TEXT_NOT_SHOWN|TEXT_SHOWN_UNCHECKED)(?::|$)")


def unverified_ocr(confidence: Any = _MISSING, fallback_reason: Any = "") -> bool:
    if _VISIBILITY_REASON.search(str(fallback_reason or "")):
        return True
    if confidence is _MISSING:
        return False
    try:
        return (isinstance(confidence, bool) or not math.isfinite(float(confidence)) or
                float(confidence) < engine_config.OCR_CONFIDENCE_THRESHOLD)
    except (TypeError, ValueError, OverflowError):
        return True


def unverified_document(document, *, confidence_key="confidence", reason_key="fallback_reason") -> bool:
    return unverified_ocr(document.get(confidence_key, _MISSING), document.get(reason_key))


def project_score_uncertainty(score, documents):
    """Qualify historical score sources at response time, never rewrite the snapshot.

    Age comes from the application birth and has its own identity policy. Only
    document-derived residence/work/income items can carry the affected source.
    """
    unverified = [doc for doc in documents
                  if unverified_document(doc, confidence_key="ocr_confidence", reason_key="ocr_fallback_reason")]
    ids = {doc.get("document_id") for doc in unverified if doc.get("document_id") is not None}
    slots = {doc.get("slot_key") for doc in unverified if doc.get("slot_key")}
    qualification_unverified = any(
        doc.get("slot_key") == "nhis_qualification" or
        "건강보험자격확인서" in {doc.get("detected_doc_type"), doc.get("expected_doc_type")}
        for doc in unverified
    )
    projected = dict(score)
    items = []
    for item in score.get("items", []):
        uncertain_source = (item.get("key") in {"residence", "work", "income"} and
                            (item.get("source_document_id") in ids or item.get("source_slot_key") in slots))
        # Income's primary stored source is the payment, but its household-size
        # denominator comes from qualification; both are required dependencies.
        uncertain_source |= item.get("key") == "income" and qualification_unverified
        if uncertain_source and not item.get("unverified_ocr_source"):
            item = {**item, "unverified_ocr_source": True,
                    "basis": "미확인 보조값 기반 심사 기록 — 원본 재확인 필요 · " + str(item.get("basis") or "")}
        items.append(item)
    if "items" in score:
        projected["items"] = items
    return projected
