"""Authored paper-consent coverage control with explicit issue label; not independent."""
from pathlib import Path
import sys,json,hashlib,re
B=Path(__file__).resolve().parent;D=B/'consent-issued';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
if sys.argv[1]=='generate':
 import pymupdf as f
 D.mkdir(exist_ok=False)
 with f.open(B/'corrected-coverage/consent-normal.pdf') as doc:
  doc[0].insert_text((45,115),'발급일자 : 2026-11-22',fontname='korea',fontsize=10)
  doc.save(D/'consent-normal.pdf')
 with f.open(D/'consent-normal.pdf') as doc:
  for page in doc:
   for x in page.get_contents():doc.update_stream(x,b'BT 3 Tr ET\n'+re.sub(rb'\b[0-7]\s+Tr\b',b'3 Tr',doc.xref_stream(x)))
  doc.save(D/'consent-render3.pdf')
 rows=[dict(kind='consent',slot='admin_info_consent',category='직장가입자',name='가상인',birth='1990-01-01',variant=v,
    path='consent-'+v+'.pdf',sha256=sha(D/('consent-'+v+'.pdf'))) for v in ('normal','render3')]
 (D/'gold.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
 (D/'freeze.json').write_text(json.dumps(dict(kind='authored corrected consent coverage; no independent accuracy claim',runner_sha256=sha(Path(__file__)),files={r['path']:r['sha256'] for r in rows}),indent=2)+'\n')
else:
 source=(B/'supplement.py').read_text().replace("D=BASE/'supplement'","D=BASE/'consent-issued'")
 sys.argv=[str(B/'supplement.py'),*sys.argv[1:]]
 exec(compile(source,str(B/'supplement.py'),'exec'),{'__file__':str(B/'supplement.py'),'__name__':'__main__'})
