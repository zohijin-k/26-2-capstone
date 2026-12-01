"""Actual HTTP/SQLite/owner permissions and browser E2E in one fresh clone.

Only this script's synthetic localhost servers/DBs are used. Existing processes
are never stopped. Browser support rows in savings are explicitly fixture-only.
"""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import socket
import sqlite3
import subprocess
import time

import httpx

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[2]
OUT = Path(os.environ.get('ONIT_AUDIT_OUTPUT', str(BASE))).resolve()
OUT.mkdir(parents=True, exist_ok=True)
spec = importlib.util.spec_from_file_location('smoke', ROOT / 'scripts/e2e_smoke.py')
smoke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke)
ports = {'savings-officer': (8000, 8151), 'youth': (8160, 8161)}
for port in [p for values in ports.values() for p in values]:
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', port))
resume = os.environ.get('AUDIT_RESUME') == '1'
if resume:
    assert (OUT / 'savings-mixed-seed.json').exists(), 'Only this recorded synthetic seed can resume'
else:
    for app in ports:
        assert not (ROOT / 'apps' / app / 'demo/demo.db').exists(), 'Need a fresh synthetic DB'
assert not (OUT / 'api-browser.json').exists()
log = (OUT / 'api-browser.log').open('x')
processes = []
env = {**os.environ, 'ENGINE_V2_OCR': 'own', 'JBAI_API_KEY': '',
       'JBAI_ALLOW_REAL_DOCS': 'false', 'PROGRAM_LLM_ENABLED': 'false', 'ONIT_AUDIT_OUTPUT': str(OUT)}


def stored(app, did):
    with sqlite3.connect(f'file:{ROOT/"apps"/app/"demo/demo.db"}?mode=ro', uri=True) as db:
        status, raw, findings = db.execute(
            'select stage1_status,ocr_json,findings_json from document where id=?', (did,)).fetchone()
    return status, json.loads(raw), json.loads(findings)


def document(client, aid, slot, path):
    res = client.post(f'/api/applications/{aid}/documents', data={'slot_key': slot},
                      files={'file': (path.name, path.read_bytes(), 'application/pdf')})
    res.raise_for_status()
    return res.json()


