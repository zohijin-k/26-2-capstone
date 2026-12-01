"""Actual server API, SQLite, officer UI and full review; isolated synthetic clone."""
import subprocess,json,os,time,sqlite3,hashlib,importlib.util
from pathlib import Path
import httpx
BASE=Path(__file__).resolve().parent;ROOT=BASE.parents[2]
spec=importlib.util.spec_from_file_location('smoke',ROOT/'scripts/e2e_smoke.py');smoke=importlib.util.module_from_spec(spec);spec.loader.exec_module(smoke)
log=(BASE/'api-browser.log').open('w')
try:
 for command in (['zsh','scripts/run-savings.sh'],['zsh','scripts/run-youth.sh']):
  subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=300)
 subprocess.run([str(ROOT/'apps/youth/.venv/bin/python'),'scripts/e2e_smoke.py'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=600)
 client=httpx.Client(base_url='http://127.0.0.1:8010',timeout=600)
 aid=client.post('/api/applications',json={'program_code':'job_package'}).json()['id']
 # Legacy direct synthetic flow, with actual original uploads and review submission.
 form={'name':'최가상','birth':{'y':'1995','m':'9','d':'26'},'gender':'여','address':'전북특별자치도 전주시 가상로 1','mobile':'01000000000','bankName':'합성은행','accountNo':'SYNTHETIC-ONLY','accountHolder':'최가상','bankbookFileName':'합성통장.pdf'}
 for method,url,body in [('patch',f'/api/applications/{aid}',{'form1':form}),('post',f'/api/applications/{aid}/self-check',{'answers':{'1':'예','2':'예'}}),('post',f'/api/applications/{aid}/consents',{'consents':[{'consent_type':'privacy','agreed':True},{'consent_type':'third_party','agreed':True}]}),('post',f'/api/applications/{aid}/subsidy-items',{'items':[{'item_type':'interview','count':1}]})]:
  res=getattr(client,method)(url,json=body);res.raise_for_status()
 source=ROOT/'handoff/verification/interview-safety-20261130/regression/resident-text.pdf'
 rows=[]
 for slot,path in [('resident_abstract',source),('interview_1_confirmation',ROOT/'handoff/verification/interview-safety-20261130/regression/interview-missing.pdf')]:
  res=client.post(f'/api/applications/{aid}/documents',data={'slot_key':slot},files={'file':(path.name,path.read_bytes(),'application/pdf')});res.raise_for_status()
  body=res.json();did=body['document_id']
  with sqlite3.connect(f'file:{ROOT/"apps/youth/demo/demo.db"}?mode=ro',uri=True) as db:
   status,ocr,findings=db.execute('select stage1_status,ocr_json,findings_json from document where id=?',(did,)).fetchone()
  row={'slot':slot,'document_id':did,'api_status':body['status'],'stored_status':status,'ocr':json.loads(ocr),'findings':json.loads(findings),'source':str(path),'original_equal':client.get(f'/api/files/{did}').content==path.read_bytes()}
  rows.append(row)
 readiness=client.get(f'/api/applications/{aid}/final-check');readiness.raise_for_status()
 result={'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'application_id':aid,'documents':rows,'final_check':readiness.json()}
 (BASE/'api-browser-pre-submit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
 assert readiness.json()['can_submit'],readiness.text
 submission=client.post(f'/api/applications/{aid}/submit');submission.raise_for_status()
 officer=httpx.Client(base_url='http://127.0.0.1:8010',timeout=600)
 officer.post('/api/officer/login',json={'password':smoke.officer_password(ROOT/'apps/youth')}).raise_for_status()
 detail=officer.get(f'/api/officer/applications/{aid}');detail.raise_for_status()
 with sqlite3.connect(f'file:{ROOT/"apps/youth/demo/demo.db"}?mode=ro',uri=True) as db:
  review=db.execute('select stage1_status,final_status,review_payload_json from review where application_id=?',(aid,)).fetchone()
 result.update(officer_detail=detail.json(),review={'stage1_status':review[0],'final_status':review[1],'payload':json.loads(review[2])})
 assert rows[1]['stored_status']==rows[1]['api_status']=='NEEDS_REVIEW'
 assert review[0]=='NEEDS_REVIEW' and review[1]!='PASS'
 (BASE/'api-browser.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
 actors=[{'app':'youth','port':5183,'application_id':aid,'original_document_id':rows[0]['document_id'],'interview_document_id':rows[1]['document_id']}]
 (BASE/'browser-actors.json').write_text(json.dumps(actors))
 env={**os.environ,'VERIFIED_HEAD':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'UI_E2E_ACTORS':str(BASE/'browser-actors.json'),'E2E_OUTPUT_DIR':str(BASE/'browser'),
 'PLAYWRIGHT_MODULE':os.environ.get('PLAYWRIGHT_MODULE','playwright')}
 subprocess.run(['node',str(ROOT/'handoff/verification/interview-safety-20261130/interview.e2e.mjs')],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=180)
 subprocess.run(['node','handoff/verification/review_workflow.e2e.mjs'],cwd=ROOT,env={**env,'E2E_OUTPUT_DIR':str(BASE/'browser-workflow')},stdout=log,stderr=subprocess.STDOUT,check=True,timeout=180)
 print('API_DB_OFFICER_SUMMARY_BROWSER_OK',flush=True)
finally:
 subprocess.run(['zsh','scripts/stop.sh'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
 log.close()
