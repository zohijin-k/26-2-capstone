"""Adaptive real authenticated API regression for a historical household edge.

Only isolated synthetic DB is populated. The historical edge is authored, not a
new accuracy sample or a claim about a real applicant household.
"""
from pathlib import Path
from datetime import datetime
from copy import deepcopy
import argparse,json,sys,os,hashlib
BASE=Path(__file__).resolve().parent;ROOT=BASE.parents[3]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--app',required=True,choices=['youth','savings-officer'])
p.add_argument('--label',required=True)
args=p.parse_args()
dest=BASE/(args.label+'-household-outgoing-'+args.app+'.json');assert not dest.exists()
scratch=ROOT/'.run/d10b-independent-household-outgoing'/args.app/args.label
scratch.mkdir(parents=True,exist_ok=False)
os.environ.update(JBAI_ALLOW_REAL_DOCS='false',JBAI_API_KEY='',PROGRAM_LLM_ENABLED='false',ENGINE_V2_OCR='off')
sys.path.insert(0,str(ROOT/'apps'/args.app))
import pytest
from sqlmodel import create_engine
from fastapi.testclient import TestClient
from demo.backend import models
from demo.backend.api import common,documents,applications,files,forms
from demo.backend.main import app
from demo.backend.rules.doc_types import DocType
from demo.backend.tests.security_support import authenticate_officer
engine=create_engine('sqlite:///'+str(scratch/'synthetic-household.db'),connect_args={'check_same_thread':False})
patch=pytest.MonkeyPatch();patch.setattr(models,'engine',engine);patch.setattr(models,'DB_PATH',scratch/'synthetic-household.db')
storage=scratch/'synthetic-storage'
for module in (common,documents,applications,files,forms):
    if hasattr(module,'STORAGE'):patch.setattr(module,'STORAGE',storage)
patch.setattr(documents,'DOCUMENTS',storage/'documents');patch.setattr(applications,'SIGNATURES',storage/'signatures')
raw=next(r['raw'] for r in json.loads((BASE/'baseline-savings-officer.json').read_text())['rows'] if r['id']=='qualification-generic')
try:
  with TestClient(app) as client:
    authenticate_officer(client,patch)
    with models.get_session() as s:
      source=models.Application(application_no='SYNTHETIC-HOUSEHOLD-SOURCE',program_code='double_savings',status='reviewing',
        form1_json={'name':'차윤별','birth':'2001-08-14','address':'전북특별자치도 전주시 가상동0'},submitted_at=datetime(2026,11,23))
      target=models.Application(application_no='SYNTHETIC-HOUSEHOLD-TARGET',program_code='double_savings',status='reviewing',
        form1_json={'name':'남서현','birth':'2000-10-21','address':'전북특별자치도 전주시 가상동0'},submitted_at=datetime(2026,11,23))
      s.add_all([source,target]);s.commit();s.refresh(source);s.refresh(target)
      doc=models.Document(application_id=source.id,slot_key='nhis_qualification',file_path='FAKE-household-source.pdf',file_format='pdf',
        doc_type=str(DocType.NHIS_QUALIFICATION),expected_doc_type=str(DocType.NHIS_QUALIFICATION),ocr_json=deepcopy(raw),stage1_status='PASS')
      s.add(doc);s.commit();s.refresh(doc)
      edge={'application_id':target.id,'application_no':target.application_no,
        'basis':'건강보험 자격확인서의 성명과 생년월일 일치로 가구원 중복 확인'}
      review=models.Review(application_id=source.id,final_status='PASS',stage1_status='PASS',stage2_status='PASS',
        review_payload_json={'related_applications':[edge],'reasons':[{
          'code':'HEALTH_INSURANCE_HOUSEHOLD_OVERLAP','stage':'stage2_eligibility',
          'message':'건강보험 자격확인서에서 같은 성명과 생년월일의 가구원 중복을 확인했습니다.',
          'related_application_id':target.id}]},score_json={})
      s.add(review);s.commit();s.refresh(review)
      source_id,target_id,review_id,doc_id=source.id,target.id,review.id,doc.id
      frozen={'payload':deepcopy(review.review_payload_json),'revision':review.revision,'raw':deepcopy(doc.ocr_json)}
    source_response=client.get(f'/api/officer/applications/{source_id}')
    target_response=client.get(f'/api/officer/applications/{target_id}')
    assert source_response.status_code==target_response.status_code==200
    source_detail=source_response.json();target_detail=target_response.json()
    source_doc=next(d for d in source_detail['documents'] if d['document_id']==doc_id)
    warnings=[r for r in target_detail['ai']['reasons'] if r.get('code') in {
      'HEALTH_INSURANCE_HOUSEHOLD_RECHECK','HISTORICAL_HOUSEHOLD_SOURCE_REVIEW'}]
    assert warnings
    with models.get_session() as s:
      review=s.get(models.Review,review_id);doc=s.get(models.Document,doc_id)
      assert {'payload':review.review_payload_json,'revision':review.revision,'raw':doc.ocr_json}==frozen
    report={'kind':'authored historical household edge response regression; not new accuracy sample',
      'app':args.app,'label':args.label,'source_document':{k:source_doc.get(k) for k in ('ocr_confidence','ocr_engine','ocr_fallback_reason')},
      'target_warnings':warnings,'stored_raw_edge_revision_unchanged':True,
      'source_current_reasons':source_detail['ai']['reasons'],
      'source_stored_reasons':source_detail['ai']['stored_reasons'],
      'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    dest.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(args.app,source_doc['ocr_fallback_reason'],warnings)
finally:patch.undo();engine.dispose()
