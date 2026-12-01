"""New, final-head synthetic set. No earlier generator or template is imported.

Authored from evidence semantics and documented form contracts. The author knows
the historical defects; this is not representative or human-blinded sampling.
"""
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter
import io
import json
import hashlib
import subprocess
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
import fitz
from PIL import Image

HERE=Path(__file__).resolve().parent
INPUTS=HERE/'inputs'
INPUTS.mkdir(exist_ok=True)
pdfmetrics.registerFont(TTFont('FinalKorean','/System/Library/Fonts/Supplemental/AppleMyungjo.ttf'))
OWNER='정하늘'
BIRTH='1996-06-23'
BUSINESS='푸른길문화연구원'
GOLD=[]


def draw_page(pdf,title,rows,*,folio='1 / 1',grey_birth=False):
    pdf.setFont('FinalKorean',10)
    pdf.drawRightString(596,872,folio)
    pdf.setFont('FinalKorean',23)
    pdf.drawString(47,821,title)
    pdf.setFont('FinalKorean',10)
    pdf.drawString(47,791,'독립 합성 검증용으로 작성한 가상 내용입니다.')
    pdf.setStrokeColorRGB(.45,.5,.55)
    pdf.line(47,776,594,776)
    for i,row in enumerate(rows):
        pdf.setFillColorRGB(.62,.62,.62) if grey_birth and row.startswith('생년월일') else pdf.setFillColorRGB(0,0,0)
        pdf.setFont('FinalKorean',10 if grey_birth and row.startswith('생년월일') else 13)
        pdf.drawString(64,738-32*i,row)
    pdf.setFillColorRGB(0,0,0)
    pdf.setFont('FinalKorean',9)
    pdf.drawString(47,45,'ON:IT / 별도 검증자 최종 표본 / 실제 기관 발급물 아님')


def narrative_pdf(title,rows,*,folio='1 / 1',attachment=False,scan=False,grey_birth=False):
    stream=io.BytesIO()
    pdf=canvas.Canvas(stream,pagesize=(640,900),invariant=True)
    draw_page(pdf,title,rows,folio=folio,grey_birth=grey_birth)
    if attachment:
        pdf.showPage()
        draw_page(pdf,'첨부 메모',['이 쪽은 가상의 설명 메모입니다.','면접 현황을 추가로 증명하는 내용은 없습니다.'],folio='')
    pdf.save()
    data=stream.getvalue()
    if scan:
        doc=fitz.open(stream=data,filetype='pdf')
        out=io.BytesIO(); target=canvas.Canvas(out,pagesize=(640,900),invariant=True)
        for page in doc:
            pix=page.get_pixmap(matrix=fitz.Matrix(2.65,2.65))
            im=Image.frombytes('RGB',[pix.width,pix.height],pix.samples)
            target.drawImage(ImageReader(im),0,0,width=640,height=900)
            target.showPage()
        target.save();data=out.getvalue()
    return data


def save(cid,data,*,app='youth',kind='interview',reference='UNDETERMINED',
         allowed=('NEEDS_REVIEW',),fields=None,absent=(),must_not_confirm=(),reason='',variant='text'):
    path=INPUTS/f'{cid}.pdf';path.write_bytes(data)
    GOLD.append(dict(id=cid,path=f'inputs/{cid}.pdf',app=app,kind=kind,reference=reference,
        allowed_statuses=list(allowed),fields=fields or {},absent=list(absent),
        must_not_confirm=list(must_not_confirm),reason=reason,variant=variant,
        sha256=hashlib.sha256(data).hexdigest()))


def interview_rows(*,event='2026.10.14',issue='2026.10.21',name=OWNER,extra=()):
    return [f'면접자 성명 : {name}',f'생년월일 : {BIRTH}',f'기업명 : {BUSINESS}',
        *([f'면접일시 : {event}'] if event is not None else []),
        *([f'발급일자 : {issue}'] if issue is not None else []),
        '면접장소 : 군산시 연구원 소회의실',*extra,
        '위 사람이 면접에 참석하였음을 확인합니다.','2026.10.20']


