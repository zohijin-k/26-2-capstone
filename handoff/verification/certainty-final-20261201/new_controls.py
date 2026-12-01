"""New synthetic address-history controls; distinct from prior14/prior24.

Generate and freeze BEFORE inference: new_controls.py generate
Then: new_controls.py evaluate --app youth|savings-officer
These are authored controls, not independent real-world accuracy samples.
"""
from pathlib import Path
from datetime import date
from dataclasses import asdict
import argparse
import hashlib
import json
import os
import sys

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[2]
DEST = BASE / 'new-controls'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
p = argparse.ArgumentParser(description=__doc__)
p.add_argument('mode', choices=('generate', 'evaluate'))
p.add_argument('--app', choices=('youth', 'savings-officer'))
args = p.parse_args()
if args.mode == 'generate':
    import pymupdf
    DEST.mkdir(exist_ok=False)
    rows = []
    cases = [
        ('c01-normal-text', 'history', False, '2026-11-14', ['NEEDS_REVIEW'], 'ELIGIBLE'),
        ('c02-normal-scan', 'history', True, '2026-11-14', ['NEEDS_REVIEW'], 'ELIGIBLE'),
        ('c03-explicit-absence', 'absent', False, '2026-11-14', ['FAIL'], 'INELIGIBLE'),
        ('c04-unobserved', 'unknown', False, '2026-11-14', ['NEEDS_REVIEW'], 'UNDETERMINED'),
        ('c05-unrelated-none', 'unrelated', False, '2026-11-14', ['NEEDS_REVIEW'], 'ELIGIBLE'),
        ('c06-unobserved-old-issue', 'unknown', False, '2024-01-01', ['FAIL'], 'INELIGIBLE'),
        ('c07-explicit-absence-scan', 'absent', True, '2026-11-14', ['FAIL', 'NEEDS_REVIEW'], 'INELIGIBLE'),
        ('c08-blank-scan', 'blank', True, '2026-11-14', ['NEEDS_REVIEW'], 'UNDETERMINED'),
    ]
    for ident, kind, scan, issue, allowed, reference in cases:
        path = DEST / (ident + '.pdf')
        with pymupdf.open() as doc:
            page = doc.new_page()
            if kind != 'blank':
                lines = ['주민등록표 ( 초 본 )', '성명 : 한가온', '생년월일 : 1998-06-15',
                         '신청인 : 한가온 (1998-06-15)', '발급일 : ' + issue]
                if kind in ('history', 'unrelated'):
                    lines += ['주소변동내역', '번호 주소 발생일 신고일 변동사유 세대주및관계',
                              '1 전북특별자치도 전주시 가상동 2020-01-01 2020-01-01 전입',
                              '2 전북특별자치도 전주시 합성동 2022-01-01 2022-01-01 전입', '이하 여백']
                    if kind == 'unrelated':
                        lines += ['병역사항 : 없음']
                elif kind == 'absent':
                    lines += ['주소변동내역 : 미포함']
                else:
                    lines += ['주소표 영역은 자동으로 확인할 수 없는 합성 문서입니다.'] * 3
                lines += ['이 증명서는 가상 시험 문서이며 실제 행정 서류가 아닙니다.'] * 5
                for i, line in enumerate(lines):
                    page.insert_text((36, 48 + i * 24), line, fontsize=10, fontname='korea')
            if scan:
                pix = page.get_pixmap(matrix=pymupdf.Matrix(3, 3))
                with pymupdf.open() as raster:
                    raster.new_page(width=page.rect.width, height=page.rect.height).insert_image(
                        page.rect, stream=pix.tobytes('png'))
                    raster.save(path, deflate=True)
            else:
                doc.save(path, deflate=True)
        rows.append(dict(id=ident, path=path.name, sha256=sha(path), reference=reference,
                         allowed_statuses=allowed, scan=scan))
    (DEST / 'gold.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2) + '\n')
    source = [ROOT / 'apps' / app / name for app in ('youth', 'savings-officer')
              for name in ('demo/backend/ocr/pdftext.py', 'demo/backend/ocr/localocr.py',
                           'demo/backend/rules/doc_check.py', 'demo/backend/upload_assessment.py')]
    freeze = {'kind': 'new authored synthetic controls; correlated normal text/scan',
              'gold_sha256': sha(DEST / 'gold.json'), 'runner_sha256': sha(Path(__file__)),
              'source_sha256': {str(f.relative_to(ROOT)): sha(f) for f in source}}
    (DEST / 'freeze.json').write_text(json.dumps(freeze, indent=2) + '\n')
else:
    assert args.app
    output = DEST / (args.app + '.json')
    assert not output.exists(), 'Never overwrite first inference'
    freeze = json.loads((DEST / 'freeze.json').read_text())
    assert sha(DEST / 'gold.json') == freeze['gold_sha256']
    assert sha(Path(__file__)) == freeze['runner_sha256']
    assert all(sha(ROOT / n) == h for n, h in freeze['source_sha256'].items())
    os.environ['ENGINE_V2_OCR'] = 'own'
    os.environ['JBAI_ALLOW_REAL_DOCS'] = 'false'
    os.environ.pop('JBAI_API_KEY', None)
    sys.path.insert(0, str(ROOT / 'apps' / args.app))
    from demo.backend.ocr import read_document
    from demo.backend.ocr.fixture import fixture_ocr_enabled
    from demo.backend.rules.identity import Identity
    from demo.backend.rules.programs import PROGRAMS
    from demo.backend.rules.required_docs import _resident_abstract
    from demo.backend.upload_assessment import assess_upload
    from engine_v2.pipeline.ocr import own
    assert not fixture_ocr_enabled()
    calls = []
    original = own.recognize
    def recognize(*a, **kw):
        calls.append(True)
        return original(*a, **kw)
    own.recognize = recognize
    program = 'job_package' if args.app == 'youth' else 'double_savings'
    req = _resident_abstract(PROGRAMS[program])
    rows = []
    for gold in json.loads((DEST / 'gold.json').read_text()):
        path = DEST / gold['path']
        assert sha(path) == gold['sha256']
        before = len(calls)
        ocr, result = assess_upload(path, req, identity=Identity('한가온', date(1998, 6, 15)), reader=read_document)
        row = {**gold, 'app': args.app, 'status': result.status, 'ocr': asdict(ocr),
               'findings': [asdict(f) for f in result.findings], 'onnx_calls': len(calls) - before,
               'allowed': result.status in gold['allowed_statuses']}
        rows.append(row)
        output.write_text(json.dumps(rows, ensure_ascii=False, indent=2, default=str) + '\n')
        print(gold['id'], result.status, ocr.tier, ocr.engine, row['onnx_calls'], row['allowed'], flush=True)
    assert all(r['allowed'] for r in rows)
    assert rows[1]['onnx_calls'] > 0 and rows[1]['ocr']['engine'] == 'own'
