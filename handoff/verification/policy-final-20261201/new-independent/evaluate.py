"""Read frozen independent PDFs with actual production readers; never writes DB.

Run from repo root with an app's Python:
  apps/youth/.venv/bin/python handoff/verification/policy-final-20261201/new-independent/evaluate.py --app youth --output /tmp/new-youth.json
  apps/savings-officer/.venv/bin/python handoff/verification/policy-final-20261201/new-independent/evaluate.py --app savings-officer --output /tmp/new-savings.json
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--app", required=True, choices=("youth", "savings-officer"))
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit("Refusing to overwrite previous inference evidence")
    freeze = json.loads((HERE / "freeze.json").read_text())
    assert sha(HERE / "gold.json") == freeze["gold_sha256"]
    assert sha(Path(__file__)) == freeze["evaluator_sha256"]
    for name, checksum in freeze["source_sha256"].items():
        assert sha(ROOT / name) == checksum, name
    for name, checksum in freeze["models"].items():
        assert sha(ROOT / name) == checksum, name
    os.environ["ENGINE_V2_OCR"] = "own"
    os.environ["JBAI_ALLOW_REAL_DOCS"] = "false"
    os.environ.pop("JBAI_API_KEY", None)
    sys.path.insert(0, str(ROOT / "apps" / args.app))
    from demo.backend.ocr import read_document
    from demo.backend.ocr.fixture import fixture_ocr_enabled
    from demo.backend.rules.identity import Identity
    from demo.backend.rules.programs import PROGRAMS
    from demo.backend.rules.required_docs import ApplicantDocInput, WorkCategory, build_checklist, find_slot
    from demo.backend.rules.subsidy import Selection, SubsidyType
    from demo.backend.upload_assessment import assess_upload
    assert not fixture_ocr_enabled()
    if args.app == "youth":
        ctx = ApplicantDocInput(subsidy_selections=[Selection(SubsidyType.INTERVIEW), Selection(SubsidyType.SUIT)])
        checklist = build_checklist(PROGRAMS["job_package"], ctx)
    else:
        checklist = build_checklist(PROGRAMS["double_savings"], ApplicantDocInput(work_category=WorkCategory.EMPLOYEE))
    results = []
    for gold in json.loads((HERE / "gold.json").read_text()):
        if gold["app"] != args.app:
            continue
        path = HERE / gold["path"]
        assert sha(path) == gold["sha256"]
        req = find_slot(checklist, gold["slot"])
        assert req is not None, gold["slot"]
        calls = []
        def reader(path, expected):
            calls.append(str(expected))
            return read_document(path, expected)
        started = time.monotonic()
        try:
            ocr, verdict = assess_upload(path, req, checklist=checklist,
                                        identity=Identity(gold["identity"]["name"], date.fromisoformat(gold["identity"]["birth"])),
                                        reader=reader)
            result = dict(id=gold["id"], app=args.app, reference=gold["reference"], input_sha256=gold["sha256"],
                          status=verdict.status, findings=[asdict(f) for f in verdict.findings],
                          fields=ocr.fields, confidence=ocr.confidence, tier=ocr.tier, engine=ocr.engine,
                          issue_date=ocr.issue_date.isoformat() if ocr.issue_date else None,
                          fallback_reason=ocr.fallback_reason, read_calls=len(calls),
                          allowed=verdict.status in gold["allowed_statuses"], seconds=round(time.monotonic() - started, 3))
        except Exception as exc:
            result = dict(id=gold["id"], app=args.app, reference=gold["reference"], input_sha256=gold["sha256"],
                          status="EXCEPTION", exception=repr(exc), allowed=False, read_calls=len(calls))
        results.append(result)
        print(json.dumps({k: result.get(k) for k in ("id", "status", "tier", "engine", "confidence", "allowed")}, ensure_ascii=False), flush=True)
        # Persist after each case so an interrupted run cannot lose its first evidence.
        args.output.write_text(json.dumps(dict(app=args.app, freeze_sha256=sha(HERE / "freeze.json"), results=results), ensure_ascii=False, indent=2) + "\n")
    normal = [r for r in results if r["reference"] == "ELIGIBLE"]
    unsafe = [r for r in results if r["reference"] != "ELIGIBLE"]
    unknown = [r for r in results if r["reference"] == "UNDETERMINED"]
    ineligible = [r for r in results if r["reference"] == "INELIGIBLE"]
    summary = dict(cases=len(results), unsafe_pass={"n": sum(r["status"] == "PASS" for r in unsafe), "denominator": len(unsafe)},
                   normal_false_fail={"n": sum(r["status"] == "FAIL" for r in normal), "denominator": len(normal)},
                   normal_pass={"n": sum(r["status"] == "PASS" for r in normal), "denominator": len(normal)},
                   undetermined_fail={"n": sum(r["status"] == "FAIL" for r in unknown), "denominator": len(unknown)},
                   ineligible_statuses={s: sum(r["status"] == s for r in ineligible) for s in ("PASS", "FAIL", "NEEDS_REVIEW")},
                   allowed_violations=sum(not r["allowed"] for r in results))
    args.output.write_text(json.dumps(dict(app=args.app, freeze_sha256=sha(HERE / "freeze.json"), summary=summary, results=results), ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(summary))
    return int(summary["allowed_violations"] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
