import json
from datetime import date
from demo.backend.ocr.base import OcrResult
from demo.backend.ocr.pdftext import has_address_history
from demo.backend.rules.doc_check import check_document
from demo.backend.rules.doc_types import DocType
from demo.backend.rules.programs import PROGRAMS, JOB_PACKAGE
from demo.backend.rules.required_docs import _resident_abstract
req=_resident_abstract(PROGRAMS[JOB_PACKAGE])
rows=[]
for confidence in [1.0, .4]:
 for val in ['미포함','없음','포함','불확실',None]:
  fields={'성명':'검증가상','생년월일':'1998-02-16','발급일':'2026-11-14'}
  if val is not None: fields['주소변동내역']=val
  ocr=OcrResult(DocType.RESIDENT_ABSTRACT,confidence,fields=fields,issue_date=date(2026,11,14),tier='localocr',engine='pdftext',classification_confidence=1)
  result=check_document(req,ocr)
  rows.append({'confidence':confidence,'history':val,'status':result.status,'findings':[{'code':f.code,'severity':f.severity} for f in result.findings]})
print(json.dumps({'kind':'controlled rule reproduction, not OCR performance','app':'youth','policy_notes':req.notes,'cases':rows,'has_address_history_without_evidence':has_address_history('주민등록표 초본 성명 검증가상')},ensure_ascii=False,indent=2))
