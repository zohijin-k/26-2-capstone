"""Run one repository's real OCR path (PP-OCRv5 ONNX 'own') on a corpus and dump comparable JSONL.

usage: run_common_ocr.py REPO_ROOT PROGRAM(double_savings|job_package) OUT.jsonl MANIFEST.json [MANIFEST.json ...]

Per document:
  pre      engine_v2 preprocess pages (source, dpi, pixel size, OCR-input PNG sha256, shared-image marks)
  calls    every own recognize call in call order: input sha256 + boxes/text/line confidence (rounded)
  read     demo.backend.ocr.read_document(..., RESIDENT_ABSTRACT): tier, engine, classification input,
           fields, confidence, fallback reason
  verdict  upload_assessment.assess_upload on that business's real 초본 slot (business Document AI)
  sec      wall time of read_document
The recognizer wrapper sets __wrapped__ so the production concurrent page path stays active.
Synthetic documents only; JBAI and the fixture tier stay off.
"""
import copy
import hashlib
import json
import os
import sys
import threading
import time
from datetime import date
from pathlib import Path

repo, program_code, out = Path(sys.argv[1]).resolve(), sys.argv[2], Path(sys.argv[3])
os.chdir(repo)
sys.path.insert(0, str(repo))
os.environ['ENGINE_V2_OCR'] = 'own'
os.environ['JBAI_ALLOW_REAL_DOCS'] = 'false'
os.environ.pop('DEMO_FIXTURE_OCR', None)

from engine_v2.pipeline import ocr as v2ocr  # noqa: E402
from engine_v2.pipeline.preprocess import preprocess  # noqa: E402
from engine_v2.tools.fetch_own_models import ASSETS, MODEL_DIR, digest  # noqa: E402
from demo.backend.engine_adapter import apply_runtime_overrides  # noqa: E402
from demo.backend.ocr import CHAIN, read_document  # noqa: E402
from demo.backend.rules.doc_types import DocType  # noqa: E402
from demo.backend.rules.identity import Identity  # noqa: E402
from demo.backend.rules.programs import PROGRAMS  # noqa: E402
from demo.backend.rules.required_docs import ApplicantDocInput, WorkCategory, build_checklist, find_slot  # noqa: E402
from demo.backend.upload_assessment import assess_upload  # noqa: E402

apply_runtime_overrides()
assert not any(type(a).__name__ == 'FixtureOcr' and getattr(a, 'enabled', lambda: False)() for a in CHAIN)

calls, lock = [], threading.Lock()
original = v2ocr.ENGINES['own']


def capture(png, size):
    t0 = time.perf_counter()
    words = original(png, size)
    with lock:
        calls.append({'sha': hashlib.sha256(png).hexdigest()[:16], 'size': list(size),
                      'ms': round((time.perf_counter() - t0) * 1000, 1),
                      'words': [[w.text, round(float(w.confidence), 5), *[round(float(v), 2) for v in w.bbox_px]]
                                for w in words]})
    return words


capture.__wrapped__ = original
v2ocr.ENGINES['own'] = capture

checklist = build_checklist(PROGRAMS[program_code], ApplicantDocInput(work_category=WorkCategory.EMPLOYEE))
slot = find_slot(checklist, 'resident_abstract')
own_mod = sys.modules.get('engine_v2.pipeline.ocr.own')
meta = {'meta': True, 'repo': str(repo), 'program': program_code,
        'models': {name: digest(MODEL_DIR / name) for name in ASSETS},
        'models_pinned': {name: sha for name, (_, sha) in ASSETS.items()},
        'env_threads': {k: os.environ.get(k) for k in ('OWN_OCR_INTRA_THREADS', 'OWN_OCR_PAGE_WORKERS')},
        'cpu': os.cpu_count()}

docs = []
for manifest in sys.argv[4:]:
    base = Path(manifest).parent
    for name, spec in json.load(open(manifest)).items():
        spec = spec if isinstance(spec, dict) else {'expect': spec}
        docs.append((base / name, spec))

with out.open('w') as stream:
    stream.write(json.dumps(meta, ensure_ascii=False) + '\n')
    for path, spec in docs:
        row = {'doc': path.name, 'expect': spec['expect']}
        try:
            row['pre'] = [{'page': p.page, 'source': p.source.value, 'dpi': round(p.dpi, 1) if getattr(p, 'dpi', None) else None,
                           'px': list(p.pixel_size) if p.pixel_size else None,
                           'sha': hashlib.sha256(p.png).hexdigest()[:16] if p.png else None,
                           'xref': getattr(p, 'image_xref', 'n/a') is not None if hasattr(p, 'image_xref') else 'n/a',
                           'shared_digest': bool(getattr(p, 'render_digest', None))} for p in preprocess(path)]
        except Exception as exc:  # noqa: BLE001
            row['pre_error'] = type(exc).__name__
        calls.clear()
        t0 = time.perf_counter()
        try:
            doc_slot = find_slot(checklist, spec.get('slot', 'resident_abstract'))
            ocr = read_document(str(path), doc_slot.doc_type)
        except Exception as exc:  # noqa: BLE001
            row['read_error'] = type(exc).__name__
            ocr = None
        row['sec'] = round(time.perf_counter() - t0, 3)
        row['calls'] = list(calls)
        if ocr is not None:
            row['read'] = {'tier': ocr.tier, 'engine': ocr.engine, 'detected': str(ocr.detected_doc_type) if ocr.detected_doc_type else None,
                           'cls_conf': ocr.classification_confidence, 'cls_evidence': ocr.classification_evidence,
                           'confidence': ocr.confidence, 'fallback': ocr.fallback_reason, 'pages': ocr.page_count,
                           'quality': ocr.image_quality, 'encrypted': ocr.is_encrypted, 'fields': dict(ocr.fields)}
            identity = Identity(spec.get('name', '가상인'), date.fromisoformat(spec.get('birth', '1999-01-01')))
            try:
                _, check = assess_upload(path, doc_slot, identity=identity, checklist=checklist,
                                         reader=lambda _p, _e, o=copy.deepcopy(ocr): o)
                row['verdict'] = {'status': check.status,
                                  'findings': sorted({(f.code, f.severity) for f in check.findings})}
            except Exception as exc:  # noqa: BLE001
                row['verdict_error'] = type(exc).__name__
        stream.write(json.dumps(row, ensure_ascii=False) + '\n')
        stream.flush()
        print(path.name, row.get('read', {}).get('tier'), row.get('verdict', {}).get('status'), row['sec'], flush=True)
