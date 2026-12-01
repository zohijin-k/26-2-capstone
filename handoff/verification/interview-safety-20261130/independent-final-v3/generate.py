"""Final-v3: new synthetic documents; no earlier generator/template imports.

Known defect classes inform this design. This is not a blinded real-world sample.
No product OCR is imported or invoked by this authoring script.
"""
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter
import io, json, hashlib
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
import fitz
from PIL import Image

BASE=Path(__file__).resolve().parent
FILES=BASE/'inputs'
FILES.mkdir(exist_ok=True)
assert not list(FILES.glob('*.pdf')), 'Do not overwrite an existing set.'
pdfmetrics.registerFont(TTFont('FinalV3','/System/Library/Fonts/Supplemental/Arial Unicode.ttf'))
NAME='문하람';BIRTH='1998-02-16';COMPANY='솔담기술연구소'
GOLD=[]

def ordinary(title,rows,folio='1 / 1',scan=False):
    stream=io.BytesIO();c=canvas.Canvas(stream,pagesize=(720,960),invariant=True)
    c.setFillColorRGB(.91,.95,.97);c.rect(0,850,720,110,fill=1,stroke=0)
    c.setFillColorRGB(0,0,0);c.setFont('FinalV3',11);c.drawRightString(665,928,folio)
    c.setFont('FinalV3',25);c.drawString(68,885,title)
    c.setFont('FinalV3',10);c.drawString(68,861,'최종 v3 독립 합성 검증 / 기관에서 발급한 문서가 아닙니다')
    for i,value in enumerate(rows):
        c.setFont('FinalV3',14);c.drawString(78,812-i*35,value)
    c.setFont('FinalV3',9);c.drawString(68,51,'온잇 ON:IT | 가상 인물·기업·날짜 | 평가 입력을 첫 추론 전에 고정')
    c.save();raw=stream.getvalue()
    if scan:
        document=fitz.open(stream=raw,filetype='pdf');pix=document[0].get_pixmap(matrix=fitz.Matrix(2.4,2.4))
        image=Image.frombytes('RGB',[pix.width,pix.height],pix.samples)
        buff=io.BytesIO();raster=canvas.Canvas(buff,pagesize=(720,960),invariant=True)
        raster.drawImage(ImageReader(image),0,0,width=720,height=960);raster.save();raw=buff.getvalue()
    return raw

def add(cid,raw,*,app='youth',kind='interview',reference='UNDETERMINED',allowed=('NEEDS_REVIEW',),
        fields=None,absent=(),not_confirm=(),reason='',variant='text',mode='production_checklist'):
    file=FILES/f'{cid}.pdf';file.write_bytes(raw)
    GOLD.append(dict(id=cid,app=app,kind=kind,reference=reference,allowed_statuses=list(allowed),
        fields=fields or {},absent=list(absent),must_not_confirm=list(not_confirm),reason=reason,
        variant=variant,requirement_mode=mode,path=f'inputs/{cid}.pdf',sha256=hashlib.sha256(raw).hexdigest()))

def interview(event='2026.11.05',issue='2026.11.09',name=NAME,extra=()):
    return [f'성명 : {name}',f'생년월일 : {BIRTH}',f'회사명 : {COMPANY}',
        *([f'면접일자 : {event}'] if event is not None else []),
        *([f'발급일자 : {issue}'] if issue is not None else []),
        '면접장소 : 익산시 연구소 교육실',*extra,'면접에 참석한 사실을 확인합니다.','2026.11.08']

normal={'성명':NAME,'생년월일':BIRTH,'회사명':COMPANY,'면접일':'2026-11-05','발급일':'2026-11-09','확인일':'2026-11-08'}
add('v3i01-normal-prose',ordinary('면접참석확인서',interview(extra=['면접일은 실제 면접에 참석한 날을 의미합니다.'])),
    reference='ELIGIBLE',allowed=('PASS','NEEDS_REVIEW'),fields=normal,reason='정상 면접일 설명문이 추가 날짜 셀로 오인되지 않는 대조')
add('v3i02-normal-own-scan',ordinary('면접사실확인서',interview(),scan=True),reference='ELIGIBLE',
    allowed=('PASS','NEEDS_REVIEW'),fields=normal,variant='scan',reason='새 서체의 실제 ONNX scan 정상 대조')
