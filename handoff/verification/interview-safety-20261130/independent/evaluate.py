"""Evaluate frozen new PDFs against an explicitly supplied product checkout.

Run in separate processes for each app, whose module package names overlap.
This is direct production OCR plus upload assessment, not an HTTP/API test.
"""
import argparse
from pathlib import Path
import os
import sys
import hashlib
import json
from dataclasses import asdict
from datetime import date
from collections import Counter, defaultdict

p=argparse.ArgumentParser()
p.add_argument('--root',type=Path,required=True)
p.add_argument('--app',choices=['youth','savings-officer'],required=True)
p.add_argument('--output',type=Path,required=True)
args=p.parse_args()
base=Path(__file__).resolve().parent
freeze=json.loads((base/'freeze.json').read_text())
for relative,sha in freeze['sha256'].items():
    assert hashlib.sha256((base/relative).read_bytes()).hexdigest()==sha, relative
assert not args.output.exists(), 'Preserve prior result; use a new output filename.'
sys.path.insert(0,str(args.root/'apps'/args.app))
os.environ['OCR_ALLOW_FIXTURES']='0'
from demo.backend.ocr import read_document
from demo.backend.upload_assessment import assess_upload
from demo.backend.rules.programs import get_program
from demo.backend.rules.required_docs import ApplicantDocInput, WorkCategory, build_checklist, find_slot
from demo.backend.rules.subsidy import Selection,SubsidyType
from demo.backend.rules.identity import Identity
from demo.backend.rules.facts import build_facts

program=get_program('job_package' if args.app=='youth' else 'double_savings')
applicant=ApplicantDocInput(work_category=WorkCategory.BUSINESS,subsidy_selections=[
    Selection(SubsidyType.INTERVIEW,1),Selection(SubsidyType.SUIT,1,receipts=[38500]),
    Selection(SubsidyType.CERTIFICATE,1,receipts=[20000])])
checklist=build_checklist(program,applicant)
slots={'interview':'interview_1_confirmation','exam':'certificate_1_exam','receipt':'suit_1_receipt',
       'qualification':'nhis_qualification','business':'work_proof','resident':'resident_abstract'}
gold=[g for g in json.loads((base/'gold.json').read_text()) if g['app']==args.app]
records=[]
for g in gold:
    req=find_slot(checklist,slots[g['kind']])
    assert req is not None,slots[g['kind']]
    calls=[]
    def reader(*call_args):
        calls.append(str(call_args[0]))
        return read_document(*call_args)
    row=dict(id=g['id'],reference=g['reference'],kind=g['kind'],variant=g['variant'])
    try:
        ocr,result=assess_upload(base/g['path'],req,identity=Identity('윤가온',date(1997,8,19)),
            declared=date(2026,9,23) if req.check_declared_date else None,
            checklist=checklist,receipt_amount=38500,reader=reader)
        facts=build_facts({},[dict(document_id=1,doc_type=str(ocr.detected_doc_type or req.doc_type),
             status=result.status,fields=ocr.fields,bboxes=ocr.bboxes_as_dict(),
             confidence=ocr.confidence,fallback_reason=ocr.fallback_reason)])
        row.update(status=result.status,findings=[f.as_dict() for f in result.findings],ocr=asdict(ocr),
                   downstream_facts=asdict(facts),reader_calls=len(calls),
                   acceptable_status=result.status in g['allowed_statuses'])
        norm=lambda v:''.join(str(v or '').split())
        row['field_outcomes']={k:('missing' if not ocr.fields.get(k) else
            'exact' if norm(ocr.fields[k])==norm(v) else 'wrong_nonempty') for k,v in g['fields'].items()}
        row['absent_values_returned']={k:ocr.fields[k] for k in g['absent'] if ocr.fields.get(k)}
    except Exception as exc:
        row.update(status='ERROR',exception=repr(exc),reader_calls=len(calls),acceptable_status=False)
    records.append(row)
    print(json.dumps({k:row[k] for k in ['id','status','acceptable_status']},ensure_ascii=False),flush=True)

def count_reference(reference,status=None):
    subset=[r for r in records if r['reference']==reference]
    return dict(n=sum(r['status']==status for r in subset) if status else len(subset),denominator=len(subset))
fields=defaultdict(Counter)
for row in records:
    for key,result in row.get('field_outcomes',{}).items(): fields[key][result]+=1
summary=dict(n_documents=len(gold),app=args.app,status_distribution=dict(Counter(r['status'] for r in records)),
    false_pass={ref:count_reference(ref,'PASS') for ref in ['INELIGIBLE','UNDETERMINED','MANUAL']},
    false_fail=count_reference('ELIGIBLE','FAIL'),normal_pass=count_reference('ELIGIBLE','PASS'),
    review=dict(n=sum(r['status']=='NEEDS_REVIEW' for r in records),denominator=len(records)),
    fields={k:{**dict(v),'denominator':sum(v.values())} for k,v in fields.items()},
    absent=dict(n=sum(len(r.get('absent_values_returned',{})) for r in records),
                denominator=sum(len(g['absent']) for g in gold)),
    unexpected=[r['id'] for r in records if not r['acceptable_status']],
    errors=[r['id'] for r in records if r['status']=='ERROR'],
    receipt_reader_calls=sum(r['reader_calls'] for r in records if r['kind']=='receipt'),
    api_storage_consistency={'n':None,'denominator':0,'reason':'No HTTP/DB tests in this direct assessment runner.'})
args.output.parent.mkdir(parents=True,exist_ok=True)
args.output.write_text(json.dumps(dict(summary=summary,records=records),ensure_ascii=False,indent=2,default=str)+'\n')
print(json.dumps(summary,ensure_ascii=False))
