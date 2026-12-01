"""Run the final independent review against one unchanged product snapshot."""
from pathlib import Path
from datetime import datetime,timezone
import subprocess,json,hashlib,sys
BASE=Path(__file__).resolve().parent;ROOT=BASE.parents[3]
LABEL='post-history-v2'
manifest=BASE/'reviewed-product-post-history-sha256.json'
assert not manifest.exists(),'Preserve the final snapshot'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
paths=[]
for name in ('youth','savings-officer'):
 app=ROOT/'apps'/name
 paths.extend(p for p in app.rglob('*.py') if not any(x in p.parts for x in ('.venv','.trellis','tests','node_modules','__pycache__')))
 paths.extend(p for p in (app/'demo/frontend/src').rglob('*') if p.suffix in ('.ts','.tsx','.css') and '.test.' not in p.name)
 paths.append(app/'engine_v2/common_ocr_manifest.json')
before={str(p.relative_to(ROOT)):sha(p) for p in sorted(set(paths))}
manifest.write_text(json.dumps(before,indent=2)+'\n')
results=[]
def run(name,app,script,*args):
 cmd=[str(ROOT/'apps'/app/'.venv/bin/python'),str(BASE/script),*args]
 log=BASE/(LABEL+'-'+name+'.log')
 with log.open('x') as f:result=subprocess.run(cmd,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
 results.append({'name':name,'exit':result.returncode,'command':cmd,'log':log.name})
 print(name,result.returncode,flush=True)
 assert result.returncode==0,name
for app in ('youth','savings-officer'):
 run('pdf24-'+app,app,'evaluate.py','--app',app,'--label',LABEL)
run('adaptive-mixed','youth','legacy_mixed.py','evaluate','--label',LABEL)
run('sqlite-consumers','savings-officer','consumer_review.py','--label',LABEL)
for app in ('youth','savings-officer'):
 run('boundaries-'+app,app,'boundaries.py','--app',app,'--label',LABEL)
 run('historical-api-'+app,app,'history_projection.py','--app',app,'--label',LABEL)
 run('household-incoming-'+app,app,'household_projection.py','--app',app,'--label',LABEL)
 run('household-outgoing-'+app,app,'household_outgoing.py','--app',app,'--label',LABEL)
run('partial-income','savings-officer','partial_income.py','--label',LABEL)
for app in ('youth','savings-officer'):
 log=BASE/(LABEL+'-interleave-'+app+'.log')
 cmd=[str(ROOT/'apps'/app/'.venv/bin/python'),'-m','pytest','-q','-p','no:cacheprovider',
      'demo/backend/tests/test_document_date_parity.py::test_phase2_explicit_issue_is_read_and_not_replaced_by_interview',
      'demo/backend/tests/test_nonresident_text_pdf.py','demo/backend/tests/test_nonresident_history_projection.py',
      '--basetemp='+str(ROOT/'.run'/('independent-final-interleave-'+app))]
 with log.open('x') as f:r=subprocess.run(cmd,cwd=ROOT/'apps'/app,stdout=f,stderr=subprocess.STDOUT)
 results.append({'name':'interleave-'+app,'exit':r.returncode,'log':log.name,'command':cmd})
 print('interleave-'+app,r.returncode,flush=True);assert r.returncode==0
after={str(p.relative_to(ROOT)):sha(p) for p in sorted(set(paths))}
assert before==after,'Product changed during independent review'
for app in ('youth','savings-officer'):
 history=json.loads((BASE/(LABEL+'-history-'+app+'.json')).read_text())
 for row in history['rows']:
  assert row['eligibility']['work']['ok'] is None
  assert row['eligibility']['income']['ok'] is None
  assert row['score_sheet']['income_status']=='UNDETERMINED'
  assert row['score_sheet']['income_percent'] is row['score_sheet']['income_over_limit'] is None
  assert row['stored_snapshot_revision_unchanged']
  if row['work_state']=='NOT_MET':assert any(x['code']=='HISTORICAL_WORK_SOURCE_REVIEW' for x in row['ai']['reasons'])
 incoming=json.loads((BASE/(LABEL+'-household-'+app+'.json')).read_text())
 outgoing=json.loads((BASE/(LABEL+'-household-outgoing-'+app+'.json')).read_text())
 assert all(r['code']=='HISTORICAL_HOUSEHOLD_SOURCE_REVIEW' for r in incoming['target_warnings'])
 assert all(r['code']=='HISTORICAL_HOUSEHOLD_SOURCE_REVIEW' for r in outgoing['source_current_reasons'])
 assert outgoing['source_stored_reasons'][0]['code']=='HEALTH_INSURANCE_HOUSEHOLD_OVERLAP'
summary={'label':LABEL,'utc_completed':datetime.now(timezone.utc).isoformat(),'product_files':len(before),
 'unchanged_during_review':True,'results':results,'independent_pdf24_unchanged_expectations':True,
 'adaptive_mixed_reuse_blocked':True,'historical_api_current_facts_unknown':True,
 'historical_db_snapshot_revision_unchanged':True,'household_both_directions_qualified':True,
 'partial_income_metadata_qualified':True,'full_pytest_ci_browser':'Parent verification remains required'}
(BASE/'post-history-review-completion.json').write_text(json.dumps(summary,indent=2)+'\n')
print('FINAL_INDEPENDENT_REVIEW_OK',len(results),'processes;',len(before),'product files stable')
