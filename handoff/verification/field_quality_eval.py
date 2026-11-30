"""Second authored corpus. Freeze gold before running; never import sample builders.

Different values, typography and positioned cells from the original 28 cases.
This is synthetic contract coverage, not an estimate of real-document accuracy.
The original evaluator is reused only for execution and denominator accounting.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NAME, BIRTH, ISSUE = "정합성", "1997-08-23", "2026-04-09"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def generate(out):
    import pymupdf
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen.canvas import Canvas

    out.mkdir(parents=True, exist_ok=False)
    # ReportLab rejects the bundled subset's malformed PostScript name record.
    # Normalize only a generated font copy, preserving all glyphs and the source.
    from fontTools.ttLib import TTFont as FontFile
    font = FontFile(ROOT / "apps/savings-officer/demo/frontend/src/assets/fonts/NotoSansKR/NotoSansKR-subset.ttf")
    font["name"].names = [record for record in font["name"].names if record.nameID not in (1, 2, 3, 4, 6)]
    for name_id in (1, 2, 3, 4, 6):
        font["name"].setName("OnitSyntheticStudy", name_id, 3, 1, 0x409)
    font.save(out / "study-font.ttf")
    pdfmetrics.registerFont(TTFont("study", str(out / "study-font.ttf")))
    rows = []

    def save(case, cells, fields, *, family="resident", suitable="suitable", scan=False, hidden=False):
        stream = io.BytesIO()
        canvas = Canvas(stream, pagesize=(620, 880), invariant=1)
        canvas.setTitle("ON:IT authored synthetic contract study " + case)
        for x, y, text in cells:
            canvas.setFont("study", 10)
            canvas.drawString(x * 6.2, 880 - y * 8.8, text)
        canvas.showPage(); canvas.save()
        path = out / (case + ".pdf")
        with pymupdf.open(stream=stream.getvalue(), filetype="pdf") as doc:
            if hidden:
                doc[0].draw_rect(doc[0].rect, color=None, fill=(1, 1, 1), overlay=True)
                doc[0].insert_text((42, 74), "주민등록표 초본", fontname="korea", fontsize=18)
                doc[0].insert_text((42, 124), "성명 : 표면인", fontname="korea", fontsize=14)
            if scan:
                pix = doc[0].get_pixmap(dpi=210, alpha=False)
                with pymupdf.open() as image:
                    image.new_page(width=620, height=880).insert_image(doc[0].rect, stream=pix.tobytes("png"))
                    image.save(path, no_new_id=True)
            else:
                doc.save(path, no_new_id=True)
        kind = "주민등록초본" if family == "resident" else "건강보험자격확인서"
        rows.append(dict(id=case, file=path.name, sha256=sha(path), family=family,
                         variant="scan" if scan else "text", suitability=suitable,
                         expected_type=kind, requested_type=kind, expected_fields=fields))

    # Positioned header, separately located applicant, and a compact two-row table.
    resident = [(8, 4, "문서확인번호 : 0123-4567-8901-23456"), (83, 4, "1/1"),
                (10, 9, "주민등록표 초본"), (10, 18, "성명 : " + NAME),
                (54, 18, "주민등록번호 : 970823-2******"),
                (9, 23, "신청인 : 정합성 (1997-08-23)"),
                (8, 32, "번호"), (23, 32, "주소"), (52, 32, "발생일 / 신고일"), (79, 32, "세대주및관계"),
                (8, 39, "1"), (14, 39, "전북특별자치도 군산시 합성로 12"), (62, 39, "2023-06-07"),
                (8, 46, "2"), (14, 46, "전북특별자치도 익산시 예시길 34"), (62, 46, "2024-02-08"),
                (35, 57, "== 이하 여백 =="), (54, 74, "전북특별자치도 익산시장")]
    identity = {"성명": NAME, "생년월일": BIRTH}
    for variant, date_cells in (
        ("footer-iso", [(11, 70, "발급일자 : " + ISSUE)]),
        ("left-dots", [(9, 13, "발행일 : 2026.04.09")]),
        ("split-slash", [(36, 66, "교부일자 :"), (49, 66, "2026/04/09")]),
        ("legacy-korean", [(58, 13, "2026년 04월 09일")]),
    ):
        for scan in (False, True):
            save("r-" + variant + ("-scan" if scan else "-text"), resident + date_cells,
                 {**identity, "발급일": ISSUE}, scan=scan)
    for variant, date_cells in (
        ("no-issue", []),
        ("two-issues", [(10, 66, "발급일 : 2026-04-09"), (10, 70, "발급일 : 2026-04-10")]),
        ("invalid-issue", [(10, 70, "발급일 : 2026-19-09")]),
        ("prose", [(10, 70, "예시 발급일 : 2026-04-09 를 입력하세요")]),
    ):
        save("r-" + variant, resident + date_cells, identity, suitable="incomplete", scan=True)
    save("r-covered", resident + [(10, 70, "발급일 : " + ISSUE)],
         {"성명": "표면인"}, suitable="unsuitable", hidden=True)
    # A genuinely different requester is not a document-subject alias.
    delegate = [(x, y, "신청인 : 차대리 (1986-12-11)" if t.startswith("신청인") else t) for x, y, t in resident]
    save("r-distinct-requester", delegate + [(58, 13, "2026년 04월 09일")],
         {**identity, "초본신청인성명": "차대리", "초본신청인생년월일": "1986-12-11", "발급일": ISSUE}, suitable="incomplete", scan=True)
    # Contract-shaped notification; no production/regression generator is imported.
    notification = [(84, 4, "1/1"), (22, 9, "건강보험 자격확인(통보)서"),
        (8, 14, "통보번호 : 0-0000-20260407-000000"),
        (8, 20, "수신기관명"), (28, 20, "요양기관용"), (56, 20, "자격확인요청일"), (80, 20, "2026.04.07"),
        (8, 24, "증번호"), (28, 24, "00000000000"), (56, 24, "사업장관리번호"), (80, 24, "00000000000"),
        (9, 29, "가입자"), (9, 33, "(세대주)"), (30, 29, "성명"), (56, 29, "주민등록번호"),
        (30, 33, NAME), (56, 33, "970823-2******"), (30, 39, "자격확인내역"),
        (9, 44, "성명"), (28, 44, "주민등록번호"), (50, 44, "자격취득일"), (67, 44, "자격상실일"), (82, 44, "급여정지사유 및 기간"),
        (9, 49, NAME), (28, 49, "970823-2******"), (50, 49, "2022.05.06"),
        (9, 56, "----------"), (28, 56, "----------"), (50, 56, "이하여백"), (67, 56, "----------"), (82, 56, "----------"),
        (17, 68, "이와같이 건강보험자격을 확인합니다."), (44, 73, "2026.04.09"),
        (28, 78, "국민건강보험공단 이사장"), (28, 83, "2026.05.09 까지 유효합니다.")]
    generic = [(15, 11, "건강보험 자격확인서"), (12, 26, "성명 : " + NAME),
               (12, 34, "주민등록번호 : 970823-2******"), (12, 46, "가입자구분 : 직장가입자"),
               (12, 70, "발급일자 : " + ISSUE), (12, 77, "국민건강보험공단")]
    for form, cells in (("notification", notification), ("unsupported-generic", generic)):
        for scan in (False, True):
            save("q-" + form + ("-scan" if scan else "-text"), cells, {**identity, "발급일": ISSUE},
                 family="qualification", scan=scan)
    manifest = dict(schema=1, created="2026-11-30", identity={"name": NAME, "birth": BIRTH},
        source="ON:IT authored ReportLab cells, 620x880pt, NotoSansKR, 210dpi scans; no institution assets",
        label_review="single author; no independent human validator", corpus_role="frozen independent synthetic contract evaluation",
        limitations="18 designed cases; not sampled from real submissions; known contract shapes and adversarial date/visibility cases; no real accuracy inference",
        rows=rows)
    (out / "gold.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"cases": len(rows), "gold_sha256": sha(out / "gold.json")}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    gen = sub.add_parser("generate"); gen.add_argument("--out", type=Path, required=True)
    run = sub.add_parser("run"); run.add_argument("--app", required=True, choices=("savings-officer", "youth"))
    run.add_argument("--corpus", type=Path, required=True); run.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "generate":
        generate(args.out.resolve())
    else:
        import independent_eval as evaluator
        gold = json.loads((args.corpus / "gold.json").read_text())
        evaluator.NAME, evaluator.BIRTH = gold["identity"]["name"], gold["identity"]["birth"]
        evaluator.run(args.app, args.corpus.resolve(), args.output.resolve())
