"""Actual HTTP, isolated new synthetic SQLite and real browser/PDF.js verification.

All submitted documents use read_document; no FixtureOcr or API mocks. Existing
servers are never stopped. Only this new clone's synthetic demo DBs are created.
"""
from pathlib import Path
import hashlib, importlib.util, json, os, socket, sqlite3, subprocess, time
import httpx
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[2]
OUT=BASE/os.environ.get('D10B_HTTP_LABEL','http-browser')
OUT.mkdir(exist_ok=False)
spec=importlib.util.spec_from_file_location('smoke',ROOT/'scripts/e2e_smoke.py')
smoke=importlib.util.module_from_spec(spec);spec.loader.exec_module(smoke)
ports={'savings-officer':(8000,8171),'youth':(8180,8181)}
for api,ui in ports.values():
    for port in (api,ui):
        with socket.socket() as s:s.bind(('127.0.0.1',port))
for app in ports:
    database=ROOT/'apps'/app/'demo/demo.db'
    if os.environ.get('D10B_EXISTING_SYNTHETIC_DB')=='1':
        assert (BASE/'http-browser/api-db.json').exists(), 'Only the recorded audit DB may be reused'
        assert database.is_file() and ROOT.name=='d10b-nonresident-20261201'
    else:
        assert not database.exists(),'Only fresh synthetic databases'
env={**os.environ,'ENGINE_V2_OCR':'own','JBAI_API_KEY':'','JBAI_ALLOW_REAL_DOCS':'false','PROGRAM_LLM_ENABLED':'false'}
procs=[];log=(OUT/'execution.log').open('x')
def dbrow(app,did):
    with sqlite3.connect(f'file:{ROOT/"apps"/app/"demo/demo.db"}?mode=ro',uri=True) as db:
        row=db.execute('select stage1_status,ocr_json,findings_json from document where id=?',(did,)).fetchone()
    return dict(status=row[0],ocr=json.loads(row[1]),findings=json.loads(row[2]))
def upload(c,aid,slot,path):
    r=c.post(f'/api/applications/{aid}/documents',data={'slot_key':slot},
        files={'file':(path.name,path.read_bytes(),'application/pdf')});r.raise_for_status();return r.json()
