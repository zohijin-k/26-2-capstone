"""Evaluate frozen independent D10-b inputs with real reader and policy.

No test doubles or corpus/template imports. Outputs are exclusive-create and
contain both exact raw read and downstream persisted-PASS reuse projection.
"""
from pathlib import Path
from datetime import date,datetime,timezone
from dataclasses import asdict
import argparse,json,hashlib,os,sys,time,resource

BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[3]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--app',required=True,choices=['youth','savings-officer'])
p.add_argument('--label',required=True)
p.add_argument('--source-root',type=Path,default=ROOT)
args=p.parse_args()
OUT=BASE/(args.label+'-'+args.app+'.json')
assert not OUT.exists(),'Never overwrite first inference'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for f in (BASE/'freeze.json',BASE/'extra/freeze.json',BASE/'cmap/freeze.json'):
    freeze=json.loads(f.read_text())
    assert not freeze['inference_started']
    for name,digest in freeze['files'].items(): assert sha(BASE/name)==digest,name
gold=[]
for f in (BASE/'gold.json',BASE/'extra/gold.json',BASE/'cmap/gold.json'):
    gold+=json.loads(f.read_text())
if args.app=='youth': gold=[r for r in gold if r['kind']!='qualification']
else: gold=[r for r in gold if r['kind']=='qualification']
os.environ.update(ENGINE_V2_OCR='own',JBAI_ALLOW_REAL_DOCS='false',JBAI_API_KEY='',PROGRAM_LLM_ENABLED='false')
app=args.source_root/'apps'/args.app
sys.path.insert(0,str(app))
before={str(f.relative_to(app)):sha(f) for f in app.rglob('*.py') if not any(x in f.parts for x in ('.venv','.trellis','__pycache__'))}
from demo.backend.ocr import read_document
from demo.backend.ocr.fixture import fixture_ocr_enabled
from demo.backend.rules.programs import PROGRAMS
from demo.backend.rules.required_docs import ApplicantDocInput
from demo.backend.rules.subsidy import Selection
from demo.backend.rules.criteria import default_criteria
from demo.backend.rules.identity import Identity
from demo.backend.upload_assessment import assess_upload
from demo.backend.api.common import checklist_from_inputs,document_fact
from demo.backend.api.documents import _ocr_json
from demo.backend.api.officer import _document_view
from demo.backend.models import Document
from demo.backend.engine_adapter import to_engine_documents,engine_check_single_document
from demo.backend.rules.doc_check import to_engine_spec
from engine_v2.pipeline.ocr import own
assert not fixture_ocr_enabled()
program='job_package' if args.app=='youth' else 'double_savings'
reqs=checklist_from_inputs(PROGRAMS[program],ApplicantDocInput(subsidy_selections=[
    Selection(item_type='interview',count=1),Selection(item_type='certificate',count=1)]),
    default_criteria(program),date(2026,11,22))
identity=Identity('차윤별',date(2001,8,14))
calls=[]; original=own.recognize
def recognize(*a,**kw):
    calls.append(True)
    return original(*a,**kw)
own.recognize=recognize
report=dict(source_root=str(args.source_root),app=args.app,label=args.label,
    utc_started=datetime.now(timezone.utc).isoformat(),evaluator_sha256=sha(Path(__file__)),source_sha256=before,rows=[])
for case in gold:
    slot={'interview':'interview_1_confirmation','exam':'certificate_1_exam',
          'transcript':'certificate_1_exam','qualification':'nhis_qualification'}[case['kind']]
    req=next(r for r in reqs if r.slot_key==slot)
    path=BASE/case['path'];assert sha(path)==case['sha256']
    start=time.perf_counter();cpu=time.process_time();n=len(calls)
    ocr,result=assess_upload(path,req,reader=read_document,identity=identity)
    stored=Document(id=7101,application_id=7101,slot_key=slot,file_path=str(path),file_format='pdf',
        doc_type=str(ocr.detected_doc_type),expected_doc_type=str(req.doc_type),
        ocr_json=_ocr_json(ocr),stage1_status='PASS',findings_json=[])
    raw_before=json.dumps(stored.ocr_json,ensure_ascii=False,sort_keys=True)
    fact=document_fact(stored)
    reused=to_engine_documents([fact],[req])[0]
    officer=_document_view(stored,{slot:req.label})
    assert json.dumps(stored.ocr_json,ensure_ascii=False,sort_keys=True)==raw_before
    row={**case,'status':result.status,'raw':asdict(ocr),'findings':[asdict(f) for f in result.findings],
         'wall_s':time.perf_counter()-start,'cpu_s':time.process_time()-cpu,
         'onnx_calls':len(calls)-n,'process_peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
         'allowed':result.status in case['allowed_statuses'],
         'cached_pass_reuse':dict(required_evidence_review=reused.required_evidence_review,
             confidence=reused.ocr_confidence,date_confidence=reused.date_confidence,
             findings=[f.code.value for f in engine_check_single_document(reused,to_engine_spec(req))]),
         'officer':dict(fallback_reason=officer['ocr_fallback_reason'],confidence=officer['ocr_confidence'],
             extracted_equal=officer['extracted']==stored.ocr_json['fields'],stored_status=officer['status']),
         'stored_snapshot_unchanged':True}
    report['rows'].append(row)
    with OUT.open('w') as f:f.write(json.dumps(report,ensure_ascii=False,indent=2,default=str)+'\n')
    print(case['id'],result.status,ocr.engine,ocr.confidence,row['allowed'],flush=True)
after={str(f.relative_to(app)):sha(f) for f in app.rglob('*.py') if not any(x in f.parts for x in ('.venv','.trellis','__pycache__'))}
report['source_stable_during_inference']=before==after
report['utc_completed']=datetime.now(timezone.utc).isoformat()
OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str)+'\n')
assert before==after,'Product changed during inference; retain evidence but rerun with a new label'
if args.label!='baseline':assert all(r['allowed'] for r in report['rows'])
