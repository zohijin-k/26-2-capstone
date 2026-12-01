import sys,json,hashlib
from datetime import date
from dataclasses import replace
from pathlib import Path
sys.path.insert(0,'apps/youth')
from engine_v2.tests.test_interview_confirmation import page,wd
from engine_v2.extractors.interview_confirmation import extract
from demo.backend.ocr.localocr import _from_job_doc
from demo.backend.ocr.base import OcrResult
from demo.backend.rules.doc_check import check_document,to_engine_spec
from demo.backend.rules.required_docs import DocRequirement
from demo.backend.rules.doc_types import DocType
from demo.backend.rules.document_dates import decision_date_confidence
from demo.backend.rules.identity import Identity
from demo.backend.tests.test_document_date_parity import fact
from demo.backend.engine_adapter import to_engine_documents,engine_check_single_document
results=[]

def check(case,read,req,expect,code=None,declared=None):
 result=check_document(req,read,declared,'pdf',Identity('김가상',date(1999,1,1)))
 converted=to_engine_documents([fact(req,read,declared,status=result.status)],[req])[0]
 codes={f.code.value for f in engine_check_single_document(converted,to_engine_spec(req))}
 ok=result.status==expect and (code is None or code in result.codes and code in codes)
 results.append({'case':case,'status':result.status,'expected':expect,'global':read.confidence,'selected_date_confidence':converted.date_confidence,'codes':result.codes,'reuse_codes':sorted(codes),'ok':ok})
 return read
base=DocRequirement('interview_1_confirmation',DocType.INTERVIEW_CONFIRMATION,'면접확인서',min_issue_date=date(2026,1,1))
for scenario,lowindex in [('normal',None),('birth_low',2),('event_low',4),('issue_low',5)]:
 words=[wd(10,10,'면접확인서',40),wd(10,20,'성명 김가상',40),wd(10,30,'생년월일 1999-01-01',40),wd(10,40,'회사명 온잇합성',40),wd(10,50,'면접일 2024-12-01',40),wd(10,60,'발급일자 2025-01-01',40)]
 if lowindex is not None:words[lowindex]=replace(words[lowindex],confidence=.1)
 pages=[page(words)];read=_from_job_doc(extract(pages,today=date(2026,12,1)),pages)
 check(scenario,read,base,'NEEDS_REVIEW' if scenario=='issue_low' else 'FAIL',None if scenario=='issue_low' else 'DOCUMENT_ISSUED_TOO_EARLY')
 if scenario=='birth_low': lowbirth=read
 if scenario=='event_low': lowevent=read
check('basis_switch_to_uncertain_event',lowevent,replace(base,date_basis='interview_date'),'NEEDS_REVIEW')
check('hidden_text_overrides_high_issue',replace(lowbirth,fallback_reason='TEXT_NOT_SHOWN:1'),base,'NEEDS_REVIEW')
check('unchecked_text_overrides_high_issue',replace(lowbirth,fallback_reason='TEXT_SHOWN_UNCHECKED:RESOURCE_LIMIT'),base,'NEEDS_REVIEW')
changed={**lowbirth.fields,'발급일':'2024-01-01'}
check('changed_value_breaks_metadata_binding',replace(lowbirth,fields=changed),base,'NEEDS_REVIEW')
for confidence in [.84,.85,.95]:
 fields={k:v for k,v in lowbirth.fields.items() if k!='판정날짜신뢰도'}
 check('legacy_scalar_'+str(confidence),replace(lowbirth,confidence=confidence,fields=fields),base,'FAIL' if confidence>=.85 else 'NEEDS_REVIEW','DOCUMENT_ISSUED_TOO_EARLY' if confidence>=.85 else None)
for variant in ['bad_json','missing_label','bool','nan','inf','negative','over_one','mismatch']:
 entry={'value':'2025-01-01','confidence':.99}
 if variant=='bool':entry['confidence']=True
 if variant=='nan':entry['confidence']=float('nan')
 if variant=='inf':entry['confidence']=float('inf')
 if variant=='negative':entry['confidence']=-.1
 if variant=='over_one':entry['confidence']=1.1
 if variant=='mismatch':entry['value']='2026-11-22'
 encoded='{' if variant=='bad_json' else json.dumps({} if variant=='missing_label' else {'발급일':entry})
 check('metadata_'+variant,replace(lowbirth,confidence=.95,fields={**lowbirth.fields,'판정날짜신뢰도':encoded}),base,'NEEDS_REVIEW')
# Separate max and declared comparisons also preserve the reliable date failure.
for variant,req,declared,code in [('max',replace(base,min_issue_date=None,max_issue_date=date(2024,12,31)),None,'DOCUMENT_ISSUED_AFTER_APPLICATION'),('declared',replace(base,min_issue_date=None,check_declared_date=True),date(2024,12,31),'DECLARED_DATE_MISMATCH')]:
 check(variant+'_with_low_birth',lowbirth,req,'FAIL',code,declared)
source_files=['apps/youth/demo/backend/rules/document_dates.py','apps/youth/demo/backend/ocr/localocr.py','apps/youth/demo/backend/rules/doc_check.py','apps/youth/demo/backend/engine_adapter.py','apps/youth/engine/models.py','apps/youth/engine/stage1_document_check.py']
out={'scope':'working diff per-date independent review; synthetic development checks, not new performance denominator','source_sha256':{p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in source_files},'passed':sum(r['ok'] for r in results),'total':len(results),'checks':results}
Path('.run/independent-code-review/recheck-date-confidence.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False));assert all(r['ok'] for r in results)
