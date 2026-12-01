"""UI support fixtures plus one ACTUALLY READ n08 resident original.

The four support rows use the official synthetic seed tool's FixtureOcr context.
They are not OCR performance samples. The unknown n08 filename is outside the
fixture registry, so its bytes traverse the real production reading chain.
This helper only runs on this audit clone's new synthetic DB before any server.
"""
from pathlib import Path
import json
import os

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[2]
OUT = Path(os.environ.get('ONIT_AUDIT_OUTPUT', str(BASE))).resolve()
OUT.mkdir(parents=True, exist_ok=True)
assert not (OUT / 'savings-mixed-seed.json').exists(), 'Never overwrite earlier evidence'
os.environ['ENGINE_V2_OCR'] = 'own'
os.environ['JBAI_ALLOW_REAL_DOCS'] = 'false'
from demo.backend import models
from demo.backend.tools import seed_officer_demo as seed

assert not models.DB_PATH.exists(), 'Only a new synthetic audit DB is permitted'
models.init_db()
database, storage = seed._guard()
samples = seed._samples()
path = ROOT / 'handoff/verification/policy-final-20261201/new-independent/inputs/n08-resident-unconfirmed.pdf'
seed.REVIEW_SAMPLE = path.name
samples[path.name] = path.read_bytes()
# The fixed support seed declares 2026-03-05 for every upload. n08 explicitly
# says 2026-11-14; match that request input for this single real-reading row.
# The first mismatched-date attempt remains separate evidence, not weakened.
from demo.backend.api import documents
original_upload = documents.upload_document
async def upload_with_resident_date(*args, **kwargs):
    if len(args) >= 4 and args[2] == 'resident_abstract':
        args = (*args[:3], '2026-11-14', *args[4:])
    return await original_upload(*args, **kwargs)
documents.upload_document = upload_with_resident_date
aid = seed._create('needs-review', samples, storage, [])
from sqlmodel import select
with models.get_session() as session:
    rows = session.exec(select(models.Document).where(models.Document.application_id == aid)).all()
    resident = next(r for r in rows if r.slot_key == 'resident_abstract')
    assert resident.stage1_status == 'NEEDS_REVIEW'
    assert resident.ocr_json['tier'] == 'pdftext'
    assert resident.ocr_json['fields']['주소변동내역'] == '불확실'
    assert resident.ocr_json['fields']['주소이력불확실사유'] == 'HISTORY_NOT_OBSERVED'
    assert (ROOT / 'apps/savings-officer/demo' / resident.file_path).read_bytes() == path.read_bytes()
    result = {'application_id': aid, 'document_id': resident.id,
              'scope': 'One real resident reading, four fixture support rows; not five OCR samples',
              'resident_raw': resident.ocr_json, 'resident_findings': resident.findings_json}
(OUT / 'savings-mixed-seed.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print('MIXED_SAVINGS_UI_ACTOR_CREATED', aid)
