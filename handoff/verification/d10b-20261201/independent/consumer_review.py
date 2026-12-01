"""Independent code-review regression for uncertain persisted evidence.

Uses the parent's discovered daily counterexample, explicitly excluded from the
independent new-PDF denominator. Real isolated SQLite, no product mocks.
"""
from pathlib import Path
from datetime import date
from copy import deepcopy
import argparse,hashlib,json,sys
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[3]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--label',required=True)
args=p.parse_args()
dest=BASE/('consumers-'+args.label+'.json')
assert not dest.exists()
sys.path.insert(0,str(ROOT/'apps/savings-officer'))
from sqlmodel import Session,SQLModel,create_engine
from demo.backend.models import Document,Application
from demo.backend.api.common import document_fact
from demo.backend.api.officer import _document_view
from demo.backend.rules.work_continuity import assess_work
from demo.backend.rules.facts import build_facts
from demo.backend.rules.household import qualification_members
from demo.backend.rules.programs import PROGRAMS
from demo.backend.rules.required_docs import WorkCategory
from demo.backend.rules.identity import Identity
from demo.backend.officer_summary import summary_payload

r=next(r for r in json.loads((BASE.parent/'baseline-savings-officer.json').read_text()) if r['id']=='daily-hidden-missing')
ocr=r['ocr']
scratch=ROOT/'.run/d10b-independent-consumers'/args.label
scratch.mkdir(parents=True,exist_ok=False)
engine=create_engine('sqlite:///'+str(scratch/'synthetic-reuse.db'))
SQLModel.metadata.create_all(engine)
with Session(engine) as session:
    app=Application(program_code='double_savings',application_no='SYNTHETIC-INDEPENDENT-D10B')
    session.add(app);session.commit();session.refresh(app)
    d=Document(application_id=app.id,slot_key='work_proof',file_path='FAKE-independent-reuse.pdf',
       file_format='pdf',doc_type=ocr['detected_doc_type'],expected_doc_type=ocr['detected_doc_type'],
       ocr_json=deepcopy(ocr),stage1_status='PASS')
    session.add(d);session.commit();session.refresh(d)
    before=deepcopy(d.ocr_json)
    fact=document_fact(d)
    work=assess_work(PROGRAMS['double_savings'],PROGRAMS['double_savings'].announcement_date,
        WorkCategory.LOCAL,[fact],Identity(ocr['fields']['성명'],date.fromisoformat(ocr['fields']['생년월일'])))
    officer=_document_view(d,{'work_proof':'독립 합성 근로증빙'})
    detail={'documents':[officer],'score_sheet':{'items':[{'key':'work','score':10,'band':'최대',
        'source_document_id':d.id,'source_slot_key':'work_proof','basis':'stored synthetic work evidence'}],
        'total':10},'tiebreak':{},'ai':{}}
    summary=summary_payload(detail)
    assert work.status=='UNDETERMINED',work
    assert summary['documents'][0]['facts']=={}
    assert summary['documents'][0]['facts_status']=='UNVERIFIED_OCR'
    session.expire(d);session.refresh(d)
    assert d.ocr_json==before and d.stage1_status=='PASS'
    report={'kind':'independent review of parent regression; not new sample',
        'database':'isolated synthetic SQLite; no operational DB',
        'raw_confidence':fact['confidence'],'projected_reason':fact['fallback_reason'],
        'work':work.as_dict(),'summary':summary,'raw_snapshot_unchanged':True,
        'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    dest.write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str)+'\n')
engine.dispose()
print('INDEPENDENT_CONSUMER_REVIEW_OK',work.status)
