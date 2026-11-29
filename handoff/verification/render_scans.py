"""Render fictitious image-only (no text layer) PDFs for OCR checks. Run from a repo root."""
import io, sys
from pathlib import Path
import pymupdf
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, '.')
from engine_v2.tests import p2_resident_samples as rs

OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
FONT = "/System/Library/Fonts/AppleSDGothicNeo.ttc"
A4 = (1654, 2339)  # 200 dpi

def render_words(words, size):
    im = Image.new("RGB", size, "white"); d = ImageDraw.Draw(im)
    for w in words:
        (x0, y0, x1, y1), text = w.bbox_px, w.text
        d.text((x0, y0), text, font=ImageFont.truetype(FONT, max(12, int((y1 - y0) * 0.85))), fill="black")
    return im

def render_lines(lines, size=A4, px=44):
    im = Image.new("RGB", size, "white"); d = ImageDraw.Draw(im); f = ImageFont.truetype(FONT, px)
    for i, line in enumerate(lines):
        d.text((170, 220 + int(px * 1.9) * i), line, font=f, fill="black")
    return im

def image_pdf(path, images):
    with pymupdf.open() as doc:
        for im in images:
            buf = io.BytesIO(); im.save(buf, format="PNG")
            doc.new_page(width=595, height=842).insert_image(pymupdf.Rect(0, 0, 595, 842), stream=buf.getvalue())
        doc.save(path)

image_pdf(OUT / "SCAN-normal-resident-abstract.pdf", [render_words(p[1].words, p[0].pixel_size) for p in rs.resident()])
image_pdf(OUT / "SCAN-enrollment-certificate.pdf", [render_lines(["재 학 증 명 서", "성    명 : " + rs.NAME, "생년월일 : 1999-01-01",
    "소    속 : 가상대학교 공과대학", "학적상태 : 재학", "위 사람은 본 대학교에 재학 중임을 증명합니다.", "발급일자 : 2026.03.03", "가상대학교 총장"])])
image_pdf(OUT / "SCAN-resident-register.pdf", [render_lines(["주민등록표", "( 등 본 )", "이 등본은 세대별 주민등록표의 원본내용과 틀림없음을 증명합니다.",
    "세대주 성명 : " + rs.NAME, "세대주 및 관계 : 본인", "주소 : 전라북도 전주시 완산구 효자동 456", "발급일 : 2026년 3월 3일", "전북특별자치도 전주시장"])])
image_pdf(OUT / "SCAN-unknown-document.pdf", [render_lines(["가상 동아리 회의록", "일시 : 2026.03.03", "장소 : 가상회의실", "안건 : 봄 행사 준비",
    "참석 : 가상인 외 4명", "결정 : 다음 회의에서 예산 확정"])])
print("identity:", rs.NAME, rs.BIRTH, "issue:", rs.ISSUE)
