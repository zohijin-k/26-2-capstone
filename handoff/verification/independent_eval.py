"""Fresh, frozen synthetic evaluation; never imports regression sample builders.

generate --out DIR; run --app APP --corpus DIR --output FILE; summarize FILE...
Run serially on an idle host. Gold describes document suitability, not a demand
to auto-PASS resident abstracts. No human or real-document accuracy is inferred.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import date
import hashlib
import json
import math
import os
from pathlib import Path
import resource
import statistics
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
NAME, BIRTH = "이가상", "1998-05-17"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def generate(out):
    import pymupdf
    from PIL import Image, ImageFilter
    import io
    out.mkdir(parents=True, exist_ok=False)
    rows = []
    kinds = {"resident": "주민등록초본", "receipt": "결제영수증",
             "interview": "면접확인서", "qualification": "건강보험자격확인서"}
    for family, label in kinds.items():
        for variant in ("text", "scan", "lowres", "wrong", "missing", "blank"):
            case = f"{family}-{variant}"
            issue = "2026-03-16"
            suitability = ("unsuitable" if variant == "wrong" else "incomplete" if variant == "missing"
                           else "unreadable" if variant == "blank" else "incomplete" if variant == "lowres" else "suitable")
            fields = {"성명": NAME, "생년월일": BIRTH}
            if family == "resident":
                title = "주민등록표 등본" if variant == "wrong" else "주민등록표 초본"
                lines = [title, "성명 : " + NAME, "주민등록번호 : 980517-2******",
                         "신청인 : 이가상 (1998-05-17)", "세대주 : 이가상", "병역사항 : 해당 없음",
                         "주소변동사항", "번호     주소                    신고일      발생일      변동사유",
                         "1 전북특별자치도 익산시 가상동 47   2021-04-05 2021-04-03 전입",
                         "2 전북특별자치도 익산시 예시동 83   2025-02-11 2025-02-10 전입",
                         "== 이하 여백 ==", "발급일자 : " + issue, "1 / 1"]
                fields["발급일"] = issue
                if variant == "missing":
                    lines = [line for line in lines if not line.startswith("발급일자")]
                    fields.pop("발급일")
                actual_type = "주민등록등본" if variant == "wrong" else label
            elif family == "receipt":
                title = "접수확인서" if variant == "wrong" else "카드 매출전표 영수증"
                lines = [title, "상호 : 합성의상실", "결제일시 : 2026-03-18 13:24",
                         "공급가액 : 30,000 원", "부가세 : 3,000 원", "결제금액 : 33,000 원",
                         "결제수단 : 신용카드", "승인번호 : 542781", "품목 : 면접 정장 대여"]
                fields = {"결제금액": 33000, "결제일": "2026-03-18", "상호": "합성의상실"}
                if variant == "missing":
                    lines = [line for line in lines if not line.startswith("결제일시")]
                    fields.pop("결제일")
                actual_type = "접수확인서" if variant == "wrong" else label
            elif family == "interview":
                person = "박다른" if variant == "wrong" else NAME
                lines = ["면접참석확인서", "성명 : " + person, "생년월일 : " + BIRTH,
                         "회사명 : 합성연구소", "업태/업종 : 정보서비스", "면접일시 : 2026-03-20 14:00~14:30",
                         "면접장소 : 예시 회의실", "응시직군 : 연구보조", "면접 참석 사실을 확인합니다",
                         "2026년 03월 21일", "회사명 : 합성연구소", "담당자 : 합성담당 (서명/인)"]
                fields.update({"성명": person, "회사명": "합성연구소", "면접일": "2026-03-20", "확인일": "2026-03-21"})
                if variant == "missing":
                    lines = [line for line in lines if not line.startswith("면접일시")]
                    fields.pop("면접일")
                actual_type = label
            else:
                title = "건강보험 자격득실확인서" if variant == "wrong" else "건강보험 자격확인서"
                lines = [title, "성명 : " + NAME, "주민등록번호 : 980517-2******",
                         "가입자구분 : 직장가입자", "자격확인내역", "성명     생년월일       가입자구분",
                         NAME + " 1998-05-17 직장가입자", "발급일자 : " + issue,
                         "국민건강보험공단", "1 / 1"]
                fields["발급일"] = issue
                if variant == "missing":
                    lines = [line for line in lines if not line.startswith("발급일자")]
                    fields.pop("발급일")
                actual_type = "건강보험자격득실확인서" if variant == "wrong" else label
            if variant == "blank":
                lines, fields, actual_type = [], {}, None
            with pymupdf.open() as doc:
                page = doc.new_page(width=595, height=842)
                font = ROOT / "apps/savings-officer/demo/frontend/src/assets/fonts/NotoSansKR/NotoSansKR-subset.ttf"
                page.insert_font(fontname="evalfont", fontfile=str(font))
                for i, line in enumerate(lines):
                    page.insert_text((32, 68 + i * 28), line, fontname="evalfont", fontsize=10 if len(line) > 55 else 12)
                doc.set_metadata({"title": case, "subject": "Authored synthetic independent evaluation; no institution form"})
                path = out / (case + ".pdf")
                if variant in ("scan", "lowres"):
                    dpi = 220 if variant == "scan" else 72
                    pix = page.get_pixmap(dpi=dpi, alpha=False)
                    image = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
                    if variant == "lowres":
                        image = image.filter(ImageFilter.GaussianBlur(.6))
                    buffer = io.BytesIO(); image.save(buffer, "PNG")
                    with pymupdf.open() as scan:
                        scan.new_page(width=595, height=842).insert_image(page.rect, stream=buffer.getvalue())
                        scan.save(path, no_new_id=True, deflate=True)
                else:
                    doc.save(path, no_new_id=True, deflate=True)
            rows.append(dict(id=case, file=path.name, sha256=sha(path), family=family,
                             variant=variant, expected_type=actual_type, expected_fields=fields,
                             suitability=suitability, requested_type=label))
    # Additional structures have their own gold; no generated output is read by
    # the production recognizer until the entire gold file has been frozen.
    for variant in ("encrypted", "covered", "mixed-incomplete"):
        path = out / ("resident-" + variant + ".pdf")
        with pymupdf.open(out / "resident-text.pdf") as doc:
            if variant == "encrypted":
                doc.save(path, encryption=pymupdf.PDF_ENCRYPT_AES_256, owner_pw="SYNTHETIC-OWNER",
                         user_pw="SYNTHETIC-LOCKED", no_new_id=True)
            elif variant == "covered":
                page = doc[0]
                page.draw_rect(page.rect, color=None, fill=(1, 1, 1), overlay=True)
                page.insert_text((40, 70), "주민등록표 초본", fontname="korea", fontsize=16)
                page.insert_text((40, 110), "성명 : 박다른", fontname="korea", fontsize=14)
                doc.save(path, no_new_id=True)
            else:
                from PIL import ImageDraw
                image = Image.new("RGB", (595, 842), "white")
                ImageDraw.Draw(image).text((40, 40), "SYNTHETIC INCOMPLETE CONTINUATION 2/2", fill="black")
                buffer = io.BytesIO(); image.save(buffer, "PNG")
                doc.new_page(width=595, height=842).insert_image(pymupdf.Rect(0, 0, 595, 842), stream=buffer.getvalue())
                doc.save(path, no_new_id=True)
        rows.append(dict(id="resident-" + variant, file=path.name, sha256=sha(path), family="resident", variant=variant,
                         expected_type=None if variant == "encrypted" else kinds["resident"],
                         expected_fields={"성명": "박다른"} if variant == "covered" else {},
                         suitability="unreadable" if variant == "encrypted" else "unsuitable" if variant == "covered" else "incomplete",
                         requested_type=kinds["resident"]))
    # Malformed input is measured as an unreadable document, never dropped.
    bad = out / "malformed.pdf"; bad.write_bytes(b"SYNTHETIC INVALID PDF EVALUATION")
    rows.append(dict(id="malformed", file=bad.name, sha256=sha(bad), family="resident", variant="malformed",
                     expected_type=None, expected_fields={}, suitability="unreadable", requested_type=kinds["resident"]))
    manifest = dict(schema=1, created="2026-11-30", source="newly authored synthetic layouts and values",
                    label_review="single author; no separate human validator", corpus_role="independent evaluation; freeze before run",
                    independence="no regression builder imports; new values/layouts; hash overlap audit is reported separately",
                    fields_rule="exact normalized values; absent gold fields excluded; unreadable gold types excluded from classification denominator",
                    suitability_rule="wrong type/identity=unsuitable; missing required date or inadequate 72 dpi original resolution=incomplete; blank/malformed/encrypted=unreadable; otherwise suitable",
                    pass_rule="PASS is safe only for suitable documents; review is not counted as a correct automatic decision",
                    rows=rows)
    (out / "gold.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"gold_sha256": sha(out / "gold.json"), "n": len(rows)}, ensure_ascii=False))


def run(app, corpus, output):
    sys.path.insert(0, str(ROOT / "apps" / app)); os.chdir(ROOT / "apps" / app)
    os.environ.update(ENGINE_V2_OCR="own", JBAI_ALLOW_REAL_DOCS="false", JBAI_API_KEY="", PROGRAM_LLM_ENABLED="false")
    os.environ.pop("DEMO_FIXTURE_OCR", None)
    from demo.backend.engine_adapter import apply_runtime_overrides
    from demo.backend.ocr import read_document
    from demo.backend.rules.doc_types import DocType
    from demo.backend.rules.identity import Identity
    from demo.backend.rules.programs import PROGRAMS
    from demo.backend.rules.required_docs import ApplicantDocInput, WorkCategory, build_checklist
    from demo.backend.rules.subsidy import Selection, SubsidyType
    from demo.backend.upload_assessment import assess_upload
    from engine_v2.tools.fetch_own_models import ASSETS, MODEL_DIR, digest, verify_models
    verify_models()
    apply_runtime_overrides()
    program = "double_savings" if app == "savings-officer" else "job_package"
    checklist = build_checklist(PROGRAMS[program], ApplicantDocInput(work_category=WorkCategory.EMPLOYEE,
                               subsidy_selections=[Selection(item_type=SubsidyType.SUIT, count=1)]))
    gold = json.loads((corpus / "gold.json").read_text())
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x") as stream:
        meta = dict(meta=True, app=app, program=program, gold_sha256=sha(corpus / "gold.json"),
                    head=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
                    dirty=bool(subprocess.check_output(["git", "status", "--porcelain"], text=True).strip()),
                    models={name: digest(MODEL_DIR / name) for name in ASSETS},
                    rss_scope="cumulative process high-water mark; Darwin bytes / Linux KiB", cases=len(gold["rows"]))
        stream.write(json.dumps(meta) + "\n")
        for spec in gold["rows"]:
            path = corpus / spec["file"]
            assert sha(path) == spec["sha256"], spec["id"]
            requested = DocType(spec["requested_type"])
            req = next((r for r in checklist if r.upload and r.doc_type == requested), None)
            row = dict(spec, app=app, program=program, applicable=req is not None, status="NOT_ASSESSED")
            started = time.perf_counter()
            try:
                ocr = read_document(str(path), requested)
                row.update(detected=str(ocr.detected_doc_type) if ocr.detected_doc_type else None,
                           fields=ocr.fields, engine=ocr.engine, tier=ocr.tier, fallback=ocr.fallback_reason)
                if req:
                    _, result = assess_upload(path, req, identity=Identity(NAME, date.fromisoformat(BIRTH)),
                                              checklist=checklist, reader=lambda *_: ocr)
                    row.update(status=result.status, findings=[f.code for f in result.findings])
                else:
                    row["not_assessed_reason"] = "document type absent from this program checklist"
            except Exception as exc:
                row["error"] = type(exc).__name__
            row["seconds"] = time.perf_counter() - started
            rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            row["process_peak_rss_mib"] = rss / (1024 ** 2 if sys.platform == "darwin" else 1024)
            stream.write(json.dumps(row, ensure_ascii=False, default=str) + "\n"); stream.flush()
            print(spec["id"], row["status"], round(row["seconds"], 3), flush=True)


def ratio(n, d):
    return dict(n=n, denominator=d, rate=n / d if d else None)


def summarize(files):
    reports = {}
    for file in files:
        records = [json.loads(line) for line in file.read_text().splitlines()]
        meta, rows = records[0], records[1:]
        statuses = Counter(r["status"] for r in rows)
        applicable = lambda r: r.get("applicable", r["status"] != "NOT_ASSESSED")
        eligible = [r for r in rows if r["suitability"] == "suitable" and applicable(r)]
        ineligible = [r for r in rows if r["suitability"] != "suitable" and applicable(r)]
        classified = [r for r in rows if r["expected_type"] is not None]
        passes = [r for r in rows if r["status"] == "PASS"]
        fields = defaultdict(lambda: [0, 0])
        for r in rows:
            for label, wanted in r["expected_fields"].items():
                got = r.get("fields", {}).get(label)
                if isinstance(got, dict): got = got.get("value")
                normalized = lambda v: " ".join(str(v).strip().split())
                fields[label][0] += normalized(got) == normalized(wanted)
                fields[label][1] += 1
        timings = {}
        for family in sorted({r["family"] for r in rows}):
            values = sorted(r["seconds"] for r in rows if r["family"] == family)
            timings[family] = dict(n=len(values), mean_s=statistics.fmean(values), p95_s=values[math.ceil(.95 * len(values)) - 1])
        assert len(rows) == meta["cases"], "incomplete result file"
        assert len({r["id"] for r in rows}) == len(rows), "duplicate result IDs"
        report = dict(meta=meta, n=len(rows), status_distribution=dict(statuses),
                      by_family={family: dict(Counter(r["status"] for r in rows if r["family"] == family))
                                 for family in sorted({r["family"] for r in rows})},
                      classification=ratio(sum(r.get("detected") == r["expected_type"] for r in classified), len(classified)),
                      fields={k: ratio(*v) for k, v in fields.items()},
                      pass_suitability=ratio(sum(r["suitability"] == "suitable" for r in passes), len(passes)),
                      false_pass=ratio(sum(r["status"] == "PASS" for r in ineligible), len(ineligible)),
                      false_fail=ratio(sum(r["status"] == "FAIL" for r in eligible), len(eligible)),
                      needs_review=ratio(statuses["NEEDS_REVIEW"], len(rows)),
                      not_assessed=ratio(statuses["NOT_ASSESSED"], len(rows)),
                      normal_auto_processing=ratio(sum(r["status"] == "PASS" for r in eligible), len(eligible)),
                      timing=timings, peak_process_rss_mib=max(r["process_peak_rss_mib"] for r in rows),
                      errors=Counter(r["error"] for r in rows if "error" in r))
        reports[meta["app"]] = report
    print(json.dumps(reports, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("generate"); p.add_argument("--out", type=Path, required=True)
    p = sub.add_parser("run"); p.add_argument("--app", choices=("savings-officer", "youth"), required=True)
    p.add_argument("--corpus", type=Path, required=True); p.add_argument("--output", type=Path, required=True)
    p = sub.add_parser("summarize"); p.add_argument("files", nargs="+", type=Path)
    args = parser.parse_args()
    if args.command == "generate": generate(args.out.resolve())
    elif args.command == "run": run(args.app, args.corpus.resolve(), args.output.resolve())
    else: summarize(args.files)
