import sys,json,hashlib
from datetime import date
from pathlib import Path
sys.path.insert(0,'apps/youth')
from demo.backend.ocr import read_document,_cap_unshown_text
from demo.backend.ocr.base import OcrResult
from demo.backend.ocr import localocr
from demo.backend.rules.doc_check import check_document,to_engine_spec
from demo.backend.rules.required_docs import DocRequirement
from demo.backend.rules.doc_types import DocType
from demo.backend.rules.identity import Identity
from demo.backend.rules.document_dates import decision_date_confidence
from demo.backend.tests.test_document_date_parity import fact
from demo.backend.engine_adapter import to_engine_documents,engine_check_single_document
from engine_v2.pipeline.limits import OcrWorkloadExceeded
results=[]
req=DocRequirement('interview_1_confirmation',DocType.INTERVIEW_CONFIRMATION,'면접확인서',min_issue_date=date(2026,1,1))
for hidden in (False,True):
 p=Path('.run/independent-code-review/r5-visible-'+str(hidden)+'.pdf');before=hashlib.sha256(p.read_bytes()).hexdigest()
 read=read_document(str(p),DocType.INTERVIEW_CONFIRMATION);result=check_document(req,read,None,'pdf',Identity('김가상',date(1999,1,1)))
 doc=to_engine_documents([fact(req,read,declared=None,status='PASS')],[req])[0]
 codes={f.code.value for f in engine_check_single_document(doc,to_engine_spec(req))}
 expected='NEEDS_REVIEW' if hidden else 'FAIL'
 results.append({'case':'actual_pdf_hidden_'+str(hidden),'input_sha256':before,'status':result.status,'confidence':read.confidence,'fallback_reason':read.fallback_reason,'date_confidence':doc.date_confidence,'reuse_codes':sorted(codes),'ok':result.status==expected and ('DOCUMENT_ISSUED_TOO_EARLY' in codes)==(not hidden) and (not hidden or 'TEXT_NOT_SHOWN' in read.fallback_reason) and before==hashlib.sha256(p.read_bytes()).hexdigest()})
original=localocr.unshown_text_pages
try:
 for variant in ('exception','resource_limit','legacy_low_no_metadata'):
  seen=[]
  def fail(*args):
   seen.append(True)
   if variant=='resource_limit':raise OcrWorkloadExceeded('PAGES')
   raise ValueError('synthetic controlled visibility check failure')
  localocr.unshown_text_pages=fail
  fields={'발급일':'2025-01-01'}
  if variant!='legacy_low_no_metadata':fields['판정날짜신뢰도']=json.dumps({'발급일':{'value':'2025-01-01','confidence':.99}})
  read=OcrResult(confidence=.4,fields=fields)
  _cap_unshown_text(read,'.run/independent-code-review/r5-visible-True.pdf')
  selected=decision_date_confidence(read.fields,'issue_date',read.fallback_reason)
  ok=(not seen and selected is None) if variant=='legacy_low_no_metadata' else (bool(seen) and selected==0 and 'TEXT_SHOWN_UNCHECKED' in read.fallback_reason)
  results.append({'case':variant,'called':bool(seen),'fallback_reason':read.fallback_reason,'selected':selected,'ok':ok})
finally:localocr.unshown_text_pages=original
files=['apps/youth/demo/backend/ocr/__init__.py','apps/youth/demo/backend/rules/document_dates.py','apps/savings-officer/demo/backend/ocr/__init__.py']
out={'scope':'R6 working patch independent actual-PDF and exception/limit controls','source_sha256':{p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in files},'passed':sum(r['ok'] for r in results),'total':len(results),'checks':results}
Path('.run/independent-code-review/recheck-visibility.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False));assert all(r['ok'] for r in results)
