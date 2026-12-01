from pathlib import Path
import subprocess,time,os
root=Path.cwd()/'.run/single-clone';out=Path.cwd()/'handoff/verification/policy-final-20261201'
processes=[];logs=[]
(out/'single-clone-port-refusal.txt').write_text('2026-12-01: scripts/run-savings.sh refused because localhost5173 was occupied by an unrelated project dev server. No unrelated process was stopped. API ports8000/8010 were free. Fresh clone API-only E2E ran on these documented API ports with isolated clone DB, fresh dependencies and copied verified offline models; frontend validation is in single-clone-test-all.log.\n')
try:
 import httpx
 for app,port in [('savings-officer',8000),('youth',8010)]:
  log=(out/f'single-clone-{app}-api.log').open('x');logs.append(log)
  proc=subprocess.Popen([str(root/'apps'/app/'.venv/bin/python'),'-m','uvicorn','demo.backend.main:app','--env-file','.env','--host','127.0.0.1','--port',str(port)],cwd=root/'apps'/app,stdout=log,stderr=subprocess.STDOUT,env={**os.environ,'JBAI_API_KEY':'','JBAI_ALLOW_REAL_DOCS':'false','PROGRAM_LLM_ENABLED':'false'})
  processes.append(proc)
  for _ in range(150):
   if proc.poll() is not None:raise RuntimeError(f'{app} exited {proc.returncode}')
   try:
    if httpx.get(f'http://127.0.0.1:{port}/api/health',timeout=2).json().get('ocr',{}).get('worker')=='idle':break
    # The health shape is inspected by the repository's run script too.
    if '"worker":"idle"' in httpx.get(f'http://127.0.0.1:{port}/api/health',timeout=2).text.replace(' ',''):break
   except Exception:pass
   time.sleep(1)
  else:raise RuntimeError(f'{app} timeout')
 with (out/'single-clone-e2e.log').open('x') as log:
  subprocess.run([str(root/'apps/savings-officer/.venv/bin/python'),'scripts/e2e_smoke.py'],cwd=root,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=600)
 print('SINGLE_CLONE_API_E2E_OK')
finally:
 for p in processes:
  p.terminate()
 for p in processes:
  try:p.wait(timeout=30)
  except subprocess.TimeoutExpired:p.kill();p.wait()
 for log in logs:log.close()
