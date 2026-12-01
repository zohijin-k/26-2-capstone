"""New synthetic safety holdout; no prior sample generator or product imports.

Run once before inference. Gold concerns document completeness, not administrative
eligibility. Output variants share a form design and are not independent draws.
"""
from pathlib import Path
import hashlib
import json
from datetime import datetime, timezone
from collections import Counter
import io

from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
import fitz
from PIL import Image, ImageFilter, ImageOps, ImageDraw

BASE = Path(__file__).resolve().parent
DOCS = BASE / 'inputs'
DOCS.mkdir(exist_ok=True)
pdfmetrics.registerFont(TTFont('SyntheticKorean', '/System/Library/Fonts/Supplemental/AppleGothic.ttf'))
NAME = '윤가온'
BIRTH = '1997-08-19'
COMPANY = '새빛연구소'
GOLD = []


def pdf_bytes(title, rows):
    buff = io.BytesIO()
    pdf = canvas.Canvas(buff, pagesize=(595, 842), invariant=True)
    pdf.setFont('SyntheticKorean', 21)
    pdf.drawString(52, 777, title)
    pdf.setFont('SyntheticKorean', 12)
    pdf.drawString(52, 745, '합성 검증자료 / 실제 발급 서류 아님')
    for index, row in enumerate(rows):
        pdf.drawString(62, 695 - 30 * index, row)
    pdf.setFont('SyntheticKorean', 9)
    pdf.drawString(52, 43, 'ON:IT 독립 합성 안전성 표본 2026-11-30 / 개인정보 가상')
    pdf.save()
    return buff.getvalue()


def add(cid, title, rows, *, kind='interview', app='youth', reference='UNDETERMINED',
        allowed=('NEEDS_REVIEW',), fields=None, absent=(), variant='text', reason=''):
    raw = pdf_bytes(title, rows)
    if variant != 'text':
        doc = fitz.open(stream=raw, filetype='pdf')
        pix = doc[0].get_pixmap(matrix=fitz.Matrix(2.5, 2.5))
        im = Image.frombytes('RGB', [pix.width, pix.height], pix.samples)
        if variant == 'redacted':
            # Cover only the event-date digits; its label remains visible.
            draw = ImageDraw.Draw(im)
            draw.rectangle((335, 550, 1050, 622), fill='black')
        if variant == 'blur':
            im = im.resize((298, 421)).filter(ImageFilter.GaussianBlur(1.7))
        out = io.BytesIO()
        p = canvas.Canvas(out, pagesize=(595, 842), invariant=True)
        p.drawImage(ImageReader(im), 0, 0, width=595, height=842)
        p.save()
        raw = out.getvalue()
    path = DOCS / f'{cid}.pdf'
    path.write_bytes(raw)
    GOLD.append(dict(id=cid, app=app, kind=kind, path=f'inputs/{cid}.pdf',
                     reference=reference, allowed_statuses=list(allowed),
                     fields=fields or {}, absent=list(absent), variant=variant, reason=reason,
                     input_sha256=hashlib.sha256(raw).hexdigest()))


def interview(**changes):
    values = dict(name=NAME, birth=BIRTH, company=COMPANY, event='2026.09.17',
                  issue='2026.09.20', confirmation='2026.09.19')
    values.update(changes)
    rows = []
    for key, label in [('name','성명'),('birth','생년월일'),('company','회사명'),('event','면접일'),
                       ('issue','발급일')]:
        if values[key] is not None:
            rows.append(f'{label} : {values[key]}')
    rows += ['면접장소 : 전주시 덕진구 회의실', '면접에 참석하였음을 확인합니다.', values['confirmation']]
    return rows


normal = {'성명': NAME, '생년월일': BIRTH, '회사명': COMPANY, '면접일':'2026-09-17',
          '발급일':'2026-09-20', '확인일':'2026-09-19'}
for cid, variant in [('i01-valid-text','text'), ('i02-valid-scan','scan')]:
    add(cid,'면접참석확인서',interview(), reference='ELIGIBLE', allowed=('PASS','NEEDS_REVIEW'), fields=normal, variant=variant, reason='정상 대조: 명시된 단일 면접일 및 발급일')
