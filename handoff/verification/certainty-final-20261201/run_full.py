"""Complete, unselected pytest with passed tmp_path cleanup and disk monitoring.

This low-space audit runner does not bypass or alter full_pytest.sh's 20GB guard.
It keeps failed evidence and stops at 350MiB. Use on synthetic data only.
"""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import time

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
result_path = OUT / 'full-results.json'
assert not result_path.exists(), 'Never replace prior results'
paths = sorted(p for app in ('youth', 'savings-officer')
               for p in (ROOT / 'apps' / app).rglob('*.py')
               if '.venv' not in p.parts and '.trellis' not in p.parts)
hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
results = []
for name in ('savings-officer', 'youth'):
    app = ROOT / 'apps' / name
    base = ROOT / '.run/certainty-full' / name
    assert not base.exists()
    base.mkdir(parents=True)
    free = shutil.disk_usage(ROOT).free
    assert free > 700 * 1024**2, f'Need >700MiB at start: {free}'
    cmd = [str(app / '.venv/bin/python'), '-B', '-m', 'pytest', '-q', '-p', 'no:cacheprovider', '-rs',
           '-o', 'tmp_path_retention_policy=failed', '--basetemp=' + str(base)]
    with (OUT / f'full-{name}.log').open('x') as log:
        log.write('Complete suite; no selection, no deselection. Passed temp cleanup; failed evidence retained.\n')
        log.flush()
        proc = subprocess.Popen(cmd, cwd=app, stdout=log, stderr=subprocess.STDOUT,
                                env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
        min_free = free
        stopped = False
        while proc.poll() is None:
            remaining = shutil.disk_usage(ROOT).free
            min_free = min(min_free, remaining)
            if remaining < 350 * 1024**2:
                proc.terminate()
                stopped = True
                break
            time.sleep(2)
        rc = proc.wait()
        log.write(f'\nexit={rc} disk_stopped={stopped} min_free_bytes={min_free}\n')
    results.append(dict(app=name, exit=rc, disk_stopped=stopped, min_free_bytes=min_free, command=cmd))
    result_path.write_text(json.dumps(results, indent=2) + '\n')
    if rc == 0:
        shutil.rmtree(base)
    if stopped:
        break
assert hashes == {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
(OUT / 'full-source-sha256.json').write_text(json.dumps(hashes, indent=2) + '\n')
raise SystemExit(int(len(results) != 2 or any(r['exit'] for r in results)))
