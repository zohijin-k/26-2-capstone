"""Full pytest with per-passed-test cleanup; do not accumulate >12GB tmp files."""
from pathlib import Path
import os,subprocess,shutil,time,json
ROOT=Path(__file__).resolve().parents[3]
import argparse
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
OUT=args.output.resolve();OUT.mkdir(parents=True,exist_ok=False)
results=[]
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
# Runtime source equivalence to independently reviewed product; tests/docs can differ.
runtime_paths=[name for name in subprocess.check_output(['git','ls-files','apps'],cwd=ROOT,text=True).splitlines()
               if name.endswith(('.py','.ts','.tsx','.json')) and not any(part in name.split('/') for part in ('tests','.trellis','.github','docs'))]
import hashlib
before={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in runtime_paths}
for name in ('savings-officer','youth'):
    app=ROOT/'apps'/name
    base=OUT/'temporary'/name
    assert not base.exists(), 'Do not overwrite a previous run'
    base.mkdir(parents=True)
    free=shutil.disk_usage(ROOT).free
    assert free>6*1024**3,'At least 6GB free required with immediate passed-test cleanup'
    command=[str(app/'.venv/bin/python'),'-m','pytest','-q','-p','no:cacheprovider','-rs',
             '-o','tmp_path_retention_policy=failed','--basetemp='+str(base)]
    with (OUT/f'full-{name}.log').open('x') as log:
        log.write('HEAD='+head+'\n')
        log.write('Full suite, no selection. Existing locked dependencies reused. Passed tmp_path files removed by pytest; failures retained until run end.\n');log.flush()
        process=subprocess.Popen(command,cwd=app,stdout=log,stderr=subprocess.STDOUT,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
        stopped=False
        while process.poll() is None:
            if shutil.disk_usage(ROOT).free<6*1024**3:
                process.terminate();stopped=True;break
            time.sleep(5)
        rc=process.wait()
        log.write(f'\nexit={rc} disk_stopped={stopped} free_bytes={shutil.disk_usage(ROOT).free}\n')
    results.append(dict(app=name,head=head,exit=rc,disk_stopped=stopped,command=command))
    # Own newly-created basetemp only; never remove old evidence or other tests.
    if rc == 0 and not stopped:
        shutil.rmtree(base)  # Failed/stopped temporary evidence stays under the new output directory.
assert before=={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in runtime_paths}, 'Runtime code changed during full suite'
(OUT/'full-runtime-sha256.json').write_text(json.dumps(before,indent=2)+'\n')
(OUT/'full-results.json').write_text(json.dumps(results,indent=2)+'\n')
raise SystemExit(any(row['exit'] or row['disk_stopped'] for row in results))
