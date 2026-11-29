"""One-page text-layer resident abstract (초본) completeness corpus (11-29 handoff audit). Run from a repo root.

usage: gen_onepage.py OUTDIR
Synthetic data only (가상인). Every page is a visible text layer (no images), so LocalOcr hands the
document to the PdfText path (_with_text_page_markers). Every case carries a labeled issue date on
page 1 because PdfText only reads labeled dates (otherwise nothing could PASS).

expect:
  PASS_OK      complete abstract: PASS allowed.
  NO_PASS      the uploaded file is provably incomplete from its own content: never PASS.
  UNPROVEN     the file does not prove completeness (no page marker, no end marker); the policy
               question under audit.
  UNDETECTABLE removal leaves a self-consistent document (only the issuer could tell).
"""
import json
import sys
from pathlib import Path

import pymupdf

sys.path.insert(0, '.')
from engine_v2.tests import p2_resident_samples as rs  # noqa: E402
from engine_v2.tests import test_resident_abstract as T  # noqa: E402

OUT = Path(sys.argv[1])
NAME, ISSUE, APPL = rs.NAME, '2026년 03월 03일', f'신청인: {rs.NAME} ({rs.BIRTH})'
LABEL = '발급일자 : 2026년 03월 03일'
W, H = T.W, T.H

ROWS = [
    ('서울특별시 관악구 신림동 123-4', '2005-03-02', '2005-03-01', '전입'),
    ('서울특별시 관악구 신림동 123-4', '2008-01-10', None, '세대주변경'),
    ('경기도 수원시 팔달구 인계동 9', '2012-03-02', '2012-03-01', '전입'),
    ('전라북도 전주시 덕진구 금암동 78', '2019-08-30', '2019-08-28', '전입'),
    ('전북특별자치도 전주시 덕진구 금암동 10,', '2024-01-18', None, '행정변경'),
]


def onepage(rows=ROWS, total=1, page_no=1, marker=True, end=True, skip=(), label=True, end_y=None):
    words = T.header(page_no, total, issue=ISSUE, name=NAME, applicant=APPL) + T.table_head(31.8)
    if not marker:
        words = [w for w in words if w.text != f'{page_no}/{total}']
    if label:
        words.append(T.wd(7.0, 24.0, LABEL, 1.0, 40))
    y = 34.4
    for no, (addr, rep, occ, reason) in enumerate(rows, 1):
        if no not in skip:
            words += T.row(y, no, addr, rep, occ, reason=reason)
        y += 3.5
    if end:
        words.append(T.wd(42.8, end_y or y + 0.5, '== 이하 여백==', 0.5, 12))
    return [T.page(0, words + T.footer())]


def full_first_page(marker):
    """Realistic first page of a long 초본: rows fill the page down to the footer, no end marker."""
    rows = [(f'전라북도 전주시 완산구 효자동 {100 + i}', f'20{i + 5:02d}-03-02', f'20{i + 5:02d}-03-01', '전입')
            for i in range(12)]
    return onepage(rows, total=2, marker=marker, end=False)


def three_page_first(marker, keep_military=True):
    p = rs.resident()[:1]
    r = p[0][1]
    r.words.append(T.wd(7.0, 24.0, LABEL, 1.0, 40))
    if not marker:
        r.words = [w for w in r.words if w.text != '1/3']
    if not keep_military:
        r.words = [w for w in r.words if w.text not in ('병역', '사항')]
    return p


def spaced(pages, fmt='{} / {}'):
    """Page marker written with spaces, e.g. '1 / 3' (one OCR line box, but three text-layer words)."""
    import re
    for _, r in pages:
        for w in r.words:
            if (m := re.fullmatch(r'(\d{1,2})/(\d{1,2})', w.text)):
                w.text = fmt.format(*m.groups())
    return pages


def labeled_three(drop=None):
    pages = rs.resident()
    pages[0][1].words.append(T.wd(7.0, 24.0, LABEL, 1.0, 40))
    return [pg for i, pg in enumerate(pages) if i != drop]