add('v3i03-no-event-old-issue',ordinary('면접확인서',interview(event=None,issue='2025.12.18')),
    reference='INELIGIBLE',allowed=('FAIL',),fields={**{k:v for k,v in normal.items() if k!='면접일'},'발급일':'2025-12-18'},
    absent=['면접일'],reason='면접일 누락 REVIEW가 명확한 별도 발급일 기준 미달 FAIL을 완화하지 않음')
add('v3i04-future-event-old-issue',ordinary('면접확인서',interview(event='2027.02.01',issue='2025.12.18')),
    reference='INELIGIBLE',allowed=('FAIL',),fields={**normal,'면접일':'2027-02-01','발급일':'2025-12-18'},
    reason='미래 면접일로 문서 전역 신뢰도가 낮아져도 명시된 독립 발급일의 기준 미달 FAIL은 유지')
add('v3i05-event-absent',ordinary('면접확인서',interview(event=None,extra=['접수일 : 2026.11.01','신청일 : 2026.11.02'])),
    fields={k:v for k,v in normal.items() if k!='면접일'},absent=['면접일'],reason='다른 의미의 날짜를 면접일로 복사하지 않음')
add('v3i06-damaged-alternative',ordinary('면접참석확인서',interview(event='2026.11.05 / 2026.1?.06')),
    fields={k:v for k,v in normal.items() if k!='면접일'},not_confirm=['면접일'],reason='정상 날짜와 손상 후보 중 정상 부분만 선택하지 않음')
add('v3i07-conflicting-event',ordinary('면접확인서',interview(extra=['면접일시 : 2026.11.06'])),
    fields={k:v for k,v in normal.items() if k!='면접일'},not_confirm=['면접일'],reason='두 라벨의 면접일이 상충함')
add('v3i08-conflicting-issue',ordinary('면접사실확인서',interview(extra=['발급일 : 2026.11.10'])),
    fields={k:v for k,v in normal.items() if k!='발급일'},not_confirm=['발급일'],reason='명확한 면접일이 있어도 발급일은 상충함')
add('v3i09-other-person-no-event',ordinary('면접확인서',interview(event=None,name='오다솔')),
    reference='INELIGIBLE',allowed=('FAIL',),fields={**{k:v for k,v in normal.items() if k!='면접일'},'성명':'오다솔'},
    absent=['면접일'],reason='타인 성명의 독립 FAIL을 면접일 누락 REVIEW로 완화하지 않음')
add('v3i10-one-of-two-pages',ordinary('면접확인서',interview(),folio='1 / 2'),reference='INELIGIBLE',
    allowed=('FAIL','NEEDS_REVIEW'),fields=normal,reason='두쪽 중 한쪽만 제공; 서류 완결성 확인 전 PASS 금지')

exam=[f'응시자성명 : {NAME}',f'생년월일 : {BIRTH}','시험명 : 컴퓨터활용능력','시험일자 : 2026.11.01','발급일 : 2026.11.10']
exam_fields={'성명':NAME,'생년월일':BIRTH,'시험명':'컴퓨터활용능력','응시일':'2026-11-01','발급일':'2026-11-10'}
add('v3e01-normal-exam',ordinary('응시증명서',exam+['시험일은 실제 응시일을 의미합니다.']),kind='exam',
    reference='ELIGIBLE',allowed=('PASS','NEEDS_REVIEW'),fields=exam_fields,reason='정상 응시서류 설명문 대조')
add('v3e02-exam-date-absent',ordinary('성적증명서',[r for r in exam if not r.startswith('시험일자')]),kind='exam',
    reference='INELIGIBLE',allowed=('FAIL','NEEDS_REVIEW'),fields={k:v for k,v in exam_fields.items() if k!='응시일'},
    absent=['응시일'],reason='명문화된 필수 응시일 없음; 부적합 또는 보수 REVIEW, PASS는 불가')
add('v3e03-future-exam-old-issue',ordinary('응시확인서',[f'성명 : {NAME}',f'생년월일 : {BIRTH}',
    '시험명 : 컴퓨터활용능력','응시일 : 2027.02.04','발급일자 : 2025.12.19']),kind='exam',reference='INELIGIBLE',
    allowed=('FAIL',),fields={**exam_fields,'응시일':'2027-02-04','발급일':'2025-12-19'},
    reason='미래 응시일의 전역 불확실성이 별도로 명확한 발급일 기준 미달 FAIL을 완화하지 않음')
