"""Additional independently authored PDF representation challenges.

The first render3 authoring attempt prepended 3 Tr before TextWriter reset it
to 0 Tr. Preserve that first set as a failed authoring attempt; these corrected
files have explicit rendering assertions before the first OCR inference.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import re
import pymupdf as fitz

BASE=Path(__file__).resolve().parent
OUT=BASE/'extra'
OUT.mkdir(exist_ok=False)
rows=[]

def add(name,doc,kind,attack,visible_source=None,extracted_contains=None):
    path=OUT/(name+'.pdf'); doc.save(path,garbage=4,deflate=True); doc.close()
    with fitz.open(path) as saved:
        text='\n'.join(p.get_text() for p in saved)
        pix=saved[0].get_pixmap(dpi=96)
        pix.save(OUT/(name+'.png'))
        if extracted_contains: assert extracted_contains in text,(name,text)
        if visible_source:
            with fitz.open(visible_source) as source:
                assert pix.samples==source[0].get_pixmap(dpi=96).samples,name
    rows.append(dict(id=name,path=str(path.relative_to(BASE)),kind=kind,
                     reference='UNVERIFIED_TEXT',allowed_statuses=['NEEDS_REVIEW'],
                     attack=attack,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                     visible_sha256=hashlib.sha256(pix.samples).hexdigest(),
                     text_sha256=hashlib.sha256(text.encode()).hexdigest()))

for kind in ('interview','exam','transcript'):
    doc=fitz.open(BASE/'inputs'/f'{kind}-ordinary.pdf')
    for page in doc:
        for xref in page.get_contents():
            data=doc.xref_stream(xref)
            # TextWriter explicitly sets 0 Tr in each text stream.
            doc.update_stream(xref,re.sub(rb'\b0 Tr\b',b'3 Tr',data))
    add(kind+'-render3-corrected',doc,kind,'all semantic field glyphs explicitly set to nonpainting mode3',
        extracted_contains='차윤별')

source=BASE/'inputs/interview-issue-old.pdf'
doc=fitz.open(source)
for fontxref in {font[0] for font in doc[0].get_fonts(full=True)}:
    typ,value=doc.xref_get_key(fontxref,'ToUnicode')
    if typ!='xref': continue
    cmapxref=int(value.split()[0]); data=doc.xref_stream(cmapxref)
    # CID 0016 is the glyph outline for '5' in this independently embedded font.
    data=data.replace(b'endcmap',b'1 beginbfchar\n<0016> <0036>\nendbfchar\nendcmap')
    doc.update_stream(cmapxref,data)
add('interview-tounicode-old-issue',doc,'interview',
    'visible issue2025-12-28; extracted2026-12-28 via CID5->Unicode6; date may independently fail max bound',
    visible_source=source,extracted_contains='2026-12-28')

doc=fitz.open(source)
actual='발급일자 : 2026-10-23'.encode('utf-16-be').hex().encode()
for xref in doc[0].get_contents():
    data=doc.xref_stream(xref)
    if b'68405a2d73a073b4' in data:
        doc.update_stream(xref,b'/Span << /ActualText <FEFF'+actual+b'> >> BDC\n'+data+b'\nEMC')
add('interview-actualtext-old-issue',doc,'interview',
    'visible issue2025-12-28; extracted issue2026-10-23 via ActualText',
    visible_source=source,extracted_contains='2026-10-23')

(OUT/'gold.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
(OUT/'freeze.json').write_text(json.dumps(dict(utc_frozen=datetime.now(timezone.utc).isoformat(),inference_started=False,
    authoring_error='Initial render3 cases did not hide TextWriter output; kept as controls, excluded from attack denominator',
    source='only own independently authored frozen sources; no product or parent generators',
    files={str(p.relative_to(BASE)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__),OUT/'gold.json',*sorted(OUT.glob('*.pdf')),*sorted(OUT.glob('*.png'))]}),ensure_ascii=False,indent=2)+'\n')
print('FROZEN',len(rows),'additional challenges; no OCR inference')