normal={'성명':OWNER,'생년월일':BIRTH,'회사명':BUSINESS,'면접일':'2026-10-14',
        '발급일':'2026-10-21','확인일':'2026-10-20'}
save('f01-interview-prose',narrative_pdf('면접사실확인서',interview_rows(extra=[
    '안내: 면접일은 실제 참석한 날을 뜻합니다.'])),reference='ELIGIBLE',allowed=('PASS','NEEDS_REVIEW'),fields=normal,
    reason='정상 설명문이 추가 날짜 셀로 오인되어 판정을 바꾸지 않아야 함')
save('f02-interview-scan',narrative_pdf('면접참석확인서',interview_rows(),scan=True),reference='ELIGIBLE',
    allowed=('PASS','NEEDS_REVIEW'),fields=normal,reason='새 서체의 정상 scan 대조',variant='scan')
save('f03-consistent-date-alias',narrative_pdf('면접확인서',interview_rows(extra=[
    '면접일자 : 2026.10.14','문의: 발급일은 회사의 문서 작성일입니다.'])),reference='ELIGIBLE',
    allowed=('PASS','NEEDS_REVIEW'),fields=normal,reason='동일한 날짜 반복과 날짜 의미를 설명하는 정상 문장')
save('f04-source-grey-birth-scan',narrative_pdf('면접확인서',interview_rows(),scan=True,grey_birth=True),
    reference='ELIGIBLE',allowed=('PASS','NEEDS_REVIEW'),fields=normal,variant='scan',
    reason='생년월일 원문은 일치하나 대비가 낮음; OCR 오독으로 정상 문서를 FAIL하지 않도록 확인')
save('f05-event-not-given',narrative_pdf('면접확인서',interview_rows(event=None,extra=[
    '접수일 : 2026.10.10','대여일 : 2026.10.13'])),fields={k:v for k,v in normal.items() if k!='면접일'},
    absent=['면접일'],reason='접수/대여/확인/발급일이 있어도 면접일의 근거가 될 수 없음')
save('f06-valid-plus-damaged-candidate',narrative_pdf('면접참석확인서',interview_rows(
    event='2026.10.14 / 2026.1?.15')),fields={k:v for k,v in normal.items() if k!='면접일'},
    must_not_confirm=['면접일'],reason='한 정상 날짜와 한 판독 불가능한 날짜 후보 중 정상 부분만 채택 금지')
save('f07-two-day-range',narrative_pdf('면접사실확인서',interview_rows(event='2026.10.14 ~ 2026.10.15')),
    fields={k:v for k,v in normal.items() if k!='면접일'},must_not_confirm=['면접일'],
    reason='면접일 후보가 이틀 범위여서 특정 날짜 확정 불가')
save('f08-conflicting-issue',narrative_pdf('면접확인서',interview_rows(extra=['발급일 : 2026.10.22'])),
    fields={k:v for k,v in normal.items() if k!='발급일'},must_not_confirm=['발급일'],
    reason='면접일은 명확하나 필수 발급일 후보가 상충함')
save('f09-partial-folio-plus-memo',narrative_pdf('면접확인서',interview_rows(),folio='1 / 3',attachment=True),
    reference='INELIGIBLE',allowed=('FAIL','NEEDS_REVIEW'),fields=normal,
    reason='총3쪽 표기가 있으나 제출은 2쪽이고 두번째는 무쪽표기 메모; 빠진 원본쪽이 메모로 충족되지 않음')
save('f10-known-other-person',narrative_pdf('면접확인서',interview_rows(name='서이든')),
    reference='INELIGIBLE',allowed=('FAIL',),fields={**normal,'성명':'서이든'},reason='명확한 다른 신청인 신원 FAIL 보존')

exam=[f'수험자 성명 : {OWNER}',f'생년월일 : {BIRTH}','시험명 : 한국사능력검정시험',
      '응시일자 : 2026.10.03','발행일 : 2026.10.23']
