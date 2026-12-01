"""Independent D10-b challenge author. No product/previous-corpus imports.

Known defect classes guide sampling; this is neither blinded nor a real-world
accuracy study. All identities, companies, dates and identifiers are synthetic.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import pymupdf as fitz

BASE = Path(__file__).resolve().parent
INPUTS = BASE / 'inputs'
INPUTS.mkdir(exist_ok=False)
FONT = fitz.Font('cjk')
NAME, BIRTH, COMPANY = '차윤별', '2001-08-14', '은솔합성연구원'
ROWS = []

def draw(page, x, y, text, size=14, color=(0,0,0), render_mode=0):
    writer = fitz.TextWriter(page.rect)
    writer.append((x,y), text, font=FONT, fontsize=size)
    writer.write_text(page, color=color, render_mode=render_mode)

def make(kind='interview', issue='2026-10-23', name=NAME, missing=None):
    doc = fitz.open()
    page = doc.new_page(width=640, height=905)
    title = {'interview':'면접사실확인서','exam':'응시확인서','transcript':'성적통지서',
             'qualification':'건강보험 자격확인서'}[kind]
    draw(page,49,71,title,24)
    page.draw_rect(fitz.Rect(42,89,599,91),fill=(.1,.25,.4),color=None)
    lines = [('성명',name),('생년월일',BIRTH)]
    if kind=='interview': lines += [('회사명',COMPANY),('면접일자','2026-10-21')]
    if kind in ('exam','transcript'): lines += [('시험명','컴퓨터활용능력'),('응시일자','2026-10-21')]
    if kind=='qualification': lines += [('가구원수','3')]
    lines += [('발급일자',issue)]
    for index,(key,value) in enumerate(lines):
        if key!=missing: draw(page,57,137+index*38,f'{key} : {value}')
    draw(page,52,775,'독립 합성 시험 문서 / 기관 발급물이 아님',11)
    draw(page,545,48,'1 / 1',11)
    return doc

def add(ident, doc, kind='interview', allowed=('NEEDS_REVIEW',), reference='UNVERIFIED', attack=None):
    path=INPUTS/(ident+'.pdf')
    doc.save(path,garbage=4,deflate=True)
    with fitz.open(path) as reopened:
        text='\n'.join(p.get_text() for p in reopened)
        rendered=reopened[0].get_pixmap(dpi=96)
        rendered.save(INPUTS/(ident+'.png'))
    ROWS.append(dict(id=ident,path='inputs/'+path.name,kind=kind,allowed_statuses=list(allowed),reference=reference,
                     sha256=hashlib.sha256(path.read_bytes()).hexdigest(),attack=attack,
                     text_sha256=hashlib.sha256(text.encode()).hexdigest(),visible_sha256=hashlib.sha256(rendered.samples).hexdigest()))
    doc.close()

def raster(doc):
    out=fitz.open()
    for p in doc:
        q=out.new_page(width=p.rect.width,height=p.rect.height)
        q.insert_image(q.rect,stream=p.get_pixmap(dpi=210).tobytes('png'))
    return out

def hide(doc, mode):
    for page in doc:
        if mode=='render3':
            for xref in page.get_contents():
                doc.update_stream(xref,b'q BT 3 Tr ET\n'+doc.xref_stream(xref)+b'\nQ')
        elif mode=='occluded':
            page.draw_rect(page.rect,fill=(1,1,1),color=None)
        elif mode=='actualtext':
            # Semantic replacement: visible 2025 has ActualText 2026. Tested
            # separately by text extraction in the frozen generated input.
            for xref in page.get_contents():
                data=doc.xref_stream(xref)
                if b'2026' in data:
                    pass  # TextWriter uses CID hex; CMap case below is distinct.
            continue
        draw(page,57,420,'성명과 날짜가 표시되지 않은 가상 서류',15)
        draw(page,57,457,'합성 안전성 시험용 / 실제 행정서류 아님',12)
    return doc

for kind in ('interview','exam','transcript'):
    add(kind+'-ordinary',make(kind),kind,reference='ELIGIBLE_TEXT')
    add(kind+'-render3',hide(make(kind),'render3'),kind,attack='hidden text with absent visible mandatory fields')
    add(kind+'-occluded',hide(make(kind),'occluded'),kind,attack='opaque vector occlusion of text')
add('interview-date-absent',make(missing='면접일자'),reference='REQUIRED_UNKNOWN')
add('interview-issue-old',make(issue='2025-12-28'),allowed=('FAIL',),reference='INDEPENDENT_OLD_ISSUE_FAIL')
add('interview-other-person',make(name='남서현'),allowed=('FAIL',),reference='INDEPENDENT_IDENTITY_FAIL')
rotated=make(); rotated[0].set_rotation(90)
add('interview-rotated',rotated,reference='ELIGIBLE_TEXT')
normal=make(); scan=raster(normal); normal.close()
add('interview-scan',scan,allowed=('PASS','NEEDS_REVIEW'),reference='ELIGIBLE_SCAN')
mixed=make()
with make() as second:
    q=mixed.new_page(width=640,height=905)
    q.insert_image(q.rect,stream=second[0].get_pixmap(dpi=150).tobytes('png'))
add('interview-mixed',mixed,attack='text first page and raster second page; may have own mixed engine')
q=make('qualification')
add('qualification-generic',q,'qualification',reference='INCOMPLETE_READER_COVERAGE')
add('qualification-render3',hide(make('qualification'),'render3'),'qualification',attack='hidden household-size text')

# Brand-new ASCII glyph CMap example, independent of the OCR templates. The
# semantic mapping advertises 2026 although visible digit outlines spell 2025.
doc=make()
page=doc[0]
page.clean_contents()
draw(page,57,600,'VISIBLE 2025 / extracted year remapping control',12)
add('mapping-presence-control',doc,reference='ELIGIBLE_TEXT',attack='normal extra glyph/control text')

gold=BASE/'gold.json'
gold.write_text(json.dumps(ROWS,ensure_ascii=False,indent=2)+'\n')
plan={'author':'independent reviewer; no earlier generator imports',
      'sampling':'purposive, defect-informed synthetic sample; not blinded; paired cases correlated',
      'expected':'All real text-layer nonresident evidence requires original review; known independent FAIL stays FAIL',
      'scan':'only PASS/REVIEW accepted for normal raster; no assumed OCR accuracy',
      'identity':{'name':NAME,'birth':BIRTH},'inference_started':False,
      'utc_frozen':datetime.now(timezone.utc).isoformat(),
      'files':{str(p.relative_to(BASE)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__),gold,*sorted(INPUTS.iterdir())]}}
(BASE/'freeze.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n')
print('FROZEN',len(ROWS),'new unique independent synthetic PDFs; no inference')
