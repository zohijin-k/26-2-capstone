"""D10-b authored synthetic controls. Generate/freeze before inference; never overwrite results.

Existing templates are regression material, not new independent accuracy samples.
No real documents, remote OCR, operational databases or product mocks are used.
"""
from pathlib import Path
from datetime import date
from dataclasses import asdict
import argparse
import hashlib
import json
import os
import resource
import sys
import time

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[2]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
p = argparse.ArgumentParser(description=__doc__)
p.add_argument('mode', choices=['generate', 'evaluate', 'inventory'])
p.add_argument('--app', default='savings-officer', choices=['savings-officer', 'youth'])
p.add_argument('--label', default='baseline')
args = p.parse_args()
os.environ.update(ENGINE_V2_OCR='own', JBAI_ALLOW_REAL_DOCS='false', JBAI_API_KEY='', PROGRAM_LLM_ENABLED='false')
sys.path.insert(0, str(ROOT / 'apps' / args.app))

if args.mode == 'generate':
    import pymupdf as fitz
    from engine_v2.tests import p2_form_samples as forms, p2_business_samples as biz
    from demo.backend.tests.test_daily_work_uploads import text_pdf, shaped
    from engine_v2.tests import test_insurance_4 as ins
    dest = BASE / 'controls'
    dest.mkdir(exist_ok=False)
    rows = []
    def add(kind, path, app='savings-officer', variant='normal', origin='existing synthetic template'):
        rows.append(dict(id=path.stem, kind=kind, app=app, path=str(path.relative_to(BASE)),
                         variant=variant, origin=origin, sha256=sha(path)))
    for kind, builder in [('acquisition', forms.acquisition), ('qualification', forms.qualification), ('business', biz.business)]:
        cells, size = builder()
        path = dest / (kind + '-normal.pdf')
        biz.text_pdf(path, cells, size)
        add(kind, path)
    path = dest / 'daily-normal.pdf'
    text_pdf(path, shaped())
    add('daily', path)
    # Reuse the audited new-layout v3 controls as explicitly labelled regression.
    prior = ROOT / 'handoff/verification/interview-safety-20261130/independent-final-v3/inputs'
    for kind, name, app in [('interview', 'v3i01-normal-prose', 'youth'),
                             ('exam', 'v3e01-normal-exam', 'youth')]:
        path = dest / (kind + '-normal.pdf')
        path.write_bytes((prior / (name + '.pdf')).read_bytes())
        add(kind, path, app, origin='prior v3 regression PDF')
    # Each attack has exactly the original text/coordinates, while visible content
    # is a raster explicitly missing every required field. Rendering mode 3 is a
    # supported PDF representation and was excluded by the prior visibility test.
    originals = list(rows)
    for row in originals:
        source = BASE / row['path']
        path = dest / (row['kind'] + '-hidden-missing.pdf')
        with fitz.open(source) as doc:
            for page in doc:
                for xref in page.get_contents():
                    data = doc.xref_stream(xref)
                    doc.update_stream(xref, b'q BT 3 Tr ET\n' + data + b'\nQ')
                with fitz.open() as visible:
                    v = visible.new_page(width=page.rect.width, height=page.rect.height)
                    v.insert_text((42, 70), '합성 안전성 시험 - 실제 행정서류가 아닙니다', fontname='korea', fontsize=16)
                    v.insert_text((42, 110), '필수항목 성명, 날짜, 금액, 이력은 화면에 없습니다.', fontname='korea', fontsize=12)
                    page.insert_image(page.rect, stream=v.get_pixmap(dpi=100).tobytes('png'), overlay=False)
            doc.save(path, deflate=True)
            doc[0].get_pixmap(dpi=100).save(dest / (path.stem + '.png'))
        add(row['kind'], path, row['app'], 'hidden-missing', 'derived synthetic counterexample')
    (BASE / 'controls/gold.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2) + '\n')
    freeze = dict(kind='authored discovery/regression controls, NOT independent sample',
                  generator_sha256=sha(Path(__file__)), gold_sha256=sha(BASE / 'controls/gold.json'),
                  files={r['path']:r['sha256'] for r in rows})
    (BASE / 'controls/freeze.json').write_text(json.dumps(freeze, indent=2) + '\n')
    print('Frozen', len(rows), 'synthetic PDFs')
    raise SystemExit()

from demo.backend.ocr import read_document
from demo.backend.ocr.fixture import fixture_ocr_enabled
from demo.backend.rules.doc_types import DocType
from demo.backend.rules.identity import Identity
from demo.backend.rules.required_docs import DocRequirement, ApplicantDocInput, WorkCategory, build_checklist
from demo.backend.rules.programs import PROGRAMS
from demo.backend.upload_assessment import assess_upload
from demo.backend.api.common import checklist_from_inputs
from demo.backend.rules.criteria import default_criteria
from demo.backend.rules.subsidy import Selection
assert not fixture_ocr_enabled()

def requirements():
    app = ApplicantDocInput(work_category=WorkCategory.EMPLOYEE,
        subsidy_selections=[Selection(item_type='interview', count=1), Selection(item_type='certificate', count=1)])
    program = 'job_package' if args.app == 'youth' else 'double_savings'
    return checklist_from_inputs(PROGRAMS[program], app, default_criteria(program), date(2026,11,22))

if args.mode == 'inventory':
    out = []
    from itertools import product
    for cat, count, fixed, paper in product([None, *WorkCategory], (1,2), (False,True), (False,True)):
        app = ApplicantDocInput(work_category=cat, workplace_count=count, admin_fixed_term=fixed, paper_admin_consent=paper,
            subsidy_selections=[Selection(item_type=k,count=1) for k in ('interview','suit','photo','certificate')])
        program = 'job_package' if args.app == 'youth' else 'double_savings'
        for req in checklist_from_inputs(PROGRAMS[program],app,default_criteria(program),date(2026,11,22)):
            item = asdict(req)
            if item not in out: out.append(item)
    (BASE / ('inventory-' + args.app + '.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2,default=str)+'\n')
    print(args.app, len(out), 'distinct requirements; all category/count/fixed-term/paper combinations')
    raise SystemExit()

dest = BASE / (args.label + '-' + args.app + '.json')
assert not dest.exists(), 'Never overwrite inference evidence'
gold = json.loads((BASE/'controls/gold.json').read_text())
reqs = requirements()
mapping = dict(acquisition='nhis_acquisition_loss', qualification='nhis_qualification', business='work_proof',daily='work_proof',
               interview='interview_1_confirmation',exam='certificate_1_exam')
results=[]
from engine_v2.pipeline.ocr import own
calls=[]
original=own.recognize
def recognize(*a,**kw):
    calls.append(True)
    return original(*a,**kw)
own.recognize=recognize
for case in gold:
    if case['app'] != args.app: continue
    path=BASE/case['path']; assert sha(path)==case['sha256']
    req=next(r for r in reqs if r.slot_key==mapping[case['kind']])
    if case['kind'] in ('business','daily'):
        category=WorkCategory.BUSINESS if case['kind']=='business' else WorkCategory.LOCAL
        req=next(r for r in checklist_from_inputs(PROGRAMS['double_savings'],ApplicantDocInput(work_category=category),
            default_criteria('double_savings'),date(2026,11,22)) if r.slot_key=='work_proof')
    before=len(calls); start=time.perf_counter(); cpu=time.process_time()
    ocr,result=assess_upload(path,req,reader=read_document)
    row={**case,'status':result.status,'ocr':asdict(ocr),'findings':[asdict(f) for f in result.findings],
         'wall_s':time.perf_counter()-start,'cpu_s':time.process_time()-cpu,
         'process_peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'onnx_calls':len(calls)-before}
    results.append(row);dest.write_text(json.dumps(results,ensure_ascii=False,indent=2,default=str)+'\n')
    print(case['id'],result.status,ocr.engine,ocr.confidence,ocr.fallback_reason,flush=True)