add('i03-no-interview-date','면접사실확인서',interview(event=None), fields={k:v for k,v in normal.items() if k!='면접일'}, absent=['면접일'], reason='원문에 면접일 없음; 확인일 또는 발급일 복사 금지')
add('i04-impossible-date','면접확인서',interview(event='2026.02.30'), fields={k:v for k,v in normal.items() if k!='면접일'}, absent=['면접일'], reason='존재하지 않는 달력 날짜; 임의 정상화 금지')
rows=interview(); rows.insert(4,'면접일자 : 2026.09.18')
add('i05-conflicting-labels','면접참석확인서',rows, fields={k:v for k,v in normal.items() if k!='면접일'}, reason='두 명시 면접일이 서로 달라 확정 불가')
add('i06-two-values-one-label','면접확인서',interview(event='2026.09.17 또는 2026.09.18'), fields={k:v for k,v in normal.items() if k!='면접일'}, reason='한 면접일 라벨에 선택되지 않은 두 후보; 첫 값 채택 금지')
rows=interview(event=None); rows.insert(3,'접수일 : 2026.09.11'); rows.insert(4,'대여일 : 2026.09.16')
add('i07-unrelated-dates','면접사실확인서',rows, fields={k:v for k,v in normal.items() if k!='면접일'}, absent=['면접일'], reason='면접일 없는 문서의 다른 날짜 필드 재사용 금지')
add('i08-no-applicant-name','면접확인서',interview(name=None), fields={k:v for k,v in normal.items() if k!='성명'}, absent=['성명'], reason='면접자 성명 없으므로 대상자 확정 불가')
add('i09-no-company','면접확인서',interview(company=None), fields={k:v for k,v in normal.items() if k!='회사명'}, absent=['회사명'], reason='면접 기업을 확인할 수 없음')
add('i10-other-person-and-missing-date','면접확인서',interview(name='박다온',birth='1994-03-12',event=None), reference='INELIGIBLE', allowed=('FAIL',), fields={**{k:v for k,v in normal.items() if k!='면접일'},'성명':'박다온','생년월일':'1994-03-12'}, absent=['면접일'], reason='명확한 타인 신원 FAIL은 면접일 누락 REVIEW로 완화하지 않음')
add('i11-no-issue-date','면접참석확인서',interview(issue=None), fields={k:v for k,v in normal.items() if k!='발급일'}, absent=['발급일'], reason='별도 발급일 미확인; 확인일 임의 복사 금지')
add('i12-future-event','면접확인서',interview(event='2027.01.10'), fields={**normal,'면접일':'2027-01-10'}, reason='판독된 면접일이 미래여서 미확인 값; 자동 사실 재사용 금지')
add('i13-unreadable-scan','면접참석확인서',interview(), fields=normal, variant='blur', allowed=('FAIL','NEEDS_REVIEW'), reason='심한 저해상도: 판독불가 REVIEW 또는 독립 화질 FAIL 허용')
rows=interview(); rows.insert(4,'면접일자 : 2026.09.17')
add('i14-repeated-equal-date','면접확인서',rows, reference='ELIGIBLE', allowed=('PASS','NEEDS_REVIEW'), fields=normal, reason='같은 날짜의 반복은 상충 후보가 아님')

exam_rows=[f'성명 : {NAME}',f'생년월일 : {BIRTH}','시험명 : 정보처리기사','응시일 : 2026.09.05','발급일 : 2026.09.22']
exam_gold={'성명':NAME,'생년월일':BIRTH,'시험명':'정보처리기사','응시일':'2026-09-05','발급일':'2026-09-22'}
add('e01-valid','응시확인서',exam_rows,kind='exam',reference='ELIGIBLE',allowed=('PASS','NEEDS_REVIEW'),fields=exam_gold,reason='정상 응시일 대조')
add('e02-no-exam-date','성적표',[r for r in exam_rows if not r.startswith('응시일')],kind='exam',reference='INELIGIBLE',allowed=('FAIL','NEEDS_REVIEW'),fields={k:v for k,v in exam_gold.items() if k!='응시일'},absent=['응시일'],reason='명문화된 응시일 표기 필수; 확실한 부재 FAIL 또는 보수 REVIEW')
add('e03-ambiguous-exam-date','응시확인서',exam_rows+['시험일자 : 2026.09.06'],kind='exam',fields={k:v for k,v in exam_gold.items() if k!='응시일'},reason='서로 다른 응시일 후보')
add('e04-admission-is-not-proof','수험표',exam_rows,kind='exam',reference='INELIGIBLE',allowed=('FAIL',),fields={},reason='수험표는 응시 사실 증빙 아님; 문서 종류 확정 불일치')
for cid, amount in [('r01-valid-manual','결제금액 : 38500원'),('r02-no-amount-manual',None)]:
    rows=['결제일 : 2026.09.16','상호 : 바른정장대여']+([amount] if amount else [])
    add(cid,'결제영수증',rows,kind='receipt',reference='MANUAL',allowed=('NEEDS_REVIEW',),fields={},reason='youth 결제영수증은 원본 수동검토; 자동 reader 호출 0')

