"""Add an explicitly authored historical UI actor to this audit's synthetic DB.

Not an OCR/accuracy sample. Original current HTTP actors and their DB snapshots
remain untouched. Only new copied app/document/review rows and originals are made.
"""
from pathlib import Path
from copy import deepcopy
import hashlib,json,os,shutil,sys
from datetime import datetime
B=Path(__file__).resolve().parent;R=B.parents[2]
sys.path.insert(0,str(R/'apps/savings-officer'))
from demo.backend import models
from sqlmodel import select
actors_path=Path(os.environ['D10B_ACTORS']);actors=json.loads(actors_path.read_text())
a=next(x for x in actors if x['app']=='savings-officer');assert R.name=='d10b-nonresident-20261201'
assert models.DB_PATH==R/'apps/savings-officer/demo/demo.db'
with models.get_session() as s:
 source=s.get(models.Application,a['application_id'])
 review=s.exec(select(models.Review).where(models.Review.application_id==source.id)).one()
 docs=s.exec(select(models.Document).where(models.Document.application_id==source.id)).all()
 original=(deepcopy(source.model_dump()),deepcopy(review.model_dump()),[deepcopy(d.model_dump()) for d in docs])
 appdata=source.model_dump(exclude={'id','application_no'})
 number=source.application_no+'-HISTORY-SYNTHETIC'
 app=models.Application(**appdata,application_no=number);s.add(app);s.flush()
 mapping={}
 for old in docs:
  data=old.model_dump(exclude={'id','application_id'});data['ocr_json']=deepcopy(data['ocr_json']);data['ocr_json']['fallback_reason']=''
  data['stage1_status']='PASS'
  previous=R/'apps/savings-officer/demo'/old.file_path
  new_path=Path(str(previous).replace(source.application_no,number))
  assert new_path!=previous and previous.is_file() and not new_path.exists()
  new_path.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(previous,new_path)
  data['file_path']=str(new_path.relative_to(R/'apps/savings-officer/demo'))
  new=models.Document(**data,application_id=app.id);s.add(new);s.flush();mapping[old.id]=new.id
 data=review.model_dump(exclude={'id','application_id'})
 score=deepcopy(data['score_json']);payload=deepcopy(data['review_payload_json'])
 for item in score.get('items',[]):
  if item.get('source_document_id') in mapping:item['source_document_id']=mapping[item['source_document_id']]
  if item.get('key')=='income':item.update(score=0,incomplete=False,basis='AUTHORED HISTORICAL income 180 percent',source_document_id=mapping[docs[0].id])
 score.update(income_status='OVER_LIMIT',income_percent=180,income_over_limit=True)
 target=mapping[a['document_id']]
 payload['work_continuity']={'status':'MET','basis':'AUTHORED HISTORICAL 근로 충족 확인','evidence':[{'document_id':target}]}
 payload['reasons']=[{'code':'WORK_CONTINUITY_NOT_MET','message':'AUTHORED HISTORICAL 근로 불충족 확인'},
                     {'code':'INCOME_OVER_THRESHOLD','message':'AUTHORED HISTORICAL 소득 초과 확인'}]
 data.update(score_json=score,review_payload_json=payload,final_status='FAIL',stage1_status='PASS',stage2_status='FAIL')
 saved=models.Review(**data,application_id=app.id);s.add(saved);s.commit()
 s.refresh(source);s.refresh(review);s.refresh(saved)
 for d in docs:s.refresh(d)
 assert original==(source.model_dump(),review.model_dump(),[d.model_dump() for d in docs])
 actors.append({**a,'application_id':app.id,'document_id':target,'historical':True,
    'source':str(R/'apps/savings-officer/demo'/next(d.file_path for d in docs if d.id==a['document_id']))})
 result={'scope':'Authored historical UI record only, not a new inference or independent sample','application_id':app.id,'source_unchanged':True,
         'stored_income_status':saved.score_json['income_status'],'stored_income_over_limit':saved.score_json['income_over_limit'],'revision':saved.revision}
(actors_path.parent/'history-seed.json').write_text(json.dumps(result,indent=2)+'\n')
actors_path.write_text(json.dumps(actors,ensure_ascii=False,indent=2)+'\n')
print('AUTHORED_HISTORY_UI_ACTOR_CREATED_WITH_ORIGINAL_SNAPSHOTS_UNCHANGED')
