"""Match the frozen final-v3 production-checklist cases through real HTTP/SQLite."""
from pathlib import Path
import json,subprocess,sqlite3,hashlib,importlib.util
import httpx
BASE=Path(__file__).resolve().parent;ROOT=BASE.parents[2];SET=BASE/'independent-final-v3'
s=importlib.util.spec_from_file_location('smoke',ROOT/'scripts/e2e_smoke.py');smoke=importlib.util.module_from_spec(s);s.loader.exec_module(smoke)
records=[];excluded=[];log=(BASE/'independent-v3-api.log').open('x')
try:
 for command in (['zsh','scripts/run-savings.sh'],['zsh','scripts/run-youth.sh']):subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=300)
 for app,port,program in [('youth',8010,'job_package'),('savings-officer',8000,'double_savings')]:
  c=httpx.Client(base_url=f'http://127.0.0.1:{port}',timeout=600)
  aid=c.post('/api/applications',json={'program_code':program}).json()['id']
  res=c.post(f'/api/applications/{aid}/identity',json={'name':'문하람','birth':'1998-02-16','phone':'01000000000','pledge':True,'signature_data_url':smoke.signature_png(),'signature_kind':'electronic'});res.raise_for_status()
  res=c.put(f'/api/applications/{aid}/doc-context',json={'work_category':'사업소득 사업자'});res.raise_for_status()
  if app=='youth':
   res=c.post(f'/api/applications/{aid}/subsidy-items',json={'items':[{'item_type':'interview','count':1},{'item_type':'suit','count':1,'receipts':[46300]},{'item_type':'certificate','count':1,'receipts':[23000]}]});res.raise_for_status()
  listing=c.get(f'/api/applications/{aid}/required-documents');listing.raise_for_status();requirements={r['slot_key']:r for r in listing.json()['items']}
  direct={r['id']:r for r in json.loads((SET/('first-youth.json' if app=='youth' else 'first-savings.json')).read_text())['records']}
  for g in [g for g in json.loads((SET/'gold.json').read_text()) if g['app']==app]:
   if g['kind']=='manual_other':excluded.append({'id':g['id'],'reason':'direct-only explicitly configured unknown requirement; no such canonical slot in built-in program'});continue
   path=SET/g['path'];slot={'interview':'interview_1_confirmation','exam':'certificate_1_exam','receipt':'suit_1_receipt','qualification':'nhis_qualification','business':'work_proof','resident':'resident_abstract'}[g['kind']]
   data={'slot_key':slot}
   # Direct production_checklist evaluation supplies no declared date to youth extras.
   if app=='savings-officer' and requirements[slot]['check_declared_date'] and g['kind']!='resident':data['declared_issue_date']='2026-11-14'
   res=c.post(f'/api/applications/{aid}/documents',data=data,files={'file':(path.name,path.read_bytes(),'application/pdf')});res.raise_for_status();did=res.json()['document_id']
   with sqlite3.connect(f'file:{ROOT/"apps"/app/"demo/demo.db"}?mode=ro',uri=True) as db:
    status,raw,findings=db.execute('select stage1_status,ocr_json,findings_json from document where id=?',(did,)).fetchone()
   raw=json.loads(raw)
   row={'id':g['id'],'app':app,'document_id':did,'application_id':aid,'request':data,'direct_status':direct[g['id']]['status'],'db_status':status,'api_status':res.json()['status'],'input_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'original_equal':c.get(f'/api/files/{did}').content==path.read_bytes(),'raw_fields_match':raw['fields']==direct[g['id']]['ocr']['fields'],'db_fields':raw['fields'],'db_findings':json.loads(findings)}
   row['matches']=row['direct_status']==row['db_status'] and row['raw_fields_match'] and row['original_equal']
   row['projection_valid']=res.json()['status']==('REUPLOAD_REQUIRED' if status=='FAIL' else 'UPLOADED') if app=='savings-officer' else res.json()['status']==status
   records.append(row)
 result={'product_head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'classification':'same final-v3 documents HTTP/storage consistency; not new independent samples','frozen_documents':24,'api_denominator':len(records),'excluded':excluded,'matches':sum(r['matches'] and r['projection_valid'] for r in records),'records':records}
 (BASE/'independent-v3-api.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 print('FINAL_V3_API_DB_MATCH',result['matches'],'/',result['api_denominator'])
 assert result['api_denominator']==result['matches']==23
finally:
 subprocess.run(['zsh','scripts/stop.sh'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT);log.close()
