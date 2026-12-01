"""Correct the first daily TextWriter hiding attempt; retain its original evidence.

The first daily-hidden-missing input displays its fields in PDF.js and is an
ordinary text control, not a proven visible-mismatch counterexample.
"""
from pathlib import Path
import sys,json,hashlib,re
B=Path(__file__).resolve().parent;D=B/'daily-corrected';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
if sys.argv[1]=='generate':
 import pymupdf as f
 D.mkdir(exist_ok=False)
 (D/'daily-normal.pdf').write_bytes((B/'controls/daily-normal.pdf').read_bytes())
 with f.open(D/'daily-normal.pdf') as doc:
  for page in doc:
   for x in page.get_contents():doc.update_stream(x,b'BT 3 Tr ET\n'+re.sub(rb'\b[0-7]\s+Tr\b',b'3 Tr',doc.xref_stream(x)))
  doc.save(D/'daily-render3.pdf')
  doc[0].get_pixmap(dpi=100).save(D/'daily-render3.png')
 rows=[dict(kind='daily',slot='work_proof',category='지역가입자·피부양자',name='가짜이름',birth='1990-01-01',variant=v,
    path='daily-'+v+'.pdf',sha256=sha(D/('daily-'+v+'.pdf'))) for v in ('normal','render3')]
 (D/'gold.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
 (D/'freeze.json').write_text(json.dumps(dict(kind='authored corrected daily representation; previous failed hiding retained',runner_sha256=sha(Path(__file__)),files={r['path']:r['sha256'] for r in rows}),indent=2)+'\n')
else:
 source=(B/'supplement.py').read_text().replace("D=BASE/'supplement'","D=BASE/'daily-corrected'")
 sys.argv=[str(B/'supplement.py'),*sys.argv[1:]]
 exec(compile(source,str(B/'supplement.py'),'exec'),{'__file__':str(B/'supplement.py'),'__name__':'__main__'})
