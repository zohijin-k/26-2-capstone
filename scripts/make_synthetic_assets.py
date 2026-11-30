"""권리 미확정 자료(R6)를 대신하는 합성 대체 자료를 만든다 (2026-11-30 통합).

usage (저장소 루트): apps/savings-officer/.venv/bin/python scripts/make_synthetic_assets.py [--check]

만드는 것 — 원본 내용을 쓰지 않는다:
  apps/<앱>/demo/fixtures/templates/<서식>.pdf  8종 × 3앱: 원본 서식과 같은 쪽 수·쪽 크기(595×841pt)의 빈 쪽에
      "합성 서식 — 공식 서식 아님" 표시, 서식 번호, 그리고 팀이 만든 좌표 파일(demo/fixtures/form_coords/<서식>.json)의
      입력 칸 상자와 칸 이름만 그린다. 신청자 화면의 서식 입력·담당자 PDF 생성이 같은 좌표로 동작한다.
  apps/savings-officer|savings-applicant/.../brand/jb-logo.png, apps/youth/.../brand/jbyouthhub-logo.png:
      같은 픽셀 크기의 중립 합성 로고("ON:IT 데모").
만들지 않는 것: 공고문·신청서 HWP 원본(서버는 없으면 HWP 내려받기를 숨긴다), jb-banner.png(코드가 쓰지 않음).
원본 서식·로고는 원본 저장소에 그대로 있다. 기관 권리 확인 뒤 제공 여부를 정한다(handoff/10, handoff/12 R6).
--check: 합성 파일이 모두 있고 쪽 수·크기·합성 표시가 맞는지 확인만 한다.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
APPS = ("savings-officer", "savings-applicant", "youth")
PAGE = pymupdf.Rect(0, 0, 595, 841)
#: 원본 서식의 쪽 수 (11-30 측정값, 쪽 크기는 모두 595×841pt).
PAGES = {"서식1": 2, "서식2": 1, "서식3": 1, "서식4": 1, "서식5": 1,
         "job_application": 1, "job_consent": 1, "job_interview_confirmation": 1}
LOGOS = {"savings-officer": ("jb-logo.png", 275, 67), "savings-applicant": ("jb-logo.png", 279, 71),
         "youth": ("jbyouthhub-logo.png", 252, 80)}
MARK = "합성 서식 — 공식 서식 아님 (SYNTHETIC)"


def template(app: str, form: str) -> pymupdf.Document:
    coords = json.loads((ROOT / "apps" / app / "demo/fixtures/form_coords" / f"{form}.json").read_text(encoding="utf-8"))
    doc = pymupdf.open()
    for number in range(PAGES[form]):
        page = doc.new_page(width=PAGE.width, height=PAGE.height)
        page.insert_text((36, 30), MARK, fontname="korea", fontsize=9, color=(0.6, 0.1, 0.1))
        page.insert_text((36, 44), f"{coords.get('public_form') or form} 합성 대체본 · {number + 1}/{PAGES[form]}쪽 · ON:IT 데모",
                         fontname="korea", fontsize=8, color=(0.4, 0.4, 0.4))
        page.draw_rect(pymupdf.Rect(24, 54, PAGE.width - 24, PAGE.height - 24), color=(0.75, 0.75, 0.75), width=0.6)
    for key, field in coords.get("fields", {}).items():
        page = doc[int(field.get("page", 0))]
        box = pymupdf.Rect(field.get("box") or (field["x"], field["y"] - 10, field["x"] + 40, field["y"] + 2))
        page.draw_rect(box, color=(0.55, 0.65, 0.85), width=0.5)
        page.insert_text((box.x0, box.y0 - 1.5), key, fontname="helv", fontsize=4.5, color=(0.45, 0.5, 0.65))
    doc.set_metadata({"title": f"{form} (synthetic)", "author": "ON:IT synthetic", "subject": MARK, "creator": "scripts/make_synthetic_assets.py",
                      "producer": "PyMuPDF", "creationDate": "D:20261130000000", "modDate": "D:20261130000000"})
    return doc


def logo(name: str, width: int, height: int) -> bytes:
    doc = pymupdf.open(); page = doc.new_page(width=width, height=height)
    page.draw_rect(page.rect, color=None, fill=(0.93, 0.95, 0.98))
    page.draw_rect(pymupdf.Rect(2, 2, width - 2, height - 2), color=(0.25, 0.4, 0.7), width=1.5)
    text, size = "ON:IT 합성 로고", min(13.0, height / 5)
    text_width = pymupdf.get_text_length(text, fontname="korea", fontsize=size)
    page.insert_text(((width - text_width) / 2, height / 2 + size / 3), text, fontname="korea", fontsize=size,
                     color=(0.15, 0.3, 0.6))
    return page.get_pixmap(alpha=False).tobytes("png")


def main(check: bool) -> int:
    bad = 0
    for app in APPS:
        folder = ROOT / "apps" / app / "demo/fixtures/templates"
        folder.mkdir(parents=True, exist_ok=True)
        for form, pages in PAGES.items():
            path = folder / f"{form}.pdf"
            if not check:
                template(app, form).save(path, garbage=4, deflate=True)
            with pymupdf.open(path) as doc:
                ok = len(doc) == pages and all(p.rect == PAGE for p in doc) and MARK in doc[0].get_text()
            bad += not ok
            print(("OK   " if ok else "BAD  ") + str(path.relative_to(ROOT)))
        name, width, height = LOGOS[app]
        path = ROOT / "apps" / app / "demo/frontend/src/assets/brand" / name
        if not check:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(logo(name, width, height))
        pix = pymupdf.Pixmap(str(path))
        ok = (pix.width, pix.height) == (width, height)
        bad += not ok
        print(("OK   " if ok else "BAD  ") + str(path.relative_to(ROOT)))
    print("SYNTHETIC_ASSETS_OK" if not bad else f"SYNTHETIC_ASSETS_BAD {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main("--check" in sys.argv))
