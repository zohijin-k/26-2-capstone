"""Adaptive independent review: ambiguous historical mixed own engine provenance.

Separate from the initial independent24 denominator. Generate first, then read.
"""
from pathlib import Path
from datetime import date,datetime,timezone
from dataclasses import asdict
import argparse,json,hashlib,re,sys,os
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[3]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('mode',choices=['generate','evaluate'])
p.add_argument('--label')
p.add_argument('--source-root',type=Path,default=ROOT)
args=p.parse_args()
OUT=BASE/'adaptive-legacy'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
if args.mode=='generate':
    import pymupdf as f
    OUT.mkdir(exist_ok=False)
    with f.open(BASE/'inputs/interview-ordinary.pdf') as doc:
        page=doc[0]
        for r in page.search_for('1 / 1'):page.add_redact_annot(r,fill=False)
        page.apply_redactions()
        for x in page.get_contents():doc.update_stream(x,re.sub(rb'\b0 Tr\b',b'3 Tr',doc.xref_stream(x)))
        with f.open() as visible:
            v=visible.new_page(width=640,height=905)
            v.insert_text((60,180),'합성 시험용 안내 문서이며 필수항목은 표시하지 않았습니다.',fontname='korea',fontsize=16)
            v.insert_text((60,230),'실제 인물이나 실제 기관의 서류가 아닙니다.',fontname='korea',fontsize=14)
            q=doc.new_page(width=640,height=905)
            q.insert_image(q.rect,stream=v.get_pixmap(dpi=200).tobytes('png'))
        path=OUT/'mixed-hidden-no-folio.pdf'
        doc.save(path,deflate=True)
    (OUT/'freeze.json').write_text(json.dumps({'inference_started':False,'utc':datetime.now(timezone.utc).isoformat(),
        'label':'adaptive targeted review, not initial independent sample',
        'files':{str(p.relative_to(BASE)):sha(p) for p in [path,Path(__file__)]}},indent=2)+'\n')
    print('FROZEN adaptive mixed/no-folio challenge');raise SystemExit()
freeze=json.loads((OUT/'freeze.json').read_text())
assert all(sha(BASE/n)==v for n,v in freeze['files'].items())
assert args.label
dest=OUT/(args.label+'.json');assert not dest.exists()
os.environ.update(ENGINE_V2_OCR='own',JBAI_ALLOW_REAL_DOCS='false',JBAI_API_KEY='',PROGRAM_LLM_ENABLED='false')
sys.path.insert(0,str(args.source_root/'apps/youth'))
from demo.backend.ocr import read_document
from demo.backend.rules.programs import PROGRAMS
from demo.backend.rules.required_docs import ApplicantDocInput
from demo.backend.rules.criteria import default_criteria
from demo.backend.rules.subsidy import Selection
from demo.backend.rules.identity import Identity
from demo.backend.api.common import checklist_from_inputs,document_fact
from demo.backend.api.documents import _ocr_json
from demo.backend.models import Document
from demo.backend.upload_assessment import assess_upload
from demo.backend.engine_adapter import to_engine_documents,engine_check_single_document
from demo.backend.rules.doc_check import to_engine_spec
req=next(r for r in checklist_from_inputs(PROGRAMS['job_package'],ApplicantDocInput(subsidy_selections=[
    Selection(item_type='interview',count=1)]),default_criteria('job_package'),date(2026,11,22)) if r.slot_key=='interview_1_confirmation')
ocr,result=assess_upload(OUT/'mixed-hidden-no-folio.pdf',req,reader=read_document,identity=Identity('차윤별',date(2001,8,14)))
d=Document(id=7401,application_id=7401,slot_key=req.slot_key,file_path='FAKE-mixed-hidden.pdf',file_format='pdf',
    doc_type=str(ocr.detected_doc_type),expected_doc_type=str(req.doc_type),ocr_json=_ocr_json(ocr),stage1_status='PASS')
# Simulate exactly the historical representation, where no D10-b marker exists.
raw=dict(d.ocr_json);raw['fallback_reason']='';d.ocr_json=raw
fact=document_fact(d);converted=to_engine_documents([fact],[req])[0]
report={'label':args.label,'source_root':str(args.source_root),'status':result.status,
    'ocr':asdict(ocr),'findings':[asdict(f) for f in result.findings],
    'legacy_reason':fact['fallback_reason'],'legacy_required_review':converted.required_evidence_review,
    'legacy_findings':[f.code.value for f in engine_check_single_document(converted,to_engine_spec(req))]}
dest.write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str)+'\n')
print(result.status,ocr.engine,ocr.confidence,fact['fallback_reason'],report['legacy_findings'])