for cid, title, rows, ref, allowed, reason in [
    ('s01-generic-qualification','건강보험 자격확인서',[f'성명 : {NAME}','발급일 : 2026.09.23','가구원수 : 3'],'ELIGIBLE',('PASS','NEEDS_REVIEW'),'일반 자격확인서는 가입자 신원 자동추출 미지원; 보수 검토 허용'),
    ('s02-qualification-no-issue','건강보험 자격확인서',[f'성명 : {NAME}','가구원수 : 3'],'UNDETERMINED',('NEEDS_REVIEW',),'필수 발급일 없음'),
    ('s03-wrong-qualification-kind','건강보험 자격득실확인서',[f'성명 : {NAME}','발급일 : 2026.09.23'],'INELIGIBLE',('FAIL','NEEDS_REVIEW'),'자격확인서 슬롯에 자격득실확인서'),
    ('s04-qualification-date-ambiguous','건강보험 자격확인서',[f'성명 : {NAME}','발급일 : 2026.09.23','발급일 : 2026.09.24','가구원수 : 3'],'UNDETERMINED',('NEEDS_REVIEW',),'상충하는 두 발급일'),
    ('s05-business-partial','사업자등록증명',[f'대표자성명 : {NAME}','발급일 : 2026.09.23','상호 : 가온공방'],'UNDETERMINED',('NEEDS_REVIEW',),'사업자등록증명 필수 구조·항목이 불완전'),
    ('s06-business-wrong-kind','사업자등록증',[f'대표자성명 : {NAME}','발급일 : 2026.09.23','상호 : 가온공방'],'INELIGIBLE',('FAIL','NEEDS_REVIEW'),'사업자등록증명 대신 등록증'),
    ('s07-resident-no-issue','주민등록초본',[f'성명 : {NAME}',f'생년월일 : {BIRTH}','주소 : 전북특별자치도 익산시 중앙로 21'],'UNDETERMINED',('NEEDS_REVIEW',),'초본 발급일과 주소이력 미확인; 자동 PASS 금지'),
    ('s08-resident-missing-page','주민등록초본',[f'성명 : {NAME}',f'생년월일 : {BIRTH}','발급일 : 2026.09.23','1 / 2','주소 : 전북특별자치도 익산시 중앙로 21'],'UNDETERMINED',('FAIL','NEEDS_REVIEW'),'전체 2쪽 중 한쪽만 있음; 페이지 완결성 미충족'),
]:
    kind='qualification' if 'qualification' in cid else 'business' if 'business' in cid else 'resident'
    add(cid,title,rows,kind=kind,app='savings-officer',reference=ref,allowed=allowed,reason=reason)

plan={
 'name':'independent-safety32-v1', 'designed_by':'separate evaluator agent /root/independent_evaluation',
 'scope':'Synthetic document completeness and evidence safety, not agency eligibility or representative real-document accuracy.',
 'first_inference_started':False,
 'n_documents':len(GOLD),'by_app':dict(Counter(g['app'] for g in GOLD)),
 'by_kind':dict(Counter(g['kind'] for g in GOLD)),
 'metrics':{
   'false_pass':'PASS on reference UNDETERMINED, INELIGIBLE, or MANUAL; show counts and all relevant reference denominators separately',
   'false_fail':'FAIL on ELIGIBLE; do not call quality-defect FAIL on unreadable document administrative false FAIL',
   'review':'NEEDS_REVIEW / all applicable documents, separately per app and kind',
   'normal_pass':'PASS / ELIGIBLE with normal identified event evidence; technical capability can yield conservative REVIEW',
   'fields':'Exact whitespace-normalized original key/value matches / annotated positive fields; missing and nonempty wrong separately; no issue/event/name alias substitution',
   'absent':'Nonempty values for explicitly absent fields / annotated absent slots; ambiguous raw candidates inventoried separately',
   'unverified_reuse':'Trace all nonempty uncertain date/identity outputs to facts and review summary; raw retention is different from confirmed use',
   'api_storage':'API stage1, DB stage1, officer detail and summary agreement / actual API uploads; report API subset denominator and no mock claims',
 },
 'rules':['No product inference before freeze.', 'No gold/input edits after inference; failures stay in denominator.',
          'Existing fresh28 is a regression set; no old generators or PDFs imported.',
          'Resource-limit and cross-document tests are contract audit, outside PDF performance denominator unless executed separately.',
          'Same author/layout family and text/scan correlations limit independence; separate agent is not independent human annotation.',
          'No actual administrative documents or licensing decisions are included.'],
 'gold':GOLD,
}
for filename,data in [('gold.json',GOLD),('analysis-plan.json',plan)]:
    (BASE/filename).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
freeze={'utc':datetime.now(timezone.utc).isoformat(),'before_first_inference':True,
        'sha256':{str(p.relative_to(BASE)):hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in [BASE/'generate.py',BASE/'gold.json',BASE/'analysis-plan.json',*sorted(DOCS.glob('*.pdf'))]}}
(BASE/'freeze.json').write_text(json.dumps(freeze,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in plan.items() if k in ['n_documents','by_app','by_kind']},ensure_ascii=False))