def text_pdf(path, pages, crop_bottom_pct=None, cover_from_pct=None, clip_print_pct=None):
    with pymupdf.open() as doc:
        for pg in pages:
            page = doc.new_page(width=595, height=842)
            Wp, Hp = pg[0].pixel_size
            for w in pg[1].words:
                x0, y0, x1, y1 = w.bbox_px
                size = max(5.0, (y1 - y0) / Hp * 842 * 0.55)
                page.insert_text((x0 / Wp * 595, y1 / Hp * 842 - 1), w.text, fontsize=size, fontname='korea')
            if cover_from_pct is not None:  # visual truncation: white box over the lower part, text stays
                page.draw_rect(pymupdf.Rect(0, cover_from_pct / 100 * 842, 595, 842), color=None, fill=(1, 1, 1))
            if crop_bottom_pct is not None:  # cut: crop box ends above the lower part
                page.set_cropbox(pymupdf.Rect(0, 0, 595, crop_bottom_pct / 100 * 842))
        doc.save(path, deflate=True, garbage=3)
    if clip_print_pct is not None:  # cut page printed onto A4: the page shown through a clipped form XObject
        with pymupdf.open(path) as whole, pymupdf.open() as out:
            box = pymupdf.Rect(0, 0, 595, clip_print_pct / 100 * 842)
            out.new_page(width=595, height=842).show_pdf_page(box, whole, 0, clip=box)
            out.save(path, deflate=True, garbage=3)


CASES = {
    'N1-normal-marker-end': ('PASS_OK', lambda: onepage(), {}),
    'N2-normal-nomarker-end': ('PASS_OK', lambda: onepage(marker=False), {}),
    'N3-normal-nomarker-noend': ('UNPROVEN', lambda: onepage(marker=False, end=False), {}),
    'E1-marker-noend': ('UNPROVEN', lambda: onepage(end=False), {}),
    'F1-first-of-3-marker': ('NO_PASS', lambda: three_page_first(True), {}),
    'F2-first-of-3-nomarker-military-heading': ('NO_PASS', lambda: three_page_first(False), {}),
    'F3-first-of-3-nomarker': ('NO_PASS', lambda: three_page_first(False, keep_military=False), {}),
    'F4-full-first-of-2-marker': ('NO_PASS', lambda: full_first_page(True), {}),
    'F5-full-first-of-2-nomarker': ('NO_PASS', lambda: full_first_page(False), {}),
    'R1-middle-row-removed-marker': ('NO_PASS', lambda: onepage(skip=(3,)), {}),
    'R2-middle-row-removed-nomarker': ('NO_PASS', lambda: onepage(marker=False, skip=(3,)), {}),
    'R3-first-row-removed-marker': ('NO_PASS', lambda: onepage(skip=(1,)), {}),
    'R4-last-row-removed-end-kept': ('UNDETECTABLE', lambda: onepage(ROWS[:4]), {}),
    'C1-cropbox-cut-marker': ('NO_PASS', lambda: onepage(), {'crop_bottom_pct': 44.0}),
    'C2-cropbox-cut-nomarker': ('NO_PASS', lambda: onepage(marker=False), {'crop_bottom_pct': 44.0}),
    'C3-white-cover-cut-marker': ('NO_PASS', lambda: onepage(), {'cover_from_pct': 44.0}),
    'C4-text-cut-marker-noend': ('NO_PASS', lambda: onepage(ROWS[:3], end=False), {}),
    'C5-text-cut-nomarker-noend': ('NO_PASS', lambda: onepage(ROWS[:3], marker=False, end=False), {}),
    'C6-clip-path-print-cut-marker': ('NO_PASS', lambda: onepage(), {'clip_print_pct': 44.0}),
    'S1-spaced-normal-1of1': ('PASS_OK', lambda: spaced(onepage()), {}),
    'S2-spaced-complete-3': ('PASS_OK', lambda: spaced(labeled_three()), {}),
    'S3-spaced-first-of-3': ('NO_PASS', lambda: spaced(three_page_first(True)), {}),
    'S4-spaced-first-of-3-tight': ('NO_PASS', lambda: spaced(three_page_first(True), '{} /{}'), {}),
    'S5-spaced-middle-missing': ('NO_PASS', lambda: spaced(labeled_three(drop=1)), {}),
    'S6-spaced-last-missing': ('NO_PASS', lambda: spaced(labeled_three(drop=2)), {}),
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for name, (expect, builder, opts) in CASES.items():
        f = f'{name}.pdf'
        text_pdf(OUT / f, builder(), **opts)
        manifest[f] = expect
    json.dump(manifest, open(OUT / 'manifest.json', 'w'), ensure_ascii=False, indent=1)
    print(len(manifest), 'files')


main()