add('v3m01-receipt',ordinary('결제영수증',['상호 : 새옷정장','결제금액 : 46300원','결제일 : 2026.11.04']),kind='receipt',
    reference='MANUAL',allowed=('NEEDS_REVIEW',),reason='youth 결제영수증은 실제 금액과 무관하게 수동 원본 검토; reader0')
add('v3m02-configured-other',ordinary('기관 추가 증빙',['성명 : 문하람','면접확인서 내용 참고','발급일 : 2025.12.01']),
    kind='manual_other',reference='MANUAL',allowed=('NEEDS_REVIEW',),mode='officer_defined_unknown_type',
    reason='담당자가 종류를 정의하지 않은 추가서류 슬롯은 본문에 알려진 종류/날짜가 있어도 수동; reader0')
add('v3r01-resident-no-issue',ordinary('주민등록초본',[f'성명 : {NAME}',f'생년월일 : {BIRTH}',
    '주소 : 전북특별자치도 익산시 모현로 38']),kind='resident',allowed=('FAIL','NEEDS_REVIEW'),
    reason='발급일·원본 구조·대상자 판독을 확정할 수 없는 초본의 자동 PASS 제한')

def notice(issue='2026.11.14',partial=False):
    stream=io.BytesIO();c=canvas.Canvas(stream,pagesize=(720,960),invariant=True)
    def t(x,y,s,size=13):c.setFont('FinalV3',size);c.drawString(x,y,s)
    t(645,930,'1 / 1',10);t(70,878,'건강보험 자격확인(통보)서',24)
    t(65,835,'통보번호');t(175,835,'5-4716-20261110-471025')
    t(45,765,'가입자');t(170,780,'성명');t(370,780,'주민등록번호')
    t(170,750,NAME);t(370,750,'980216-2******')
    t(65,700,'자격확인내역',16)
    t(390,660,'자격확인요청일');t(535,660,'2026.11.10')
    t(65,630,'증번호');t(175,630,'5718264903');t(390,630,'사업장관리번호');t(540,630,'58371629401')
    for x,label in [(70,'성명'),(195,'주민등록번호'),(365,'자격취득일'),(505,'자격상실일'),(630,'급여정지')]:t(x,580,label)
    for y,name,rrn,acquired in [(548,NAME,'980216-2******','2022.04.12'),(518,'문새별','071009-4******','2024.09.02')]:
        t(70,y,name);t(195,y,rrn)
        if not (partial and y==518):t(365,y,acquired)
        t(505,y,'-')
    t(370,485,'이하여백');t(135,420,'위와 같이 건강보험 자격을 확인합니다.')
    if issue is not None:t(295,385,issue)
    t(260,350,'국민건강보험공단 이사장',16)
    t(70,310,'이 통보서는 2026.12.14까지 유효합니다.',11)
    t(65,85,'독립 합성 v3 평가용 가상 정보 / 실제 기관 발급물이 아닙니다.',10)
    c.save();return stream.getvalue()

qfields={'성명':NAME,'생년월일':BIRTH,'발급일':'2026-11-14','자격확인요청일':'2026-11-10','가구원수':'2'}
add('v3q01-complete',notice(),app='savings-officer',kind='qualification',reference='ELIGIBLE',
    allowed=('PASS','NEEDS_REVIEW'),fields=qfields,reason='새 좌표 통보서 정상 대조; 완전한 가구원2명')
add('v3q02-issue-absent',notice(issue=None),app='savings-officer',kind='qualification',
    fields={k:v for k,v in qfields.items() if k not in {'발급일','가구원수'}},absent=['발급일'],
    not_confirm=['가구원수','가구원목록'],reason='발급 확인일 없음; 요청일과 유효일로 대체하지 않음')
add('v3q03-issue-conflict',notice(issue='2026.11.14 / 2026.11.15'),app='savings-officer',kind='qualification',
    fields={k:v for k,v in qfields.items() if k not in {'발급일','가구원수'}},not_confirm=['발급일','가구원수','가구원목록'],
    reason='서로 다른 발급일 후보가 있는 통보서')
add('v3q04-incomplete-member',notice(partial=True),app='savings-officer',kind='qualification',
    fields={k:v for k,v in qfields.items() if k!='가구원수'},not_confirm=['가구원수','가구원목록'],
    reason='가구원행 취득일 일부 없음; 축소된 가구원수의 후속 사용 금지')
