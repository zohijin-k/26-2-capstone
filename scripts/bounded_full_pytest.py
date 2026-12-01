"""Run every backend test on a fresh synthetic clone with bounded disk retention.

python3 scripts/bounded_full_pytest.py [savings-officer youth]
Start with 6.5 GiB free; stop below 6 GiB, checking every second. Passing tmp_path
files are removed immediately. The full_pytest.sh lock is shared; its original
20-GiB start requirement is unchanged. Logs remain in .run/bounded-full-*.
"""
from pathlib import Path
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
selected = sys.argv[1:] or ['savings-officer', 'youth']
if len(set(selected)) != len(selected) or any(name not in ('savings-officer', 'youth') for name in selected):
    raise SystemExit('Usage: python3 scripts/bounded_full_pytest.py [savings-officer youth]')
run = Path(os.environ.get('ONIT_RUN_DIR', str(ROOT / '.run'))).resolve()
run.mkdir(parents=True, exist_ok=True)
lock = run / 'full-pytest.lock'
try:
    lock.mkdir()
except FileExistsError:
    raise SystemExit(f'Full pytest is running, or its recorded lock needs checking: {lock}')
(lock / 'pid').write_text(str(os.getpid()))
output = Path(tempfile.mkdtemp(prefix='bounded-full-', dir=run))
active_process = None
active_work = None
results = []


def free_bytes():
    return min(shutil.disk_usage(ROOT).free, shutil.disk_usage(output).free)


def stop_child(process):
    if process is not None and process.poll() is None:
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            process.wait(timeout=30)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()


def interrupted(signum, _frame):
    raise SystemExit(128 + signum)


signal.signal(signal.SIGTERM, interrupted)
try:
    for name in selected:
        app = ROOT / 'apps' / name
        python = app / '.venv/bin/python'
        if not python.is_file():
            raise SystemExit(f'{python} missing; run scripts/setup.sh first')
        if free_bytes() < 6.5 * 1024 ** 3:
            raise SystemExit('REFUSED: at least 6.5 GiB free is required')
        active_work = Path(tempfile.mkdtemp(prefix=name + '-', dir=output))
        (active_work / 'tmp').mkdir()
        command = [str(python), '-m', 'pytest', '-q', '-p', 'no:cacheprovider', '-rs',
                   '-o', 'tmp_path_retention_policy=failed', '--basetemp=' + str(active_work / 'pytest')]
        env = {**os.environ, 'TMPDIR': str(active_work / 'tmp'), 'JBAI_API_KEY': '',
               'JBAI_ALLOW_REAL_DOCS': 'false', 'PROGRAM_LLM_ENABLED': 'false', 'PYTHONDONTWRITEBYTECODE': '1'}
        minimum = free_bytes()
        started = time.monotonic()
        stopped = False
        with (output / ('full-' + name + '.log')).open('x') as log:
            log.write(json.dumps({'cwd': str(app), 'argv': command, 'free_start': minimum,
                                  'runner_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                                  'git_head': subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip()}) + '\n')
            log.flush()
            active_process = subprocess.Popen(command, cwd=app, env=env, stdout=log,
                                              stderr=subprocess.STDOUT, start_new_session=True)
            while active_process.poll() is None:
                free = free_bytes()
                minimum = min(minimum, free)
                if free < 6 * 1024 ** 3:
                    stopped = True
                    stop_child(active_process)
                    break
                time.sleep(1)
            rc = active_process.wait()
            active_process = None
        row = {'app': name, 'exit': rc, 'disk_stopped': stopped, 'minimum_free_bytes': minimum,
               'seconds': time.monotonic() - started, 'command': command}
        results.append(row)
        (output / 'results.json').write_text(json.dumps(results, indent=2) + '\n')
        print(json.dumps(row), flush=True)
        shutil.rmtree(active_work)
        active_work = None
        if rc or stopped:
            raise SystemExit(rc if rc > 0 else 1)
finally:
    stop_child(active_process)
    if active_work is not None:
        shutil.rmtree(active_work)
    if (lock / 'pid').is_file() and (lock / 'pid').read_text() == str(os.getpid()):
        (lock / 'pid').unlink()
        lock.rmdir()
