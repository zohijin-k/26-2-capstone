"""UI-only seeded savings workflow; fixture data is not OCR performance evidence."""
from pathlib import Path
import json,os,sqlite3,subprocess,time,importlib.util
import httpx
ROOT=Path(__file__).resolve().parents[3];BASE=Path(__file__).resolve().parent;APP=ROOT/'apps/savings-officer'
log=(BASE/'savings-ui.log').open('x');processes=[]
try:
 for module in ['demo.fixtures.make_samples','demo.backend.tools.seed_officer_demo']:
  result=subprocess.run([str(APP/'.venv/bin/python'),'-m',module],cwd=APP,stdout=subprocess.PIPE,stderr=log,text=True,check=True)
  if module.endswith('seed_officer_demo'):seed=json.loads(result.stdout)
 (BASE/'savings-ui-seed.json').write_text(json.dumps({'scope':'UI-only official synthetic seed CLI uses FixtureOcr explicitly; excluded from actual OCR and independent denominators','result':seed},ensure_ascii=False,indent=2)+'\n')
 aid=seed['applications']['needs-review']['application_id']
 with sqlite3.connect(f'file:{APP/"demo/demo.db"}?mode=ro',uri=True) as db:
  docs=db.execute('select id,slot_key,stage1_status from document where application_id=?',(aid,)).fetchall()
 did=next(row[0] for row in docs if row[1]=='resident_abstract')
 for cwd,cmd in [(APP,[str(APP/'.venv/bin/python'),'-m','uvicorn','demo.backend.main:app','--env-file','.env','--host','127.0.0.1','--port','8000']),(APP/'demo/frontend',['node','node_modules/vite/bin/vite.js','--port','5174','--strictPort'])]:
  processes.append(subprocess.Popen(cmd,cwd=cwd,stdout=log,stderr=subprocess.STDOUT,env={**os.environ,'JBAI_API_KEY':'','JBAI_ALLOW_REAL_DOCS':'false','PROGRAM_LLM_ENABLED':'false'}))
 for url in ['http://127.0.0.1:8000/api/health','http://localhost:5174']:
  for _ in range(120):
   try:
    if httpx.get(url,timeout=2).status_code==200:break
   except Exception:pass
   time.sleep(.5)
  else:raise RuntimeError('local UI server not ready')
 spec=importlib.util.spec_from_file_location('smoke',ROOT/'scripts/e2e_smoke.py');smoke=importlib.util.module_from_spec(spec);spec.loader.exec_module(smoke)
 with httpx.Client(base_url='http://127.0.0.1:8000') as c:
  c.post('/api/officer/login',json={'password':smoke.officer_password(APP)}).raise_for_status()
  detail=c.get(f'/api/officer/applications/{aid}');detail.raise_for_status();api=detail.json()['documents']
  projected={d.get('document_id',d.get('id')):d.get('stage1_status',d.get('status')) for d in api}
  checks=[{'document_id':did,'slot':slot,'db_status':status,'officer_status':projected[did],'equal':status==projected[did]} for did,slot,status in docs]
  assert all(r['equal'] for r in checks)
  (BASE/'savings-browser-consistency.json').write_text(json.dumps({'scope':'Fixture-seeded UI row API/DB consistency only, not actual OCR inference','documents':checks},ensure_ascii=False,indent=2)+'\n')
 actors=BASE/'savings-browser-actors.json';actors.write_text(json.dumps([{'app':'savings-officer','port':5174,'application_id':aid,'original_document_id':did}]))
 env={**os.environ,'PLAYWRIGHT_MODULE':str(ROOT/'.run/browser-tools/node_modules/playwright/index.mjs'),'CHROMIUM_EXECUTABLE':'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome','UI_E2E_ACTORS':str(actors),'E2E_OUTPUT_DIR':str(BASE/'savings-browser')}
 subprocess.run(['node','handoff/verification/review_workflow.e2e.mjs'],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=180)
 print('SAVINGS_UI_FIXTURE_WORKFLOW_OK')
finally:
 for p in processes:p.terminate()
 for p in processes:
  try:p.wait(timeout=30)
  except subprocess.TimeoutExpired:p.kill();p.wait()
 log.close()
