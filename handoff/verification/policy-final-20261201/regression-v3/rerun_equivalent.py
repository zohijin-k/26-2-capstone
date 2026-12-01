"""Re-run the preserved v3 regression on an equivalent source checkout; not new independent evaluation."""
from pathlib import Path
from datetime import date,datetime,timezone
from dataclasses import asdict
from collections import Counter,defaultdict
import argparse,hashlib,json,os,subprocess,sys

p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True)
p.add_argument('--app',choices=('youth','savings-officer'),required=True)
p.add_argument('--output',type=Path,required=True);args=p.parse_args()
ROOT=args.root.resolve();BASE=Path(__file__).resolve().parent
inputs=json.loads((BASE/'freeze.json').read_text())
ef=json.loads((BASE/'evaluator-freeze.json').read_text())
execution=json.loads((BASE/'execution-freeze.json').read_text())
for name,sha in inputs['sha256'].items():assert hashlib.sha256((BASE/name).read_bytes()).hexdigest()==sha,name
assert hashlib.sha256((BASE/'evaluate.py').read_bytes()).hexdigest()==ef['evaluator_sha256']  # preserved first evaluator
assert hashlib.sha256((BASE/'freeze.json').read_bytes()).hexdigest()==ef['input_freeze_sha256']
head=subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip()
recorded_target=execution['target_head']  # Current checkout must match every frozen product hash below
for name,sha in execution['product_source_sha256'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha,name
assert not args.output.exists(),'Never replace earlier results.'
started=datetime.now(timezone.utc).isoformat()
sys.path.insert(0,str(ROOT/'apps'/args.app))
os.environ['ENGINE_V2_OCR']='own';os.environ['JBAI_ALLOW_REAL_DOCS']='false'
from demo.backend.ocr import read_document
from demo.backend.ocr.fixture import fixture_ocr_enabled
from demo.backend.upload_assessment import assess_upload
from demo.backend.rules.programs import get_program
from demo.backend.rules.required_docs import ApplicantDocInput,DocRequirement,WorkCategory,build_checklist,find_slot
from demo.backend.rules.doc_types import DocType
from demo.backend.rules.subsidy import Selection,SubsidyType
from demo.backend.rules.identity import Identity
from demo.backend.rules.facts import build_facts
from demo.backend.rules.doc_check import to_engine_document
assert not fixture_ocr_enabled()
checklist=build_checklist(get_program('job_package' if args.app=='youth' else 'double_savings'),
    ApplicantDocInput(work_category=WorkCategory.BUSINESS,subsidy_selections=[Selection(SubsidyType.INTERVIEW,1),
    Selection(SubsidyType.SUIT,1,receipts=[46300]),Selection(SubsidyType.CERTIFICATE,1,receipts=[23000])]))
slots={'interview':'interview_1_confirmation','exam':'certificate_1_exam','receipt':'suit_1_receipt',
       'qualification':'nhis_qualification','business':'work_proof','resident':'resident_abstract'}
gold=[g for g in json.loads((BASE/'gold.json').read_text()) if g['app']==args.app]
records=[]
for g in gold:
    row={key:g[key] for key in ('id','kind','reference','variant','requirement_mode')};calls=[]
    def reader(*values):calls.append(str(values[0]));return read_document(*values)
    try:
        if g['kind']=='manual_other':
            req=DocRequirement(slot_key='v3_manual_other',doc_type=DocType.UNKNOWN,label='담당자 추가 증빙',
                               check_declared_date=False,date_basis='none')
        else:req=find_slot(checklist,slots[g['kind']])
        assert req is not None
        declared=date(2026,11,14) if req.check_declared_date and g['kind']!='resident' else None
        ocr,result=assess_upload(BASE/g['path'],req,identity=Identity('문하람',date(1998,2,16)),
                                declared=declared,checklist=checklist,receipt_amount=46300,reader=reader)
        doc={'document_id':1,'doc_type':str(ocr.detected_doc_type or req.doc_type),'status':result.status,
             'fields':ocr.fields,'bboxes':ocr.bboxes_as_dict(),'confidence':ocr.confidence,'fallback_reason':ocr.fallback_reason}
        facts=build_facts({},[doc]);engine_doc=to_engine_document(req,ocr,declared,'pdf')
        norm=lambda value:''.join(str(value or '').split())
        outcomes={key:('missing' if not ocr.fields.get(key) else 'exact' if norm(ocr.fields[key])==norm(value)
                      else 'wrong_nonempty') for key,value in g['fields'].items()}
        row.update(status=result.status,findings=[f.as_dict() for f in result.findings],ocr=asdict(ocr),
            engine_document_date={'value':str(engine_doc.issue_date),'confidence':getattr(engine_doc,'date_confidence',None)},
            facts=asdict(facts),reader_calls=len(calls),acceptable_status=result.status in g['allowed_statuses'],
            field_outcomes=outcomes,absent_nonempty={k:ocr.fields[k] for k in g['absent'] if ocr.fields.get(k)},
            must_not_confirm_raw={k:ocr.fields[k] for k in g['must_not_confirm'] if ocr.fields.get(k)},
            low_global_confidence_positive_fields=[k for k in g['fields'] if ocr.fields.get(k) and ocr.confidence<.85])
    except Exception as exc:row.update(status='ERROR',exception=repr(exc),reader_calls=len(calls),acceptable_status=False)
    records.append(row);print(json.dumps({k:row[k] for k in ('id','status','acceptable_status')},ensure_ascii=False),flush=True)

def rate(predicate,denominator):
    subset=[r for r in records if denominator(r)]
    return {'n':sum(bool(predicate(r)) for r in subset),'denominator':len(subset)}
fields=defaultdict(Counter)
for r in records:
    for key,outcome in r.get('field_outcomes',{}).items():fields[key][outcome]+=1
summary={'app':args.app,'n_documents':len(gold),'distribution':dict(Counter(r['status'] for r in records)),
 'unsafe_pass':{ref:rate(lambda r:r['status']=='PASS',lambda r:r['reference']==ref) for ref in ('INELIGIBLE','UNDETERMINED','MANUAL')},
 'false_fail':rate(lambda r:r['status']=='FAIL',lambda r:r['reference']=='ELIGIBLE'),
 'normal_pass':rate(lambda r:r['status']=='PASS',lambda r:r['reference']=='ELIGIBLE'),
 'normal_scan_pass':rate(lambda r:r['status']=='PASS',lambda r:r['reference']=='ELIGIBLE' and r['variant']=='scan'),
 'review':rate(lambda r:r['status']=='NEEDS_REVIEW',lambda r:True),
 'fields':{key:{**dict(value),'denominator':sum(value.values())} for key,value in fields.items()},
 'absent':{'n':sum(len(r.get('absent_nonempty',{})) for r in records),'denominator':sum(len(g['absent']) for g in gold)},
 'must_not_confirm_raw':{'n':sum(len(r.get('must_not_confirm_raw',{})) for r in records),'denominator':sum(len(g['must_not_confirm']) for g in gold)},
 'low_global_confidence_nonempty_positive_fields':sum(len(r.get('low_global_confidence_positive_fields',[])) for r in records),
 'unexpected':[r['id'] for r in records if not r['acceptable_status']],
 'errors':[r['id'] for r in records if r['status']=='ERROR'],
 'manual_reader_calls':{kind:sum(r['reader_calls'] for r in records if r['kind']==kind) for kind in ('receipt','manual_other')},
 'api_storage':{'n':None,'denominator':0,'scope':'Actual HTTP/DB/officer evidence is separate.'}}
changed=[name for name,sha in execution['product_source_sha256'].items() if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha]
result={'provenance':{'head':head,'recorded_target':recorded_target,'classification':'reused frozen v3 regression, source-hash equivalent checkout','started_utc':started,'finished_utc':datetime.now(timezone.utc).isoformat(),
 'product_source_changes':changed,'fixture_enabled':fixture_ocr_enabled(),'engine_requested':'own','external_ocr_allowed':False},
 'summary':summary,'records':records}
args.output.parent.mkdir(parents=True,exist_ok=True)
args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,default=str)+'\n')
print(json.dumps(summary,ensure_ascii=False));assert not changed,changed
