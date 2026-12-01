"""Correct prior TextWriter render-state resets; retain first coverage results.

These are correlated synthetic regression controls, never independent accuracy.
"""
from pathlib import Path
import argparse,hashlib,json,os,re,sys
B=Path(__file__).resolve().parent;R=B.parents[2];D=B/'corrected-coverage'
p=argparse.ArgumentParser();p.add_argument('mode',choices=['generate','evaluate']);p.add_argument('--label',default='fixed');p.add_argument('--source-root',type=Path,default=R);a=p.parse_args()
os.environ.update(ENGINE_V2_OCR='own',JBAI_API_KEY='',JBAI_ALLOW_REAL_DOCS='false',PROGRAM_LLM_ENABLED='false')
sys.path.insert(0,str((a.source_root/'apps/savings-officer').resolve()))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
if a.mode=='generate':
 import pymupdf as f
 D.mkdir(exist_ok=False);rows=[]
 for r in json.loads((B/'supplement/gold.json').read_text()):
  if r['variant']!='normal':continue
  normal=D/r['path']
  with f.open(B/'supplement'/r['path']) as doc:
   if r['kind']=='consent':doc[0].insert_text((45,35),'행정정보 공동이용 사전동의서',fontname='korea',fontsize=12)
   doc.save(normal)
  rows.append({**r,'path':normal.name,'sha256':sha(normal)})
  hidden=D/(r['kind']+'-render3.pdf')
  with f.open(normal) as doc:
   for page in doc:
    for x in page.get_contents():
     doc.update_stream(x,b'BT 3 Tr ET\n'+re.sub(rb'\b[0-7]\s+Tr\b',b'3 Tr',doc.xref_stream(x)))
   doc.save(hidden)
   doc[0].get_pixmap(dpi=100).save(D/(hidden.stem+'.png'))
  rows.append({**r,'path':hidden.name,'variant':'render3','sha256':sha(hidden)})
 (D/'gold.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
 (D/'freeze.json').write_text(json.dumps({'kind':'corrected authored regression controls; retains prior unsuccessful challenge','runner_sha256':sha(Path(__file__)),'files':{r['path']:r['sha256'] for r in rows}},indent=2)+'\n')
 print('FROZEN',len(rows));raise SystemExit()
# Reuse the same frozen evaluation protocol with an explicit separate input/output folder.
# This does not alter the original supplement.py or its first evaluation evidence.
source=(B/'supplement.py').read_text().replace("D=BASE/'supplement'","D=BASE/'corrected-coverage'")
sys.argv=[str(B/'supplement.py'),'evaluate','--label',a.label,'--source-root',str(a.source_root.resolve())]
exec(compile(source,str(B/'supplement.py'),'exec'),{'__file__':str(B/'supplement.py'),'__name__':'__main__'})
