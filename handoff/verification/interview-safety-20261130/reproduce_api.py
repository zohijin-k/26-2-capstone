"""Frozen former fresh28 cases are regressions; real loopback API, isolated clone DB."""
import argparse, hashlib, importlib.util, json, sqlite3, subprocess, time
from pathlib import Path
import httpx
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[2]
p=argparse.ArgumentParser();p.add_argument('--phase',choices=['before','after'],required=True);args=p.parse_args()
spec=importlib.util.spec_from_file_location('smoke',ROOT/'scripts/e2e_smoke.py')
smoke=importlib.util.module_from_spec(spec);spec.loader.exec_module(smoke)
log=(BASE/f'api-{args.phase}.log').open('w')
server=subprocess.Popen(['zsh','scripts/run-youth.sh'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
try:
 server.wait(timeout=300)
 if server.returncode: raise RuntimeError('server start failed')
 client=httpx.Client(base_url='http://127.0.0.1:8010',timeout=600)
 created=client.post('/api/applications',json={'program_code':'job_package'});created.raise_for_status();aid=created.json()['id']
 verified=client.post(f'/api/applications/{aid}/identity',json={'name':'최가상','birth':'1995-09-26','phone':'01000000000','pledge':True,'signature_data_url':smoke.signature_png(),'signature_kind':'electronic'});verified.raise_for_status()
 selected=client.post(f'/api/applications/{aid}/subsidy-items',json={'items':[{'item_type':'interview','count':1}]});selected.raise_for_status()
 records=[]
 for name in ('interview-text','interview-missing','interview-no-issue'):
  path=BASE/'regression'/(name+'.pdf')
  response=client.post(f'/api/applications/{aid}/documents',data={'slot_key':'interview_1_confirmation'},files={'file':(path.name,path.read_bytes(),'application/pdf')});response.raise_for_status()
  did=response.json()['document_id']
  with sqlite3.connect(f'file:{ROOT / "apps/youth/demo/demo.db"}?mode=ro',uri=True) as db:
   status,ocr,findings=db.execute('select stage1_status,ocr_json,findings_json from document where id=?',(did,)).fetchone()
  original=client.get(f'/api/files/{did}');original.raise_for_status()
  records.append({'case':name,'application_id':aid,'document_id':did,'http_status':response.status_code,'api':response.json(),'stored_status':status,'stored_ocr':json.loads(ocr),'stored_findings':json.loads(findings),'input_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'original_unchanged':original.content==path.read_bytes()})
 result={'source_head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'phase':args.phase,'scope':'actual youth API/worker/isolated synthetic SQLite; former fresh28 regression, not independent evaluation','records':records}
 (BASE/f'api-{args.phase}.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 print([(r['case'],r['stored_status']) for r in records])
 assert [r['stored_status'] for r in records]==(['PASS','PASS','NEEDS_REVIEW'] if args.phase=='before' else ['PASS','NEEDS_REVIEW','NEEDS_REVIEW'])
 assert all(r['original_unchanged'] for r in records)
finally:
 subprocess.run(['zsh','scripts/stop.sh','youth'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
 log.close()
