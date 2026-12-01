import sys,json
from datetime import date
from dataclasses import replace
from pathlib import Path
sys.path.insert(0,'apps/youth')
from engine_v2.tests.test_interview_confirmation import page,wd
from engine_v2.extractors.exam_docs import extract as exam
from demo.backend.ocr.localocr import _from_job_doc
from demo.backend.rules.doc_check import check_document,to_engine_spec
from demo.backend.rules.required_docs import DocRequirement
from demo.backend.rules.doc_types import DocType
from demo.backend.rules.identity import Identity
from demo.backend.tests.test_interview_required_evidence import pdf,BASE
from demo.backend.tests.test_document_date_parity import requirement,fact
from demo.backend.ocr import read_document
from demo.backend.engine_adapter import to_engine_documents,engine_check_single_document
import pymupdf
root=Path('.run/independent-code-review');results=[]
req=DocRequirement('certificate_1_exam',DocType.EXAM_CONFIRMATION,'응시확인서',required_fields=['응시일'],min_issue_date=date(2026,1,1))
for variant,index in [('event_low',4),('issue_low',5),('normal',None),('unrelated_note_low',None)]:
 words=[wd(10,10,'응시확인서',40),wd(10,20,'성명 김가상',40),wd(10,30,'생년월일 1999-01-01',40),wd(10,40,'시험명 합성시험',40),wd(10,50,'응시일자 2026-10-01',40),wd(10,60,'발급일자 2026-11-22',40)]
 if index is not None:words[index]=replace(words[index],confidence=.1)
 if variant=='unrelated_note_low':words.append(replace(wd(10,90,'합성 안내문',40),confidence=.1))
 pages=[page(words)];ex=exam(pages,today=date(2026,11,30));ocr=_from_job_doc(ex,pages)
 result=check_document(req,ocr,None,'pdf',Identity('김가상',date(1999,1,1)))
 expected='NEEDS_REVIEW' if index is not None else 'PASS'
 results.append({'case':variant,'source':'controlled recognition','confidence':ocr.confidence,'status':result.status,'expected':expected,'ok':result.status==expected})
for marker,attachment,expected in [(None,False,'PASS'),('1 / 1',False,'PASS'),('1 / 3',True,'NEEDS_REVIEW'),('1 / 2',False,'NEEDS_REVIEW'),('1 / 2',True,'PASS')]:
 p=root/('recheck-page-'+str(len(results))+'.pdf');pdf(p,BASE+['면접일 2026-11-01','참고 비율 1 / 2'])
 with pymupdf.open(p) as d:
  if marker:d[0].insert_text((510,40),marker,fontsize=12)
  if attachment:
   pt=d.new_page();w=pymupdf.TextWriter(pt.rect);font=pymupdf.Font('cjk');w.append((60,100),'합성 첨부 메모입니다. 별도의 원본 페이지 내용입니다. 이 문자열은 다른 날짜나 신원 필드를 제시하지 않습니다.',font=font,fontsize=11);w.write_text(pt)
   if expected=='PASS':pt.insert_text((510,40),'2 / 2',fontsize=12)
  d.saveIncr()
 ocr=read_document(str(p),DocType.INTERVIEW_CONFIRMATION);result=check_document(requirement(),ocr)
 converted=to_engine_documents([fact(requirement(),ocr,status='PASS')],[requirement()])[0]
 results.append({'case':'page '+str(marker)+' attachment='+str(attachment),'source':'actual PDF','status':result.status,'expected':expected,'reuse_review':converted.required_evidence_review,'ok':result.status==expected and converted.required_evidence_review==(expected=='NEEDS_REVIEW')})
for event,extra,expected in [('면접일 2026-11-01','참고: 면접일은 실제 참석한 날을 적습니다.','PASS'),('면접일 2026-11-01','면접일자 2026-11-02','NEEDS_REVIEW'),('면접일 2026-11-01','면접일자 2026-11-01','PASS'),('면접일 2026-02-30','','NEEDS_REVIEW'),(None,'','NEEDS_REVIEW')]:
 p=root/('recheck-date-'+str(len(results))+'.pdf');pdf(p,BASE+([event] if event else [])+([extra] if extra else []))
 ocr=read_document(str(p),DocType.INTERVIEW_CONFIRMATION);result=check_document(requirement(),ocr)
 results.append({'case':str(event)+' '+extra,'source':'actual PDF','status':result.status,'expected':expected,'ok':result.status==expected})
# Certain independent issue-date failure must survive historical PASS evidence review.
from demo.backend.ocr.base import OcrResult
ocr=OcrResult(DocType.INTERVIEW_CONFIRMATION,.95,fields={'성명':'합성가상','회사명':'온잇합성','발급일':'2025-01-01'},tier='localocr',engine='pdftext')
converted=to_engine_documents([fact(requirement(),ocr,status='PASS')],[requirement()])[0]
codes={f.code.value for f in engine_check_single_document(converted,to_engine_spec(requirement()))}
results.append({'case':'legacy PASS missing interview plus old issue','codes':sorted(codes),'review_flag':converted.required_evidence_review,'confidence':converted.ocr_confidence,'ok':converted.required_evidence_review and converted.ocr_confidence==.95 and 'DOCUMENT_ISSUED_TOO_EARLY' in codes})
out={'reviewed_head':'5c3a15b9f0f1105d6cf58e76758aa086ec8c4afb','checks':results,'passed':sum(r['ok'] for r in results),'total':len(results)}
(root/'recheck-5c3a15b.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False));assert all(r['ok'] for r in results)
