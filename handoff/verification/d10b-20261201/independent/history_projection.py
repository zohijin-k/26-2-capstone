"""Adaptive read-only review of historical determinations at officer response time.

Authored legacy snapshots are seeded only into isolated synthetic SQLite. Product
source is untouched. Real authenticated GET and summary projection are exercised.
This is a targeted regression, not an independent accuracy sample.
"""
from pathlib import Path
from datetime import datetime
from copy import deepcopy
import argparse,json,sys,os,hashlib
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[3]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--app',required=True,choices=['youth','savings-officer'])
p.add_argument('--label',required=True)
args=p.parse_args()
dest=BASE/(args.label+'-history-'+args.app+'.json');assert not dest.exists()
scratch=ROOT/'.run/d10b-independent-history'/args.app/args.label
scratch.mkdir(parents=True,exist_ok=False)
os.environ.update(JBAI_ALLOW_REAL_DOCS='false',JBAI_API_KEY='',PROGRAM_LLM_ENABLED='false',ENGINE_V2_OCR='off')
sys.path.insert(0,str(ROOT/'apps'/args.app))
import pytest
from sqlmodel import create_engine,select
from fastapi.testclient import TestClient
from demo.backend import models
from demo.backend.api import common,documents,applications,files,forms
from demo.backend.api.officer import review_detail
from demo.backend.main import app
if args.app=='savings-officer':
    from demo.backend.officer_summary import summary_payload
from demo.backend.rules.doc_types import DocType
from demo.backend.tests.security_support import authenticate_officer

engine=create_engine('sqlite:///'+str(scratch/'synthetic-history.db'),connect_args={'check_same_thread':False})
patch=pytest.MonkeyPatch()
patch.setattr(models,'engine',engine)
patch.setattr(models,'DB_PATH',scratch/'synthetic-history.db')
storage=scratch/'synthetic-storage'
for module in (common,documents,applications,files,forms):
    if hasattr(module,'STORAGE'):patch.setattr(module,'STORAGE',storage)
