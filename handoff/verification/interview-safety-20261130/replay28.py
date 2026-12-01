"""Replay former fresh28 as regression only; never overwrite its original study."""
import argparse,json,os,sys,hashlib,subprocess
from pathlib import Path
from collections import Counter
from datetime import date
p=argparse.ArgumentParser();p.add_argument('--app',required=True);args=p.parse_args()
BASE=Path(__file__).resolve().parent;ROOT=BASE.parents[2]
OLD=BASE/'prior-final-acceptance'
sys.path.insert(0,str(ROOT/'apps'/args.app));os.environ.update(ENGINE_V2_OCR='own',JBAI_ALLOW_REAL_DOCS='false',JBAI_API_KEY='',PROGRAM_LLM_ENABLED='false')
from demo.backend.ocr import read_document
from demo.backend.rules.doc_types import DocType
from demo.backend.rules.identity import Identity
from demo.backend.rules.programs import PROGRAMS
from demo.backend.rules.required_docs import ApplicantDocInput,WorkCategory,build_checklist
from demo.backend.rules.subsidy import Selection,SubsidyType
from demo.backend.upload_assessment import assess_upload
checklist=build_checklist(PROGRAMS['job_package' if args.app=='youth' else 'double_savings'],ApplicantDocInput(work_category=WorkCategory.EMPLOYEE,subsidy_selections=[Selection(item_type=SubsidyType.SUIT,count=1)]))
rows=[]
for spec in json.loads((OLD/'fresh28-v1/gold.json').read_text())['rows']:
 path=OLD/'fresh28-v1'/spec['file'];assert hashlib.sha256(path.read_bytes()).hexdigest()==spec['sha256']
 requested=DocType(spec['requested_type']);req=next((r for r in checklist if r.upload and r.doc_type==requested),None)
 row={**spec,'applicable':req is not None,'status':'NOT_ASSESSED'}
 if req:
  calls=[]
  def reader(*args):calls.append(1);return read_document(*args)
  ocr,result=assess_upload(path,req,identity=Identity('최가상',date(1995,9,26)),checklist=checklist,reader=reader)
  row.update(status=result.status,fields=ocr.fields,findings=[f.as_dict() for f in result.findings],confidence=ocr.confidence,reader_calls=len(calls))
 rows.append(row)
oldrows=[json.loads(line) for line in (OLD/'evidence'/(args.app+'-fresh28.jsonl')).read_text().splitlines()][1:]
result={'classification':'Former independent fresh28 is regression only','head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'app':args.app,'total_documents':28,'applicable':sum(r['applicable'] for r in rows),'before':dict(Counter(r['status'] for r in oldrows if r['applicable'])),'after':dict(Counter(r['status'] for r in rows if r['applicable'])),'rows':rows}
path=BASE/('regression28-'+args.app+'.json');assert not path.exists();path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(result['app'],result['before'],result['after'])