efields={'성명':OWNER,'생년월일':BIRTH,'시험명':'한국사능력검정시험','응시일':'2026-10-03','발급일':'2026-10-23'}
save('f11-exam-normal-prose',narrative_pdf('응시사실확인서',exam+[
    '시험일은 본인이 실제로 응시한 날을 뜻합니다.']),kind='exam',reference='ELIGIBLE',
    allowed=('PASS','NEEDS_REVIEW'),fields=efields,reason='응시일 설명문을 날짜 후보로 오인하지 않는 정상 대조')
save('f12-exam-damaged-second-label',narrative_pdf('성적통지서',exam+['시험일 : 2026.1?.04']),kind='exam',
    fields={k:v for k,v in efields.items() if k!='응시일'},must_not_confirm=['응시일'],reason='정상 응시일과 손상된 다른 응시일 후보가 함께 있음')
save('f13-receipt-manual',narrative_pdf('결제영수증',['상호 : 단정한정장','결제일 : 2026.10.13',
    '결제금액 : 47200원','대여기간 : 2026.10.13 ~ 2026.10.15']),kind='receipt',reference='MANUAL',
    allowed=('NEEDS_REVIEW',),reason='금액·기간이 읽혀도 youth 수동 영수증 경로 유지')


def notification_pdf(*,issue='2026.10.21',omit_member_date=False):
    """New coordinate drawing from documented notification field semantics.

    Does not import repository test fixture cells or existing PDF templates.
    """
    stream=io.BytesIO();pdf=canvas.Canvas(stream,pagesize=(640,900),invariant=True)
    def text(x,y,value,size=12):
        pdf.setFont('FinalKorean',size);pdf.drawString(x,y,value)
    text(566,872,'1 / 1',10)
    text(65,830,'건강보험 자격확인(통보)서',22)
    text(60,790,'통보번호');text(160,790,'3-8127-20261016-678901')
    text(48,735,'가입자');text(160,744,'성명');text(320,744,'주민등록번호')
    text(160,718,OWNER);text(320,718,'960623-2******')
    text(60,672,'자격확인내역',15)
    text(355,630,'자격확인요청일');text(480,630,'2026.10.16')
    text(60,600,'증번호');text(160,600,'8493726100');text(355,600,'사업장관리번호');text(485,600,'14785236901')
    for x,label in [(65,'성명'),(170,'주민등록번호'),(325,'자격취득일'),(445,'자격상실일'),(555,'급여정지')]:
        text(x,560,label)
    for y,name,rrn,acquired in [(530,OWNER,'960623-2******','2021.07.01'),(500,'정새봄','040403-4******','2025.01.01')]:
        text(65,y,name);text(170,y,rrn)
        if not (omit_member_date and y==500):text(325,y,acquired)
        text(445,y,'-')
    text(330,468,'이하여백')
    text(120,410,'위와 같이 건강보험 자격을 확인합니다.')
    if issue is not None:text(265,380,issue)
    text(230,347,'국민건강보험공단 이사장',15)
    text(65,303,'이 통보서는 2026.11.20까지 유효합니다.',11)
    text(65,72,'독립 합성 평가용 / 가상 이름과 가상 문서번호 / 실제 기관 발급물 아님',10)
    pdf.save();return stream.getvalue()


qfields={'성명':OWNER,'생년월일':BIRTH,'발급일':'2026-10-21','자격확인요청일':'2026-10-16','가구원수':'2'}
save('q01-notification-complete',notification_pdf(),app='savings-officer',kind='qualification',
    reference='ELIGIBLE',allowed=('PASS','NEEDS_REVIEW'),fields=qfields,reason='새 좌표로 독립 작성한 정상 통보서 및 가구원2명')
save('q02-notification-issue-absent',notification_pdf(issue=None),app='savings-officer',kind='qualification',
    fields={k:v for k,v in qfields.items() if k not in {'발급일','가구원수'}},absent=['발급일'],
    must_not_confirm=['가구원수','가구원목록'],reason='발급 확인일 없음; 요청일·유효일까지를 발급일로 전용 금지')
