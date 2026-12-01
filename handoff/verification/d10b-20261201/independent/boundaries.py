"""Independent code-contract review; synthetic metadata, not accuracy samples."""
from pathlib import Path
from datetime import date
import argparse,json,sys,hashlib
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[3]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--app',required=True,choices=['youth','savings-officer'])
p.add_argument('--label',required=True)
args=p.parse_args()
dest=BASE/(args.label+'-boundaries-'+args.app+'.json');assert not dest.exists()
sys.path.insert(0,str(ROOT/'apps'/args.app))
from engine_v2.pipeline.text_layer_trust import source_reason,needs_text_review
from demo.backend.rules.ocr_trust import unverified_ocr
from demo.backend.rules.required_docs import DocRequirement
from demo.backend.rules.doc_types import DocType
from demo.backend.engine_adapter import to_engine_documents,electronic_consent_row,engine_check_single_document
from demo.backend.rules.doc_check import to_engine_spec
cases=[]
for tier,engine,reason,fmt,wanted in [
    ('fixture','fixture','','pdf',False),
    ('localocr','own','PDF_RASTER_ONLY','pdf',False),
    ('localocr','own','PDF_RASTER_ONLY','PDF',False),
    ('localocr','own','NOT_PDF_RASTER_ONLY','pdf',True),
    ('localocr','own','','png',False),
    ('localocr','own','','pdf',True),
    ('localocr','','','pdf',True),
    ('localocr','pdftext','PDF_RASTER_ONLY','pdf',True),
    ('pdftext','own','PDF_RASTER_ONLY','pdf',True),
    ('localocr','own','PDF_TEXT_UNVERIFIED:UNCHECKED','pdf',True),
]:
    source=source_reason(str(DocType.EXAM_CONFIRMATION),tier,engine,reason,fmt)
    unverified=unverified_ocr(.95,source)
    assert unverified==wanted,(tier,engine,reason,fmt,source)
    cases.append(dict(tier=tier,engine=engine,reason=reason,file_format=fmt,projected=source,unverified=unverified))
req=DocRequirement('certificate_1_exam',DocType.EXAM_CONFIRMATION,'독립 메타데이터 검토',required_fields=['응시일'])
row={'doc_type':str(DocType.EXAM_CONFIRMATION),'slot_key':req.slot_key,'file_format':'pdf',
     'confidence':.95,'image_quality':1,'fields':{'성명':'차윤별','응시일':'2026-10-21','발급일':'2026-10-23'},
     'status':'PASS','ocr_tier':'localocr','ocr_engine':'own'}
assert to_engine_documents([row],[req])[0].required_evidence_review
consent=DocRequirement('admin_info_consent',DocType.ADMIN_INFO_CONSENT,'전자서명',upload=False,
                      requires_signature=True,check_declared_date=False)
generated=electronic_consent_row(date(2026,10,23),None)
converted=to_engine_documents([generated],[consent])[0]
assert not converted.required_evidence_review
assert not engine_check_single_document(converted,to_engine_spec(consent))
# The actual historical resident hold stays separate from the new text marker.
assert not needs_text_review(str(DocType.RESIDENT_ABSTRACT),'localocr','pdftext','PDF_TEXT_UNVERIFIED','pdf')
dest.write_text(json.dumps({'kind':'metadata contract checks; not independent PDF sample',
    'cases':cases,'direct_legacy_own_row_held':True,'actual_electronic_consent_path_unchanged':True,
    'resident_hold_separate':True,'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
    ensure_ascii=False,indent=2)+'\n')
print('INDEPENDENT_BOUNDARIES_OK',args.app,len(cases))
