"""Read-only final browser checks against the recorded synthetic actors."""
from pathlib import Path
import os,socket,subprocess,time
import httpx
B=Path(__file__).resolve().parent;R=B.parents[2];D=B/'http-browser-final2'
label=os.environ.get('D10B_BROWSER_LABEL','browser-post-display')
assert (D/'actors.json').exists();assert not (D/label).exists()
for port in (8000,8171,8180,8181):
 with socket.socket() as s:s.bind(('127.0.0.1',port))
procs=[];log=(D/(label+'.log')).open('x');env={**os.environ,'ENGINE_V2_OCR':'own','JBAI_API_KEY':'','JBAI_ALLOW_REAL_DOCS':'false','PROGRAM_LLM_ENABLED':'false'}
try:
 for app,api,ui in [('savings-officer',8000,8171),('youth',8180,8181)]:
  folder=R/'apps'/app
  for cwd,cmd in [(folder,[str(folder/'.venv/bin/python'),'-m','uvicorn','demo.backend.main:app','--env-file','.env','--host','127.0.0.1','--port',str(api)]),
     (folder/'demo/frontend',['node','node_modules/vite/bin/vite.js','--host','127.0.0.1','--port',str(ui),'--strictPort'])]:
   procs.append(subprocess.Popen(cmd,cwd=cwd,env={**env,'VITE_API_TARGET':f'http://127.0.0.1:{api}'},stdout=log,stderr=subprocess.STDOUT))
 for url in ('http://127.0.0.1:8000/api/health','http://127.0.0.1:8180/api/health','http://127.0.0.1:8171','http://127.0.0.1:8181'):
  for _ in range(240):
   try:
    if httpx.get(url,timeout=2).status_code==200:break
   except httpx.HTTPError:pass
   time.sleep(.5)
  else:raise RuntimeError('Synthetic server not ready')
 subprocess.run(['node',str(B/'pdf_review.e2e.mjs')],cwd=R,env={**env,
  'PLAYWRIGHT_MODULE':str(R/'.run/browser-tools/node_modules/playwright-core/index.mjs'),
  'UI_E2E_ACTORS':str(D/'actors.json'),'E2E_OUTPUT_DIR':str(D/label)},stdout=log,stderr=subprocess.STDOUT,check=True,timeout=240)
 print('FINAL_PDFJS_AND_HISTORY_DISPLAY_9_VIEWPORTS_OK')
finally:
 for p in procs:p.terminate()
 for p in procs:
  try:p.wait(timeout=30)
  except subprocess.TimeoutExpired:p.kill();p.wait()
 log.close()
