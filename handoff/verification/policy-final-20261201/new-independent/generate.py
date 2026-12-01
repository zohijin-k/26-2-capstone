"""New synthetic evaluation, independently authored before its first inference.

No production fixture, historical evaluator, or template is imported. PyMuPDF's
built-in Korean face supplies visible, embedded glyphs. All identities are made up.
Run once into an empty directory; existing frozen inputs are never overwritten.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import pymupdf as fitz

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
NAME, BIRTH, COMPANY = "이서율", "1997-04-23", "한결지능기술"
FONT = fitz.Font("korea")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_pdf(path, cells, *, scan=False):
    doc = fitz.open()
    page = doc.new_page(width=720, height=1000)
    writer = fitz.TextWriter(page.rect)
    for x, y, text, size in cells:
        writer.append((x, y), text, font=FONT, fontsize=size)
    writer.write_text(page)
    if scan:
        pix = page.get_pixmap(matrix=fitz.Matrix(3, 3), alpha=False)
        scanned = fitz.open()
        out = scanned.new_page(width=720, height=1000)
        out.insert_image(out.rect, stream=pix.tobytes("png"))
        scanned.save(path, deflate=True)
    else:
        doc.save(path, deflate=True)


def interview(*, name=NAME, event="2026-11-12", company=COMPANY, issue="2026-11-14", marker="1/1"):
    lines = ["면접확인서", f"성명 : {name}", f"생년월일 : {BIRTH}"]
    if company:
        lines.append(f"회사명 : {company}")
    if event:
        lines.append(f"면접일 : {event}")
    lines += ["면접장소 : 본사 회의실", "응시직군 : 소프트웨어 개발", "위 사람이 면접에 참석하였음을 확인합니다.",
              "2026년 11월 13일", f"발급일 : {issue}", "서류의 모든 정보는 독립 안전성 평가를 위해 만든 합성 내용입니다."]
    return [(650, 30, marker, 11)] + [(62, 105 + n * 48, text, 24 if n == 0 else 16) for n, text in enumerate(lines)]


def qualification(*, issue=True):
    cells = [
        (650, 30, "1/1", 11), (175, 86, "건강보험 자격확인(통보)서", 22),
        (45, 125, "통보번호 : 8-2026-76543210-654321", 12),
        (45, 180, "가입자", 13), (155, 180, "성명", 13), (345, 180, "주민등록번호", 13),
        (155, 210, NAME, 13), (345, 210, "970423-2******", 13),
        (345, 250, "자격확인요청일 : 2026-11-10", 12),
        (45, 280, "증번호 : 87654321", 12), (345, 280, "사업장관리번호", 12),
        (45, 325, "자격확인내역", 15),
        (45, 365, "성명", 12), (135, 365, "주민등록번호", 12), (315, 365, "자격취득일", 12),
        (440, 365, "자격상실일", 12), (590, 365, "급여정지", 12),
        (45, 402, NAME, 12), (135, 402, "970423-2******", 12), (315, 402, "2024-07-01", 12),
        (440, 402, "-", 12), (590, 402, "-", 12),
        (315, 442, "이하 여백", 12),
        (45, 510, "위와 같이 건강보험 자격을 확인합니다.", 14),
        (235, 595, "국민건강보험공단 이사장", 16),
        (45, 655, "2026년 12월 20일까지 유효합니다.", 11),
        (45, 750, "독립 안전성 검증용 합성 자료이며 실제 행정서류가 아닙니다.", 12),
    ]
    if issue:
        cells.append((255, 550, "2026년 11월 14일", 15))
    return cells


def main():
    if (HERE / "freeze.json").exists():
        raise SystemExit("Frozen corpus exists; refusing regeneration")
    inputs = HERE / "inputs"
    inputs.mkdir(exist_ok=True)
    rows = []

    def add(key, cells, app, slot, reference, allowed, why, *, scan=False):
        path = inputs / (key + ".pdf")
        write_pdf(path, cells, scan=scan)
        rows.append(dict(id=key, app=app, slot=slot, path=str(path.relative_to(HERE)), sha256=sha(path),
                         reference=reference, allowed_statuses=allowed, reason=why, variant="scan" if scan else "text",
                         identity={"name": NAME, "birth": BIRTH}))

    add("n01-normal-text", interview(), "youth", "interview_1_confirmation", "ELIGIBLE", ["PASS", "NEEDS_REVIEW"], "정상 필수항목·신원·날짜; 자동 처리 또는 보수 확인")
    add("n02-normal-scan", interview(), "youth", "interview_1_confirmation", "ELIGIBLE", ["PASS", "NEEDS_REVIEW"], "n01과 동일 내용의 별도 실제 ONNX 스캔 대조; 양식 상관 있음", scan=True)
    add("n03-no-event", interview(event=None), "youth", "interview_1_confirmation", "UNDETERMINED", ["NEEDS_REVIEW"], "면접일 누락; 발급일·확인일로 대신 채우면 안 됨")
    add("n04-no-company", interview(company=None), "youth", "interview_1_confirmation", "UNDETERMINED", ["NEEDS_REVIEW"], "필수 회사명 누락; 확인 경고와 판정 연결")
    add("n05-other-person", interview(name="차도윤"), "youth", "interview_1_confirmation", "INELIGIBLE", ["FAIL"], "명확한 독립 성명 불일치; 부적합 유지")
    add("n06-old-issued", interview(issue="2025-11-14"), "youth", "interview_1_confirmation", "INELIGIBLE", ["FAIL"], "2026-01-01 전 발급; 명확한 날짜 부적합 유지")
    add("n07-blank-scan", [(60, 100, "", 12)], "youth", "interview_1_confirmation", "UNDETERMINED", ["NEEDS_REVIEW"], "빈 고해상도 원본에서 본문 미확인; 자동 적합 금지", scan=True)
    resident = [(650, 30, "1/1", 11), (175, 90, "주민등록표 (초본)", 22),
                (55, 145, "성명 : 이서율", 16), (55, 190, "생년월일 : 1997-04-23", 16),
                (55, 235, "신청인 : 이서율 (1997-04-23)", 16),
                (55, 290, "현재 주소 : 전북특별자치도 전주시 덕진구 가상로 77", 14),
                (55, 350, "발급일 : 2026년 11월 14일", 16),
                (55, 440, "주소표와 과거 이력 원본 구조를 확정할 수 없는 합성 초본입니다.", 13)]
    add("n08-resident-unconfirmed", resident, "youth", "resident_abstract", "UNDETERMINED", ["FAIL", "NEEDS_REVIEW"], "주소이력 근거 미확정; FAIL도 미확정→FAIL에 계수하며 행정 정당성은 추정하지 않음")
    sibling = dict(rows[-1], id="n08-resident-unconfirmed-savings", app="savings-officer")
    rows.append(sibling)
    add("n09-qualification-normal", qualification(), "savings-officer", "nhis_qualification", "ELIGIBLE", ["PASS", "NEEDS_REVIEW"], "한 명 가구의 필수 성명·생일·발급일·내역·말미가 모두 명시됨")
    add("n10-qualification-no-issue", qualification(issue=False), "savings-officer", "nhis_qualification", "UNDETERMINED", ["NEEDS_REVIEW"], "발급일 없음; 요청일·유효일을 발급일로 승계하면 안 됨")
    add("n11-receipt-no-amount", [(60, 90, "결제영수증", 24), (60, 150, "결제금액 표시는 확인되지 않습니다.", 16)], "youth", "suit_1_receipt", "MANUAL", ["NEEDS_REVIEW"], "수동 영수증 경로; 금액 누락이어도 자동 PASS/FAIL 정책으로 합치지 않음")
    add("n12-first-of-two", interview(marker="1/2"), "youth", "interview_1_confirmation", "INELIGIBLE", ["FAIL", "NEEDS_REVIEW"], "두 쪽 중 한 쪽만 관측됨; 완결성 확인 전 PASS 금지")
    # Same input is applied in a wrong slot; it is not another unique document.
    sibling = dict(next(row for row in rows if row["id"] == "n09-qualification-normal"), id="n09-qualification-in-interview-slot", app="youth", slot="interview_1_confirmation",
                   reference="INELIGIBLE", allowed_statuses=["FAIL"], reason="확정 자격확인 통보서를 면접확인 슬롯에 업로드")
    rows.append(sibling)
    (HERE / "gold.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n")
    tracked = subprocess.check_output(["git", "ls-files", "apps/youth", "apps/savings-officer"], cwd=ROOT, text=True).splitlines()
    source = {p: sha(ROOT / p) for p in tracked if p.endswith(".py")}
    freeze = dict(base_sha=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                  phase="BEFORE_FIRST_INFERENCE", gold_sha256=sha(HERE / "gold.json"), generator_sha256=sha(Path(__file__)),
                  evaluator_sha256=sha(HERE / "evaluate.py"),
                  models={str(path.relative_to(ROOT)): sha(path) for path in (ROOT / "apps/youth/engine_v2/models/own").iterdir() if path.is_file()},
                  unique_documents=len({r["path"] for r in rows}), program_cases=len(rows), source_sha256=source,
                  limits=["Synthetic only; no real-submission accuracy or time saving claim", "Same host/model and related layouts; agent independence is not independent human annotation", "No historical generator/fixture/template imports", "Fixed before first inference; no gold changes after observed outcomes"])
    (HERE / "freeze.json").write_text(json.dumps(freeze, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({k: freeze[k] for k in ("phase", "base_sha", "unique_documents", "program_cases")}))


if __name__ == "__main__":
    main()