try:
    officer_app = ROOT / 'apps/savings-officer'
    seed_commands = [] if resume else [
        [str(officer_app / '.venv/bin/python'), '-m', 'demo.fixtures.make_samples'],
        [str(officer_app / '.venv/bin/python'), str(BASE / 'seed_savings_mixed.py')]]
    for cmd in seed_commands:
        subprocess.run(cmd, cwd=officer_app, env={**env, 'PYTHONPATH': str(officer_app)},
                       stdout=log, stderr=subprocess.STDOUT, check=True, timeout=180)
    for app, (api_port, ui_port) in ports.items():
        folder = ROOT / 'apps' / app
        for cwd, cmd in [(folder, [str(folder / '.venv/bin/python'), '-m', 'uvicorn', 'demo.backend.main:app',
                                  '--env-file', '.env', '--host', '127.0.0.1', '--port', str(api_port)]),
                         (folder / 'demo/frontend', ['node', 'node_modules/vite/bin/vite.js',
                                                    '--host', '127.0.0.1', '--port', str(ui_port), '--strictPort'])]:
            processes.append(subprocess.Popen(cmd, cwd=cwd, env={**env, 'VITE_API_TARGET': f'http://127.0.0.1:{api_port}'},
                                              stdout=log, stderr=subprocess.STDOUT))
    for api_port, ui_port in ports.values():
        for url in (f'http://127.0.0.1:{api_port}/api/health', f'http://127.0.0.1:{ui_port}'):
            for _ in range(240):
                try:
                    res = httpx.get(url, timeout=2)
                    if res.status_code == 200 and ('/api/health' not in url or
                                                  res.json().get('ocr', {}).get('worker') == 'idle'):
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(.5)
            else:
                raise RuntimeError('Synthetic localhost server did not become ready: ' + url)
    smoke.WORK.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(officer_app / '.venv/bin/python'), str(ROOT / 'handoff/verification/make_upload_set.py'),
                    str(smoke.WORK)], cwd=officer_app, stdout=log, stderr=subprocess.STDOUT, check=True)
    for key, app in [('savings', 'savings-officer'), ('youth', 'youth')]:
        smoke.run(key, {**smoke.TARGETS[key], 'base': f'http://127.0.0.1:{ports[app][0]}'})
    assert not smoke.failures, smoke.failures
    cases = []
    n08 = ROOT / 'handoff/verification/policy-final-20261201/new-independent/inputs/n08-resident-unconfirmed.pdf'
    for app, (port, ui) in ports.items():
        program = 'job_package' if app == 'youth' else 'double_savings'
        client = httpx.Client(base_url=f'http://127.0.0.1:{port}', timeout=600)
        for label, path, expected, identity in [
            ('unobserved', n08, 'NEEDS_REVIEW', ('이서율', '1997-04-23')),
            ('explicit', BASE / 'new-controls/c03-explicit-absence.pdf', 'FAIL', ('한가온', '1998-06-15'))]:
            res = client.post('/api/applications', json={'program_code': program}); res.raise_for_status()
            aid = res.json()['id']
            res = client.post(f'/api/applications/{aid}/identity', json={
                'name': identity[0], 'birth': identity[1], 'phone': '01000000000', 'pledge': True,
                'signature_data_url': smoke.signature_png(), 'signature_kind': 'electronic'}); res.raise_for_status()
            client.put(f'/api/applications/{aid}/doc-context', json={'work_category': '직장가입자'}).raise_for_status()
            body = document(client, aid, 'resident_abstract', path)
            did = body['document_id']
            status, raw, findings = stored(app, did)
            assert status == expected
            # Savings exposes only actionable REUPLOAD_CODES. History absence
            # is intentionally officer-only even when the stored verdict FAILs.
            projection = 'UPLOADED' if app == 'savings-officer' else expected
            assert body['status'] == projection
            assert client.get(f'/api/files/{did}').content == path.read_bytes()
            cases.append({'app': app, 'case': label, 'application_id': aid, 'document_id': did,
                          'api_status': body['status'], 'db_status': status, 'raw': raw, 'findings': findings,
                          'input_sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'original_equal': True})
    # Complete an actual youth HTTP application; the unknown resident must be
    # reviewable rather than a false submission blocker.
    c = httpx.Client(base_url=f'http://127.0.0.1:{ports["youth"][0]}', timeout=600)
    res = c.post('/api/applications', json={'program_code': 'job_package'}); res.raise_for_status()
    aid = res.json()['id']
    form = {'name': '최가상', 'birth': {'y': '1995', 'm': '9', 'd': '26'}, 'gender': '여',
            'address': '전북특별자치도 전주시 가상로 1', 'mobile': '01000000000', 'bankName': '합성은행',
            'accountNo': 'SYNTHETIC-ONLY', 'accountHolder': '최가상', 'bankbookFileName': '합성통장.pdf'}
    for method, url, payload in [
        ('patch', '', {'form1': form}), ('post', '/self-check', {'answers': {'1': '예', '2': '예'}}),
        ('post', '/consents', {'consents': [{'consent_type': 'privacy', 'agreed': True},
                                         {'consent_type': 'third_party', 'agreed': True}]}),
        ('post', '/subsidy-items', {'items': [{'item_type': 'interview', 'count': 1}]})]:
        getattr(c, method)(f'/api/applications/{aid}' + url, json=payload).raise_for_status()
    resident = document(c, aid, 'resident_abstract', n08)
    interview = document(c, aid, 'interview_1_confirmation',
                         ROOT / 'handoff/verification/interview-safety-20261130/regression/interview-missing.pdf')
    ready = c.get(f'/api/applications/{aid}/final-check'); ready.raise_for_status()
    assert ready.json()['can_submit'], ready.text
    c.post(f'/api/applications/{aid}/submit').raise_for_status()
    seed = json.loads((OUT / 'savings-mixed-seed.json').read_text())
    actors = [{'app': 'youth', 'port': ports['youth'][1], 'application_id': aid,
               'original_document_id': resident['document_id'], 'interview_document_id': interview['document_id']},
              {'app': 'savings-officer', 'port': ports['savings-officer'][1],
               'application_id': seed['application_id'], 'original_document_id': seed['document_id']}]
    details = []
    for actor in actors:
        app = actor['app']
        officer = httpx.Client(base_url=f'http://127.0.0.1:{ports[app][0]}', timeout=600)
        officer.post('/api/officer/login', json={'password': smoke.officer_password(ROOT / 'apps' / app)}).raise_for_status()
        res = officer.get(f'/api/officer/applications/{actor["application_id"]}'); res.raise_for_status()
        payload = res.json()
        doc = next(d for d in payload['documents'] if d.get('document_id', d.get('id')) == actor['original_document_id'])
        assert doc.get('stage1_status', doc.get('status')) == 'NEEDS_REVIEW'
        assert 'HISTORY_NOT_OBSERVED' in json.dumps(doc, ensure_ascii=False)
        details.append({'app': app, 'detail': payload})
    (OUT / 'api-browser.json').write_text(json.dumps({'cases': cases, 'officer_details': details,
        'youth_can_submit_with_unobserved_resident': True, 'smoke_failures': smoke.failures,
        'savings_support_scope': seed['scope']}, ensure_ascii=False, indent=2) + '\n')
    actors_path = OUT / 'browser-actors.json'
    actors_path.write_text(json.dumps(actors, ensure_ascii=False, indent=2) + '\n')
    browser_env = {**env, 'PLAYWRIGHT_MODULE': str(ROOT / '.run/browser-tools/node_modules/playwright-core/index.mjs'),
                   'UI_E2E_ACTORS': str(actors_path), 'E2E_OUTPUT_DIR': str(OUT / 'browser-workflow')}
    subprocess.run(['node', str(ROOT / 'handoff/verification/review_workflow.e2e.mjs')], cwd=ROOT,
                   env=browser_env, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=240)
    print('API_DB_AUTH_AND_BROWSER_OK', flush=True)
finally:
    for proc in processes:
        proc.terminate()
    for proc in processes:
        try:
            proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            proc.kill(); proc.wait()
    log.close()