try:
    for app,(api,ui) in ports.items():
        folder=ROOT/'apps'/app
        for cwd,cmd in [(folder,[str(folder/'.venv/bin/python'),'-m','uvicorn','demo.backend.main:app','--env-file','.env','--host','127.0.0.1','--port',str(api)]),
            (folder/'demo/frontend',['node','node_modules/vite/bin/vite.js','--host','127.0.0.1','--port',str(ui),'--strictPort'])]:
            procs.append(subprocess.Popen(cmd,cwd=cwd,env={**env,'VITE_API_TARGET':f'http://127.0.0.1:{api}'},stdout=log,stderr=subprocess.STDOUT))
    for api,ui in ports.values():
        for url in (f'http://127.0.0.1:{api}/api/health',f'http://127.0.0.1:{ui}'):
            for _ in range(240):
                try:
                    r=httpx.get(url,timeout=2)
                    if r.status_code==200 and ('/api/health' not in url or r.json().get('ocr',{}).get('worker')=='idle'):break
                except httpx.HTTPError:pass
                time.sleep(.5)
            else:raise RuntimeError('Synthetic server not ready: '+url)
    smoke.WORK.mkdir(parents=True,exist_ok=True)
    subprocess.run([str(ROOT/'apps/savings-officer/.venv/bin/python'),str(ROOT/'handoff/verification/make_upload_set.py'),str(smoke.WORK)],
        cwd=ROOT/'apps/savings-officer',env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
    for key,app in [('savings','savings-officer'),('youth','youth')]:
        smoke.run(key,{**smoke.TARGETS[key],'base':f'http://127.0.0.1:{ports[app][0]}'})
    assert not smoke.failures,smoke.failures
    actors=[];results=[]
    for app,(api,ui) in ports.items():
        c=httpx.Client(base_url=f'http://127.0.0.1:{api}',timeout=600)
        program='double_savings' if app=='savings-officer' else 'job_package'
        r=c.post('/api/applications',json={'program_code':program});r.raise_for_status();aid=r.json()['id']
        form={'savingPurpose':'주거자금','priorJoined':'아니오','name':'합성가상','birth':{'y':'1995','m':'9','d':'26'},
            'gender':'여','address':'전북특별자치도 전주시 합성로 1','mobile':'01000000000','email':'synthetic@example.com',
            'transferIn':{'y':'2020','m':'1','d':'1'},'householdType':'그 외 일반 가구','householdSize':'1인',
            'workType':'일용직','employedAt':{'y':'2020','m':'1','d':'1'},'workplaceRegion':'전북특별자치도 내 지역',
            'workplaceName':'합성사업장','bankName':'합성은행','accountNo':'SYNTHETIC-ONLY','accountHolder':'합성가상','bankbookFileName':'합성통장.pdf'}
        for method,suffix,body in [('patch','',{'form1':form}),('post','/self-check',{'answers':{str(i):'예' for i in range(1,9)}}),
            ('post','/consents',{'consents':[{'consent_type':kind,'agreed':True,
                **({'signature_kind':'electronic','signature_data_url':smoke.signature_png()} if kind=='admin_info' else {})}
                for kind in ('privacy','unique_id','third_party','admin_info')]})]:
            getattr(c,method)(f'/api/applications/{aid}'+suffix,json=body).raise_for_status()
        resident=ROOT/'handoff/verification/policy-final-20261201/new-independent/inputs/n08-resident-unconfirmed.pdf'
        files=[('resident_abstract',resident)]
        if app=='youth':
            c.post(f'/api/applications/{aid}/subsidy-items',json={'items':[{'item_type':'interview','count':1}]}).raise_for_status()
            slot='interview_1_confirmation';path=BASE/'controls/interview-hidden-missing.pdf'
        else:
            c.put(f'/api/applications/{aid}/doc-context',json={'work_category':'지역가입자·피부양자'}).raise_for_status()
            for slot0,kind in [('nhis_payment','payment'),('nhis_qualification','qualification'),('nhis_acquisition_loss','acquisition')]:
                files.append((slot0,BASE/'supplement'/(kind+'-normal.pdf')))
            slot='work_proof';path=BASE/'daily-corrected/daily-render3.pdf'
        files.append((slot,path))
        docs=[]
        for sk,pdf in files:
            body=upload(c,aid,sk,pdf);did=body['document_id'];stored=dbrow(app,did)
            assert stored['status']=='NEEDS_REVIEW',(app,sk,stored)
            assert c.get(f'/api/files/{did}').content==pdf.read_bytes()
            docs.append(dict(slot=sk,document_id=did,api_status=body['status'],db=stored,source_sha256=hashlib.sha256(pdf.read_bytes()).hexdigest()))
            if sk==slot:target=did
        ready=c.get(f'/api/applications/{aid}/final-check');ready.raise_for_status();assert ready.json()['can_submit'],ready.text
        submitted=c.post(f'/api/applications/{aid}/submit');submitted.raise_for_status()
        officer=httpx.Client(base_url=c.base_url,timeout=60)
        assert officer.get(f'/api/files/{target}').status_code in (401,403,404)
        officer.post('/api/officer/login',json={'password':smoke.officer_password(ROOT/'apps'/app)}).raise_for_status()
        detail=officer.get(f'/api/officer/applications/{aid}');detail.raise_for_status();payload=detail.json()
        doc=next(d for d in payload['documents'] if d['document_id']==target)
        assert 'PDF_TEXT_UNVERIFIED' in doc['ocr_fallback_reason'] and doc['status']=='NEEDS_REVIEW'
        stranger=httpx.Client(base_url=c.base_url,timeout=30)
        stranger.post('/api/applications',json={'program_code':program}).raise_for_status()
        assert stranger.get(f'/api/files/{target}').status_code in (401,403,404)
        assert officer.get(f'/api/files/{target}').content==path.read_bytes()
        with sqlite3.connect(f'file:{ROOT/"apps"/app/"demo/demo.db"}?mode=ro',uri=True) as db:
            stage,final=db.execute('select stage1_status,final_status from review where application_id=?',(aid,)).fetchone()
        assert stage=='NEEDS_REVIEW' and final!='PASS',(stage,final)
        actors.append(dict(app=app,port=ui,application_id=aid,document_id=target,document_label=doc['label'],source=str(path),expect_blank_original=app=='savings-officer'))
        results.append(dict(app=app,application_id=aid,documents=docs,stage1=stage,final=final,officer_detail=payload,
            original_equal=True,foreign_owner_denied=True,anonymous_denied=True,fixture_used=False))
    (OUT/'api-db.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
    (OUT/'actors.json').write_text(json.dumps(actors,ensure_ascii=False,indent=2)+'\n')
    if os.environ.get('D10B_HISTORY_BROWSER')=='1':
        subprocess.run([str(ROOT/'apps/savings-officer/.venv/bin/python'),str(BASE/'seed_history_browser.py')],
            cwd=ROOT/'apps/savings-officer',env={**env,'D10B_ACTORS':str(OUT/'actors.json')},
            stdout=log,stderr=subprocess.STDOUT,check=True)
    browser_env={**env,'PLAYWRIGHT_MODULE':str(ROOT/'.run/browser-tools/node_modules/playwright-core/index.mjs'),
        'UI_E2E_ACTORS':str(OUT/'actors.json'),'E2E_OUTPUT_DIR':str(OUT/'browser')}
    subprocess.run(['node',str(BASE/'pdf_review.e2e.mjs')],cwd=ROOT,env=browser_env,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=240)
    print('D10B_REAL_HTTP_SQLITE_AUTH_BROWSER_OK',flush=True)
finally:
    for proc in procs:proc.terminate()
    for proc in procs:
        try:proc.wait(timeout=30)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()
    log.close()
