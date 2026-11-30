"""Audit frozen results without changing gold, recognizer, or decision policy.

Exact-key accuracy remains the published metric. Resident applicant aliases
are a separate diagnostic, never substituted into that metric. Run from any
directory: python handoff/verification/field_audit.py > audit.json
"""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ALIASES = {"성명": "초본신청인성명", "생년월일": "초본신청인생년월일"}


def norm(value):
    if isinstance(value, dict):
        value = value.get("value")
    return " ".join(str(value).strip().split())


def cause(row, label):
    if row["id"] == "resident-covered":
        return "hidden_text_retained_under_review"
    if row["id"] == "resident-wrong" or row["id"] == "receipt-wrong":
        return "wrong_type_no_target_extractor"
    if row["family"] == "resident" and label in ALIASES:
        alias = ALIASES[label]
        if norm(row.get("fields", {}).get(alias)) == norm(row["expected_fields"][label]):
            return "applicant_schema_alias_only"
    if row["family"] == "qualification":
        return "unsupported_qualification_layout_identity"
    if row["family"] == "resident" and label == "발급일":
        return "resident_scan_header_layout_miss"
    return "unclassified_requires_review"


def audit(path):
    records = [json.loads(line) for line in path.read_text().splitlines()]
    meta, rows = records[0], records[1:]
    assert len(rows) == meta["cases"] and len({r["id"] for r in rows}) == len(rows)
    fields = defaultdict(lambda: [0, 0])
    normal = defaultdict(lambda: [0, 0])
    mismatches, omissions = [], []
    families = defaultdict(set)
    for row in rows:
        families[row["family"]].update(row["expected_fields"])
    for row in rows:
        actual = row.get("fields", {})
        for label, expected in row["expected_fields"].items():
            ok = norm(actual.get(label)) == norm(expected)
            fields[label][0] += ok
            fields[label][1] += 1
            if row["suitability"] == "suitable":
                normal[label][0] += ok
                normal[label][1] += 1
            if not ok:
                mismatches.append(dict(id=row["id"], suitability=row["suitability"],
                    field=label, expected=expected, actual=actual.get(label),
                    cause=cause(row, label), alias_value=actual.get(ALIASES.get(label)),
                    engine=row.get("engine"), status=row["status"],
                    findings=row.get("findings", []), fallback=row.get("fallback")))
        for label in sorted(families[row["family"]] - row["expected_fields"].keys()):
            omissions.append(dict(id=row["id"], field=label,
                reason="source_date_intentionally_absent" if row["variant"] == "missing"
                    else "blank_unreadable_or_no_field_gold",
                observed=actual.get(label)))
    return dict(source=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        exact_fields=dict(fields), normal_exact_fields=dict(normal),
        document_groups=dict(Counter(r["suitability"] for r in rows)),
        causes=dict(Counter(m["cause"] for m in mismatches)),
        mismatches=mismatches, excluded_gold_slots=omissions,
        review_aid_proxy=dict(normal_documents=sum(r["suitability"] == "suitable" for r in rows),
            exact_correct_slots=sum(v[0] for v in normal.values()),
            gold_slots=sum(v[1] for v in normal.values()),
            human_participants=0, time_saved=None))


if __name__ == "__main__":
    reports = {app: audit(ROOT / "results" / f"independent-20261130-{app}.jsonl")
               for app in ("officer", "youth")}
    assert reports["officer"]["exact_fields"] == reports["youth"]["exact_fields"]
    print(json.dumps(reports, ensure_ascii=False, indent=2))
