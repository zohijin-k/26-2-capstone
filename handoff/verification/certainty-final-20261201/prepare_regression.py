"""Derive new rerun freezes without overwriting historical inputs or results."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import argparse

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[2]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--prefix', default='')
args = parser.parse_args()
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
prior = ROOT / 'handoff/verification/policy-final-20261201'
for name, source in [('prior14', prior / 'new-independent'), ('prior24', prior / 'regression-v3')]:
    dest = BASE / (args.prefix + name)
    dest.mkdir(exist_ok=False)
    shutil.copytree(source / 'inputs', dest / 'inputs')
    for file in ('gold.json', 'freeze.json', 'evaluate.py'):
        shutil.copyfile(source / file, dest / file)
    derivation = {'classification': 'Reused frozen regression; NOT a new independent cohort',
                  'source': str(source.relative_to(ROOT)),
                  'original_sha256': {str(p.relative_to(source)): sha(p) for p in source.rglob('*') if p.is_file()},
                  'inputs_and_gold_unchanged': True}
    if name == 'prior14':
        p = dest / 'freeze.json'
        freeze = json.loads(p.read_text())
        freeze['source_sha256'] = {n: sha(ROOT / n) for n in freeze['source_sha256']}
        freeze['derivation'] = derivation
        p.write_text(json.dumps(freeze, ensure_ascii=False, indent=2) + '\n')
    else:
        # The original input freeze also covers its generator, not just PDFs/gold.
        for name_in_freeze in json.loads((source / 'freeze.json').read_text())['sha256']:
            target = dest / name_in_freeze
            if not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source / name_in_freeze, target)
        shutil.copyfile(source / 'evaluator-freeze.json', dest / 'evaluator-freeze.json')
        freeze = json.loads((source / 'execution-freeze.json').read_text())
        freeze['target_head'] = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
        freeze['product_source_sha256'] = {n: sha(ROOT / n) for n in freeze['product_source_sha256']}
        freeze['derivation'] = derivation
        (dest / 'execution-freeze.json').write_text(json.dumps(freeze, ensure_ascii=False, indent=2) + '\n')
    (dest / 'DERIVATION.json').write_text(json.dumps(derivation, ensure_ascii=False, indent=2) + '\n')
print('PREPARED_NEW_OUTPUT_DIRECTORIES_ORIGINAL_EVIDENCE_UNCHANGED')