patch.setattr(documents,'DOCUMENTS',storage/'documents')
patch.setattr(applications,'SIGNATURES',storage/'signatures')
daily=next(r['ocr'] for r in json.loads((BASE.parent/'baseline-savings-officer.json').read_text()) if r['id']=='daily-hidden-missing')
qualification=next(r['raw'] for r in json.loads((BASE/'baseline-savings-officer.json').read_text())['rows'] if r['id']=='qualification-generic')
results=[]
try:
  with TestClient(app) as client:
    authenticate_officer(client,patch)
    for workstate,incomestate in [('MET','MET'),('NOT_MET','OVER_LIMIT')]:
      with models.get_session() as s:
        application=models.Application(application_no='SYNTHETIC-HISTORY-'+workstate,program_code='double_savings',
          status='reviewing',submitted_at=datetime(2026,11,23),
          form1_json={'name':'가짜이름','birth':'1990-01-01','address':'전북특별자치도 전주시 가상동0'},
          identity_json={'name':'가짜이름','birth':'1990-01-01'},
          doc_context_json={'work_category':'지역가입자·피부양자'})
        s.add(application);s.commit();s.refresh(application)
        workdoc=models.Document(application_id=application.id,slot_key='work_proof',file_path='FAKE-historical-work.pdf',file_format='pdf',
          doc_type=daily['detected_doc_type'],expected_doc_type=daily['detected_doc_type'],ocr_json=deepcopy(daily),stage1_status='PASS')
        qualdoc=models.Document(application_id=application.id,slot_key='nhis_qualification',file_path='FAKE-historical-qualification.pdf',file_format='pdf',
          doc_type=str(DocType.NHIS_QUALIFICATION),expected_doc_type=str(DocType.NHIS_QUALIFICATION),ocr_json=deepcopy(qualification),stage1_status='PASS')
        payment=models.Document(application_id=application.id,slot_key='nhis_payment',file_path='FAKE-confirmed-raster-payment.pdf',file_format='pdf',
          doc_type=str(DocType.NHIS_PAYMENT),expected_doc_type=str(DocType.NHIS_PAYMENT),stage1_status='PASS',
          ocr_json={'fields':{'발급일':'2026-10-23'},'confidence':.99,'image_quality':1,'tier':'localocr','engine':'own','fallback_reason':'PDF_RASTER_ONLY'})
        s.add_all([workdoc,qualdoc,payment]);s.commit()
        for d in (workdoc,qualdoc,payment):s.refresh(d)
        workbasis='서류에서 근로 계속성 요건 '+('충족' if workstate=='MET' else '불충족')+'을 확인했습니다.'
        incomebasis='가구원3명 소득 '+('120%' if incomestate=='MET' else '200% 상한140% 초과')
        score={'total':88,'max_total':100,'income_status':incomestate,'income_over_limit':incomestate=='OVER_LIMIT',
          'income_percent':120 if incomestate=='MET' else 200,'incomplete':False,'notes':[],
          'tiebreak':[-88,120 if incomestate=='MET' else 200,-3650,-1825,-700000],
          'items':[{'key':'work','label':'근로기간','score':25,'max_score':25,'band':'장기근로','basis':'원본확인된 근로5년',
                    'source_document_id':workdoc.id,'source_slot_key':'work_proof','incomplete':False},
                   {'key':'income','label':'소득','score':38,'max_score':40,'band':'소득구간','basis':incomebasis,
                    'source_document_id':payment.id,'source_slot_key':'nhis_payment','incomplete':False}]}
        payload={'work_continuity':{'status':workstate,'basis':workbasis,
          'evidence':[{'document_id':workdoc.id,'doc_type':workdoc.doc_type,'status':workstate}],
          'reason_code':None if workstate=='MET' else 'WORK_CONTINUITY_NOT_MET'},
          'reasons':[] if workstate=='MET' else [{'code':'WORK_CONTINUITY_NOT_MET','stage':'stage2_eligibility','message':workbasis}]}
        review=models.Review(application_id=application.id,final_status='PASS' if workstate=='MET' else 'FAIL',
          stage1_status='PASS',stage2_status='PASS' if workstate=='MET' else 'FAIL',score_json=score,
          total_score=88,tiebreak_json=score['tiebreak'],review_payload_json=payload)
        s.add(review);s.commit();s.refresh(review)
        aid=application.id;rid=review.id
        frozen={'score':deepcopy(review.score_json),'payload':deepcopy(review.review_payload_json),
                'revision':review.revision,'final_status':review.final_status,
                'work_ocr':deepcopy(workdoc.ocr_json),'qualification_ocr':deepcopy(qualdoc.ocr_json)}
      response=client.get(f'/api/officer/applications/{aid}')
      assert response.status_code==200,response.text
      detail=response.json();summary=summary_payload(detail) if args.app=='savings-officer' else None
      eligibility={r['key']:r for r in detail['eligibility']}
      summaryeligibility={r['key']:r for r in summary['eligibility']} if summary else {}
      items={r['key']:r for r in detail['score_sheet']['items']}
      with models.get_session() as s:
        review=s.get(models.Review,rid)
        workdoc=s.exec(select(models.Document).where(models.Document.application_id==aid,models.Document.slot_key=='work_proof')).one()
        qualdoc=s.exec(select(models.Document).where(models.Document.application_id==aid,models.Document.slot_key=='nhis_qualification')).one()
        after={'score':review.score_json,'payload':review.review_payload_json,'revision':review.revision,'final_status':review.final_status,
               'work_ocr':workdoc.ocr_json,'qualification_ocr':qualdoc.ocr_json}
        assert after==frozen
      result={'work_state':workstate,'income_state':incomestate,'status_code':response.status_code,
        'eligibility':eligibility,'summary_eligibility':summaryeligibility,
        'score_sheet':detail['score_sheet'],'ai':detail['ai'],
        'sources':[{k:d.get(k) for k in ('document_id','slot_key','ocr_confidence','ocr_engine','ocr_fallback_reason')} for d in detail['documents']],
        'work_score_marked':items['work'].get('unverified_ocr_source'),
        'income_score_marked':items['income'].get('unverified_ocr_source'),
        'risk_work_current_unqualified':not eligibility['work'].get('unverified_ocr_source') and eligibility['work']['ok'] is not None,
        'risk_summary_work_unqualified':(not summaryeligibility['work'].get('unverified_ocr_source') and summaryeligibility['work']['ok'] is not None) if summary else None,
        'risk_income_current_uncertain_yes':bool(eligibility['income'].get('unverified_ocr_source')) and eligibility['income']['ok'] is True,
        'risk_income_current_definite_over_limit':bool(items['income'].get('unverified_ocr_source')) and detail['score_sheet']['income_over_limit'] is True,
        'stored_snapshot_revision_unchanged':True}
      results.append(result)
      print(args.app,workstate,'work=',eligibility['work'],'income=',eligibility['income'],'overlimit=',detail['score_sheet']['income_over_limit'])
  dest.write_text(json.dumps({'kind':'adaptive authored historical-snapshot API regression; not new independent accuracy sample',
    'app':args.app,'label':args.label,'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'rows':results},ensure_ascii=False,indent=2)+'\n')
finally:
  patch.undo();engine.dispose()