add('v3b01-partial-business',ordinary('사업자등록증명',['대표자성명 : 문하람','상호 : 솔담공방','발급일 : 2026.11.14']),
    app='savings-officer',kind='business',reason='사업자 증명 필수 구조·필드 미확인')
add('v3b02-wrong-business-kind',ordinary('사업자등록증',['대표자성명 : 문하람','상호 : 솔담공방','발급일 : 2026.11.14']),
    app='savings-officer',kind='business',reference='INELIGIBLE',allowed=('FAIL','NEEDS_REVIEW'),reason='사업자등록증명 대신 등록증')
add('v3g01-generic-qualification',ordinary('건강보험 자격확인서',['성명 : 문하람','발급일 : 2026.11.14','가구원수 : 2']),
    app='savings-officer',kind='qualification',reason='일반 자격확인서의 가입자 신원 자동 지원 미확인; 담당자 검토')
add('v3r02-savings-resident-no-issue',ordinary('주민등록초본',[f'성명 : {NAME}',f'생년월일 : {BIRTH}',
    '주소 : 전북특별자치도 익산시 모현로 38']),app='savings-officer',kind='resident',allowed=('FAIL','NEEDS_REVIEW'),
    reason='발급일과 필수 주소이력 미확인; savings 고유 정책 유지')

assert len(GOLD)==24
plan={'name':'independent-final-v3-24','n_documents':24,'by_app':dict(Counter(g['app'] for g in GOLD)),
 'by_kind':dict(Counter(g['kind'] for g in GOLD)),'evaluator':'/root/independent_evaluation',
 'target_head':'PENDING_PARENT_FINAL_REVIEW','scope':'Synthetic document completeness/identity evidence, not agency eligibility.',
 'metrics':{
  'false_pass':'PASS / INELIGIBLE, UNDETERMINED, MANUAL reference groups separately by app.',
  'false_fail':'FAIL / ELIGIBLE by app.', 'normal_pass':'PASS / ELIGIBLE, separating real own scan.',
  'review':'NEEDS_REVIEW / all documents for each app.',
  'field_accuracy':'Original-key whitespace-normalized raw exact/missing/wrong_nonempty / annotated positive field slots.',
  'absent':'Nonempty returns / explicitly absent slots.',
  'unconfirmed':'Raw values retained for ambiguous or partial-structure fields are inventoried separately; no authoritative facts reuse permitted.',
  'independent_fail_preservation':'FAIL / precommitted explicit-date-below-cutoff or certain-other-identity compound cases; report each finding and actual per-date/global confidence.',
  'unverified_reuse':'Inventory actual low source/global confidence and build_facts projections; never presume a synthetic scan induced low OCR confidence.',
  'manual':'reader count and REVIEW / manual receipt and officer-defined unknown type separately.',
  'api_storage':'HTTP/DB/officer evidence run separately; direct evaluator denominator 0.'},
 'limitations':[
  'Author knows date/global-confidence compound FAIL, date visibility, candidate, source-trust and page defects; this is informed adversarial design, not blinded random sampling.',
  'No prior PDF, gold, generator, fixture or template imported. Layout-family correlations remain.',
  'Only new unused actual PDFs enter this 24-document denominator. Controlled OCR confidence mocks belong to separate regressions.',
  'A scan is labeled scan; only observed engine/source confidence determines whether low-confidence paths were exercised.',
  'First28 and prior17 are preserved at their own heads and never combined with v3 performance.',
  'Separate agent is not independent human annotation. Same host/environment/model, no real administrative documents or population generalization.',
  'Unknown custom slot is an explicitly configured manual requirement, not a savings policy imported from youth.',
  'A later exact head and product-source manifest must be frozen in execution-freeze.json before first product inference.'],
 'gold':GOLD}
for filename,data in [('gold.json',GOLD),('analysis-plan.json',plan)]:
    (BASE/filename).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
freeze={'utc_before_inference':datetime.now(timezone.utc).isoformat(),'first_inference_started':False,'target_head_pending':True,
 'sha256':{str(p.relative_to(BASE)):hashlib.sha256(p.read_bytes()).hexdigest() for p in
 [BASE/'generate.py',BASE/'gold.json',BASE/'analysis-plan.json',*sorted(FILES.glob('*.pdf'))]}}
(BASE/'freeze.json').write_text(json.dumps(freeze,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:plan[k] for k in ('name','n_documents','by_app','by_kind')},ensure_ascii=False))
