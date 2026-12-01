"""Finish UI E2E against recorded synthetic API actors, preserving first errors.

Savings Vite proxies its documented API port 8000; it has no override. The
initial 8150 test harness routing failed closed. Product config is unchanged.
"""
from pathlib import Path
import os
import socket
import subprocess
import time
import httpx

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[2]
for port in (8000, 8151, 8160, 8161):
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', port))
env = {**os.environ, 'JBAI_API_KEY': '', 'JBAI_ALLOW_REAL_DOCS': 'false', 'PROGRAM_LLM_ENABLED': 'false'}
label = os.environ.get('BROWSER_RUN_LABEL', 'browser-final')
log = (BASE / (label + '.log')).open('x')
processes = []
try:
    for app, api, ui in [('savings-officer', 8000, 8151), ('youth', 8160, 8161)]:
        folder = ROOT / 'apps' / app
        for cwd, cmd in [(folder, [str(folder / '.venv/bin/python'), '-m', 'uvicorn', 'demo.backend.main:app',
                                  '--env-file', '.env', '--host', '127.0.0.1', '--port', str(api)]),
                         (folder / 'demo/frontend', ['node', 'node_modules/vite/bin/vite.js',
                                                    '--host', '127.0.0.1', '--port', str(ui), '--strictPort'])]:
            processes.append(subprocess.Popen(cmd, cwd=cwd, env={**env, 'VITE_API_TARGET': f'http://127.0.0.1:{api}'},
                                              stdout=log, stderr=subprocess.STDOUT))
    for url in ('http://127.0.0.1:8000/api/health', 'http://127.0.0.1:8160/api/health',
                'http://127.0.0.1:8151', 'http://127.0.0.1:8161'):
        for _ in range(240):
            try:
                res = httpx.get(url, timeout=2)
                if res.status_code == 200:
                    break
            except httpx.HTTPError:
                pass
            time.sleep(.5)
        else:
            raise RuntimeError('Synthetic localhost not ready: ' + url)
    browser_env = {**env, 'PLAYWRIGHT_MODULE': str(ROOT / '.run/browser-tools/node_modules/playwright-core/index.mjs'),
                   'UI_E2E_ACTORS': str(BASE / 'browser-actors.json'),
                   'E2E_OUTPUT_DIR': str(BASE / label)}
    subprocess.run(['node', str(BASE / 'address_workflow.e2e.mjs')], cwd=ROOT,
                   env=browser_env, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=240)
    print('BROWSER_BOTH_BUSINESSES_3_WIDTHS_OK')
finally:
    for proc in processes:
        proc.terminate()
    for proc in processes:
        try:
            proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            proc.kill(); proc.wait()
    log.close()
