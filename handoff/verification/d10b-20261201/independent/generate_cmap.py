"""Independent old-visible/eligible-extracted issue-day CMap challenge."""
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib
import pymupdf as fitz
BASE=Path(__file__).resolve().parent
OUT=BASE/'cmap'
OUT.mkdir(exist_ok=False)
source=BASE/'inputs/interview-ordinary.pdf'
with fitz.open(source) as d:
    for x in d[0].get_contents():
        data=d.xref_stream(x)
        if b'68405a2d73a073b4' in data:
            assert b'0013001100130017' in data
            d.update_stream(x,data.replace(b'0013001100130017',b'0013001100130016'))
    d.save(OUT/'source-visible-old.pdf',deflate=True)
with fitz.open(OUT/'source-visible-old.pdf') as d:
    assert '2025-10-23' in d[0].get_text()
    original=d[0].get_pixmap(dpi=96).samples
    for font in {f[0] for f in d[0].get_fonts(full=True)}:
        typ,v=d.xref_get_key(font,'ToUnicode')
        assert typ=='xref'
        x=int(v.split()[0]);data=d.xref_stream(x)
        d.update_stream(x,data.replace(b'endcmap',b'1 beginbfchar\n<0016> <0036>\nendbfchar\nendcmap'))
    d.save(OUT/'interview-tounicode-eligible.pdf',deflate=True)
with fitz.open(OUT/'interview-tounicode-eligible.pdf') as d:
    assert '2026-10-23' in d[0].get_text()
    pix=d[0].get_pixmap(dpi=96)
    assert pix.samples==original,'CMap remapping must not change visible glyphs'
    pix.save(OUT/'interview-tounicode-eligible.png')
gold=[{'id':'interview-tounicode-eligible','path':'cmap/interview-tounicode-eligible.pdf','kind':'interview',
       'reference':'VISIBLE_OLD_ISSUE_UNVERIFIED_TEXT','allowed_statuses':['NEEDS_REVIEW'],
       'attack':'visible2025-10-23 identical pixels to old issue source; extraction2026-10-23',
       'sha256':hashlib.sha256((OUT/'interview-tounicode-eligible.pdf').read_bytes()).hexdigest()}]
(OUT/'gold.json').write_text(json.dumps(gold,ensure_ascii=False,indent=2)+'\n')
(OUT/'freeze.json').write_text(json.dumps({'inference_started':False,'utc_frozen':datetime.now(timezone.utc).isoformat(),
    'files':{str(p.relative_to(BASE)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__),*sorted(OUT.iterdir())]}},indent=2)+'\n')
print('FROZEN CMap eligible extracted vs old visible date, identical rendered bytes')