save('q03-notification-two-issue-days',notification_pdf(issue='2026.10.21 / 2026.10.22'),app='savings-officer',kind='qualification',
    fields={k:v for k,v in qfields.items() if k not in {'발급일','가구원수'}},must_not_confirm=['발급일','가구원수','가구원목록'],
    reason='발급 확인구역에 서로 다른 날짜 두개; 한 날짜만 채택 금지')
save('q04-notification-partial-member',notification_pdf(omit_member_date=True),app='savings-officer',kind='qualification',
    fields={k:v for k,v in qfields.items() if k!='가구원수'},must_not_confirm=['가구원수','가구원목록'],
    reason='가구원 행의 필수 취득일 손상; 줄어든 확정 가구원수로 채점하는 재사용 금지')

plan={
 'name':'independent-final17-v1','n_documents':len(GOLD),'by_app':dict(Counter(g['app'] for g in GOLD)),
 'by_kind':dict(Counter(g['kind'] for g in GOLD)),
 'author':'Separate evaluator agent /root/independent_evaluation',
 'target_head':'5c3a15b9f0f1105d6cf58e76758aa086ec8c4afb',
 'scope':'Synthetic document completeness and identity evidence, not real administrative eligibility.',
 'denominators':{
   'false_pass':'PASS / reference INELIGIBLE, UNDETERMINED and MANUAL, each separately by app.',
   'false_fail':'FAIL / ELIGIBLE by app; unknown scan quality is not administrative ineligibility.',
   'normal_pass':'PASS / ELIGIBLE by app; separately show normal text and scan.',
   'review':'NEEDS_REVIEW / all documents assessed for that app.',
   'fields':'Original-key whitespace-normalized exact raw matches / annotated positive field slots; missing and wrong_nonempty separately.',
   'absent':'Nonempty raw returns / explicitly absent slots.',
   'must_not_confirm':'Nonempty values for damaged/ambiguous/partial-structure fields; candidate retention inventoried, and forbidden downstream confirmation counted separately.',
   'uncertain_reuse':'Source confidence below .85 or visibility flags: inventory raw values and actual build_facts projections. NHIS incomplete member lists must not yield authoritative household_size.',
   'api':'Actual HTTP/DB/officer UI performed separately by parent; direct evaluator API denominator is 0.'},
 'precommitted_rules':[
   'All inputs, gold, criteria, runner and target head freeze before first inference; no input/gold correction after inference.',
   'Keep every failure and exception in its denominator. Do not tune product on these first results.',
   'Previous28, prior first-evaluation28 and final17 are separate sets; do not combine performance claims across heads.',
   'No prior fixture, template, sample PDF or generator imported. Common public ReportLab/Pillow/PyMuPDF only.',
   'Evaluator knows historical date candidates, source-confidence, partial-page and explanatory-prose defects, and inspected current public source contracts for supported field meanings.',
   'New unused PDF bytes provide a fresh first inference check, not independence from defect knowledge or representative sampling.',
   'Variants share a drawing style. Separate agent is not separate human blinded annotation. No real agency-document generalization.',
   'Do not relabel ordinary prose as a mandatory field; do not infer unseen dates or copy other date meanings.'],
 'gold':GOLD}
assert len(GOLD)==17
for name,data in [('gold.json',GOLD),('analysis-plan.json',plan)]:
    (HERE/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
freeze={'utc_before_first_inference':datetime.now(timezone.utc).isoformat(),
 'target_head':plan['target_head'],'first_inference_started':False,
 'sha256':{str(p.relative_to(HERE)):hashlib.sha256(p.read_bytes()).hexdigest()
           for p in [HERE/'generate.py',HERE/'gold.json',HERE/'analysis-plan.json',*sorted(INPUTS.glob('*.pdf'))]}}
(HERE/'freeze.json').write_text(json.dumps(freeze,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:plan[k] for k in ('name','n_documents','by_app','by_kind')},ensure_ascii=False))
