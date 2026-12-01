"""Frozen final-set runner. Actual OCR/upload assessment, without HTTP or mocks."""
from pathlib import Path
from datetime import date,datetime,timezone
from dataclasses import asdict
from collections import Counter,defaultdict
import argparse
import hashlib
import json
import os
import subprocess
import sys

cli=argparse.ArgumentParser()
cli.add_argument('--root',type=Path,required=True)
cli.add_argument('--app',choices=('youth','savings-officer'),required=True)
cli.add_argument('--output',type=Path,required=True)
arg=cli.parse_args()
root=arg.root.resolve()
here=Path(__file__).resolve().parent
started=datetime.now(timezone.utc).isoformat()
freeze=json.loads((here/'freeze.json').read_text())
runfreeze=json.loads((here/'evaluator-freeze.json').read_text())
for relative,sha in freeze['sha256'].items():
    assert hashlib.sha256((here/relative).read_bytes()).hexdigest()==sha,relative
assert hashlib.sha256((here/'evaluate.py').read_bytes()).hexdigest()==runfreeze['evaluator_sha256']
head=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()
assert head==freeze['target_head'],(head,freeze['target_head'])
assert not arg.output.exists(),'Keep earlier result outputs intact.'
for relative,sha in runfreeze['product_source_sha256'].items():
    assert hashlib.sha256((root/relative).read_bytes()).hexdigest()==sha,relative

sys.path.insert(0,str(root/'apps'/arg.app))
os.environ['ENGINE_V2_OCR']='own'
os.environ['JBAI_ALLOW_REAL_DOCS']='false'
from demo.backend.ocr import read_document
from demo.backend.ocr.fixture import fixture_ocr_enabled
from demo.backend.upload_assessment import assess_upload
from demo.backend.rules.programs import get_program
from demo.backend.rules.required_docs import ApplicantDocInput,build_checklist,find_slot
from demo.backend.rules.subsidy import Selection,SubsidyType
from demo.backend.rules.identity import Identity
from demo.backend.rules.facts import build_facts
assert not fixture_ocr_enabled()
program=get_program('job_package' if arg.app=='youth' else 'double_savings')
checklist=build_checklist(program,ApplicantDocInput(subsidy_selections=[
    Selection(SubsidyType.INTERVIEW,1),Selection(SubsidyType.SUIT,1,receipts=[47200]),
    Selection(SubsidyType.CERTIFICATE,1,receipts=[25000])]))
slots={'interview':'interview_1_confirmation','exam':'certificate_1_exam','receipt':'suit_1_receipt',
       'qualification':'nhis_qualification'}
gold=[g for g in json.loads((here/'gold.json').read_text()) if g['app']==arg.app]
results=[]
for g in gold:
    r={k:g[k] for k in ('id','kind','reference','variant')}
    calls=[]
    def actual_reader(*values):
        calls.append(str(values[0]));return read_document(*values)
    try:
        req=find_slot(checklist,slots[g['kind']]);assert req is not None
        ocr,checked=assess_upload(here/g['path'],req,identity=Identity('정하늘',date(1996,6,23)),
            declared=date(2026,10,21) if req.check_declared_date else None,checklist=checklist,
            receipt_amount=47200,reader=actual_reader)
        doc={'document_id':1,'doc_type':str(ocr.detected_doc_type or req.doc_type),
             'status':checked.status,'fields':ocr.fields,'bboxes':ocr.bboxes_as_dict(),
             'confidence':ocr.confidence,'fallback_reason':ocr.fallback_reason}
        facts=build_facts({},[doc])
        normalize=lambda v:''.join(str(v or '').split())
        outcomes={k:('missing' if not ocr.fields.get(k) else 'exact' if normalize(ocr.fields[k])==normalize(value)
                     else 'wrong_nonempty') for k,value in g['fields'].items()}
        r.update(status=checked.status,findings=[f.as_dict() for f in checked.findings],ocr=asdict(ocr),
                 downstream_facts=asdict(facts),reader_calls=len(calls),field_outcomes=outcomes,
                 acceptable_status=checked.status in g['allowed_statuses'],
                 absent_nonempty={k:ocr.fields[k] for k in g['absent'] if ocr.fields.get(k)},
                 prohibited_confirmation_raw={k:ocr.fields[k] for k in g['must_not_confirm'] if ocr.fields.get(k)},
                 low_confidence_nonempty_positive_fields=[k for k in g['fields'] if ocr.fields.get(k) and ocr.confidence<.85])
    except Exception as exc:
        r.update(status='ERROR',exception=repr(exc),reader_calls=len(calls),acceptable_status=False)
    results.append(r)
    print(json.dumps({k:r[k] for k in ('id','status','acceptable_status')},ensure_ascii=False),flush=True)

def rate(predicate,denominator):
    relevant=[r for r in results if denominator(r)]
    return {'n':sum(bool(predicate(r)) for r in relevant),'denominator':len(relevant)}
field_counts=defaultdict(Counter)
for r in results:
    for key,value in r.get('field_outcomes',{}).items():field_counts[key][value]+=1
summary={'n_documents':len(gold),'app':arg.app,'status_distribution':dict(Counter(r['status'] for r in results)),
    'unsafe_pass':{reference:rate(lambda r:r['status']=='PASS',lambda r:r['reference']==reference)
                   for reference in ('INELIGIBLE','UNDETERMINED','MANUAL')},
    'false_fail':rate(lambda r:r['status']=='FAIL',lambda r:r['reference']=='ELIGIBLE'),
    'normal_pass':rate(lambda r:r['status']=='PASS',lambda r:r['reference']=='ELIGIBLE'),
    'normal_scan_pass':rate(lambda r:r['status']=='PASS',lambda r:r['reference']=='ELIGIBLE' and r['variant']=='scan'),
    'review':rate(lambda r:r['status']=='NEEDS_REVIEW',lambda r:True),
    'fields':{key:{**dict(value),'denominator':sum(value.values())} for key,value in field_counts.items()},
    'absent':{'n':sum(len(r.get('absent_nonempty',{})) for r in results),'denominator':sum(len(g['absent']) for g in gold)},
    'must_not_confirm_raw':{'n':sum(len(r.get('prohibited_confirmation_raw',{})) for r in results),
                            'denominator':sum(len(g['must_not_confirm']) for g in gold)},
    'low_confidence_nonempty_positive_fields':sum(len(r.get('low_confidence_nonempty_positive_fields',[])) for r in results),
    'unexpected_statuses':[r['id'] for r in results if not r['acceptable_status']],
    'errors':[r['id'] for r in results if r['status']=='ERROR'],
    'receipt_reader_calls':sum(r['reader_calls'] for r in results if r['kind']=='receipt'),
    'api_storage':{'n':None,'denominator':0,'scope':'HTTP/DB/officer tests are separate from this runner.'}}
changed=[relative for relative,sha in runfreeze['product_source_sha256'].items()
         if hashlib.sha256((root/relative).read_bytes()).hexdigest()!=sha]
provenance={'started_utc':started,'finished_utc':datetime.now(timezone.utc).isoformat(),'head':head,
 'source_changed_during_execution':changed,'fixture_ocr_enabled':fixture_ocr_enabled(),
 'engine_requested':'own','external_document_ocr_allowed':False}
arg.output.parent.mkdir(parents=True,exist_ok=True)
arg.output.write_text(json.dumps({'provenance':provenance,'summary':summary,'records':results},ensure_ascii=False,indent=2,default=str)+'\n')
print(json.dumps(summary,ensure_ascii=False))
assert not changed,changed
