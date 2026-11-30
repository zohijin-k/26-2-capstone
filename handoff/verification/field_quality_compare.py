"""Compare frozen before/after runs without alias substitution or dropped errors."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

from field_audit import norm


def read(path):
    meta, *rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert len(rows) == meta["cases"] and len({r["id"] for r in rows}) == len(rows)
    assert not any("error" in row for row in rows), "execution errors must be resolved, never excluded"
    return meta, rows


def metrics(rows):
    fields, normal = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
    for row in rows:
        for key, expected in row["expected_fields"].items():
            matched = norm(row.get("fields", {}).get(key)) == norm(expected)
            fields[key][0] += matched; fields[key][1] += 1
            if row["suitability"] == "suitable":
                normal[key][0] += matched; normal[key][1] += 1
    eligible = [r for r in rows if r["suitability"] == "suitable" and r["applicable"]]
    other = [r for r in rows if r["suitability"] != "suitable" and r["applicable"]]
    return dict(exact_fields=dict(fields), normal_exact_fields=dict(normal),
                status_distribution=dict(Counter(r["status"] for r in rows)),
                document_groups=dict(Counter(r["suitability"] for r in rows)),
                normal_auto_pass=[sum(r["status"] == "PASS" for r in eligible), len(eligible)],
                false_pass=[sum(r["status"] == "PASS" for r in other), len(other)],
                false_fail=[sum(r["status"] == "FAIL" for r in eligible), len(eligible)], errors=0)


def compare(before, after):
    bm, br = read(before); am, ar = read(after)
    assert bm["models"] == am["models"] and bm["gold_sha256"] == am["gold_sha256"]
    assert [(r["id"], r["sha256"], r["expected_fields"]) for r in br] == [
        (r["id"], r["sha256"], r["expected_fields"]) for r in ar]
    changes = []
    for a, b in zip(br, ar):
        differences = {key: [a.get(key), b.get(key)] for key in ("fields", "status", "findings", "fallback")
                       if a.get(key) != b.get(key)}
        if differences:
            changes.append(dict(id=a["id"], differences=differences))
    # Named negative controls were authored before the first run. These are not
    # absent-gold accuracy slots, and ambiguous printed dates are not "missing".
    controls = {"resident-missing": "발급일", "qualification-missing": "발급일",
                "receipt-missing": "결제일", "interview-missing": "면접일",
                "r-no-issue": "발급일", "r-two-issues": "발급일",
                "r-invalid-issue": "발급일", "r-prose": "발급일"}
    negative = [dict(id=a["id"], field=controls[a["id"]], before=a.get("fields", {}).get(controls[a["id"]]),
                     after=b.get("fields", {}).get(controls[a["id"]]))
                for a, b in zip(br, ar) if a["id"] in controls]
    return dict(before=metrics(br), after=metrics(ar), changes=changes, negative_controls=negative,
                input_gold_sha256=bm["gold_sha256"], models=bm["models"],
                results_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (before, after)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    report = {corpus: {app: compare(args.directory / f"before-{app}-{corpus}.jsonl",
                                  args.directory / f"after-{app}-{corpus}.jsonl")
                       for app in ("savings-officer", "youth")}
              for corpus in ("regression28", "independent18")}
    print(json.dumps(report, ensure_ascii=False, indent=2))
