"""Replay the existing v3 corpus; discovery/regression only, never a new sample."""
from pathlib import Path
from dataclasses import asdict
from datetime import date
import argparse,json,hashlib,os,sys
B=Path(__file__).resolve().parent;R=B.parents[2];P=R/'handoff/verification/interview-safety-20261130/independent-final-v3'
p=argparse.ArgumentParser();p.add_argument('--app',choices=['youth','savings-officer'],required=True);p.add_argument('--source-root',type=Path,default=R);p.add_argument('--label',default='fixed');a=p.parse_args()
os.environ.update(ENGINE_V2_OCR='own',JBAI_API_KEY='',JBAI_ALLOW_REAL_DOCS='false',PROGRAM_LLM_ENABLED='false')
sys.path.insert(0,str((a.source_root/'apps'/a.app).resolve()))
from demo.backend.ocr import read_document
from demo.backend.upload_assessment import assess_upload
from demo.backend.rules.programs import get_program
from demo.backend.rules.required_docs import ApplicantDocInput,DocRequirement,WorkCategory,build_checklist,find_slot
from demo.backend.rules.doc_types import DocType
from demo.backend.rules.subsidy import Selection,SubsidyType
from demo.backend.rules.identity import Identity
reqs=build_checklist(get_program('job_package' if a.app=='youth' else 'double_savings'),ApplicantDocInput(work_category=WorkCategory.BUSINESS,
 subsidy_selections=[Selection(SubsidyType.INTERVIEW,1),Selection(SubsidyType.SUIT,1,receipts=[46300]),Selection(SubsidyType.CERTIFICATE,1,receipts=[23000])]))
slots={'interview':'interview_1_confirmation','exam':'certificate_1_exam','receipt':'suit_1_receipt','qualification':'nhis_qualification','business':'work_proof','resident':'resident_abstract'}
D=B/'prior-v3';D.mkdir(exist_ok=True);out=D/(a.label+'-'+a.app+'.json');assert not out.exists();rows=[]
for g in json.loads((P/'gold.json').read_text()):
 if g['app']!=a.app:continue
 path=P/g['path'];assert hashlib.sha256(path.read_bytes()).hexdigest()==g['sha256']
 req=DocRequirement('v3_manual_other',DocType.UNKNOWN,'추가 증빙',check_declared_date=False,date_basis='none') if g['kind']=='manual_other' else find_slot(reqs,slots[g['kind']])
 declared=date(2026,11,14) if req.check_declared_date and g['kind']!='resident' else None
 ocr,result=assess_upload(path,req,identity=Identity('문하람',date(1998,2,16)),declared=declared,checklist=reqs,receipt_amount=46300,reader=read_document)
 rows.append(dict(id=g['id'],source_sha256=g['sha256'],reference=g['reference'],status=result.status,ocr=asdict(ocr),findings=[f.as_dict() for f in result.findings]))
 out.write_text(json.dumps(rows,ensure_ascii=False,indent=2,default=str)+'\n')
 print(g['id'],result.status,flush=True)
