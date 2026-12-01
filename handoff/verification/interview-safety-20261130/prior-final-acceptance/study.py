"""Single-author prospective synthetic study; external to the frozen product clone.

No regression builders or old corpus generator imports. Gold is written before
any product inference. No product/model changes or case removal after freezing.
Document admissibility labels are NOT complete administrative eligibility.
"""
import argparse, collections, datetime, hashlib, io, json, math, os
from pathlib import Path
import statistics, subprocess, sys, time

BASE = Path(__file__).resolve().parent
ROOT = BASE / 'github-clone'
NAME, BIRTH, ISSUE = '최가상', '1995-09-26', '2026-03-24'
KINDS = {'resident':'주민등록초본','notification':'건강보험자격확인서',
         'generic':'건강보험자격확인서','receipt':'결제영수증','interview':'면접확인서'}
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,v): Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2,default=str)+'\n')

def generate():
    import pymupdf
    from PIL import Image, ImageFilter
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from fontTools.ttLib import TTFont as FontFile
    out=BASE/'fresh28-v1'; out.mkdir(exist_ok=False)
    source=ROOT/'apps/savings-officer/demo/frontend/src/assets/fonts/NotoSansKR/NotoSansKR-subset.ttf'
    font=FontFile(source)
    font['name'].names=[n for n in font['name'].names if n.nameID not in (1,2,3,4,6)]
    for n in (1,2,3,4,6): font['name'].setName('AcceptanceStudy',n,3,1,0x409)
    font.save(out/'study.ttf'); pdfmetrics.registerFont(TTFont('study',str(out/'study.ttf')))
    cmap=font.getBestCmap(); rows=[]
    def create(family,variant):
        person,birth=(('한타인','1992-02-18') if variant=='wrong' else (NAME,BIRTH))
        rrn=('920218-1******' if variant=='wrong' else '950926-1******')
        expected={'성명':person,'생년월일':birth,'발급일':ISSUE}
        if family=='resident':
            cells=[(8,4,'문서확인번호 : 0123-4567-8901-23456'),(87,4,'1/1'),
                (12,9,'주민등록표 초본'),(12,19,'성명 : '+person),(54,19,'주민등록번호 : '+rrn),
                (12,24,'신청인 : '+person+' ('+birth+')'),(8,34,'번호'),(23,34,'주소'),
                (52,34,'발생일 / 신고일'),(80,34,'세대주및관계'),
                (8,42,'1'),(15,42,'전북특별자치도 전주시 합성로 63'),(60,42,'2023-08-09'),
                (8,49,'2'),(15,49,'전북특별자치도 군산시 예시길 81'),(60,49,'2025-01-13'),
                (34,59,'== 이하 여백 =='),(12,69,'발급일자 : '+ISSUE),(55,76,'전북특별자치도 군산시장')]
            absent=['발급일'] if variant=='missing' else []
        elif family=='notification':
            cells=[(87,4,'1/1'),(24,9,'건강보험 자격확인(통보)서'),(9,14,'통보번호 : 0-0000-20260322-000000'),
                (8,20,'수신기관명'),(28,20,'요양기관용'),(56,20,'자격확인요청일'),(81,20,'2026.03.22'),
                (8,25,'증번호'),(28,25,'00000000000'),(56,25,'사업장관리번호'),(81,25,'00000000000'),
                (9,30,'가입자'),(9,34,'(세대주)'),(30,30,'성명'),(56,30,'주민등록번호'),
                (30,34,person),(56,34,rrn),(30,40,'자격확인내역'),
                (9,45,'성명'),(28,45,'주민등록번호'),(50,45,'자격취득일'),(67,45,'자격상실일'),(82,45,'급여정지사유 및 기간'),
                (9,50,person),(28,50,rrn),(50,50,'2022.07.11'),
                (9,57,'----------'),(28,57,'----------'),(50,57,'이하여백'),(67,57,'----------'),(82,57,'----------'),
                (18,68,'이와같이 건강보험자격을 확인합니다.'),(45,73,'2026.03.24'),
                (29,79,'국민건강보험공단 이사장'),(29,84,'2026.04.24 까지 유효합니다.')]
            absent=['발급일'] if variant=='missing' else []
        elif family=='generic':
            cells=[(17,12,'건강보험 자격확인서'),(13,28,'성명 : '+person),(13,37,'주민등록번호 : '+rrn),
                (13,47,'가입자구분 : 직장가입자'),(13,70,'발급일자 : '+ISSUE),(13,79,'국민건강보험공단')]
            absent=['발급일'] if variant=='missing' else []
        elif family=='receipt':
            title='거래명세서' if variant=='wrong' else '카드 매출전표 영수증'
            cells=[(13,12,title),(13,24,'상호 : 가상상점'),(13,33,'결제일시 : 2026-03-23 10:42'),
                (13,42,'공급가액 : 40,000 원'),(13,49,'부가세 : 4,000 원'),(13,56,'결제금액 : 44,000 원'),
                (13,65,'결제수단 : 신용카드'),(13,72,'승인번호 : 731429'),(13,79,'품목 : 면접 정장 대여')]
            expected={'상호':'가상상점','결제일':'2026-03-23','결제금액':44000}
            absent=['결제일'] if variant=='missing' else []
        else:
            cells=[(17,12,'면접참석확인서'),(13,24,'성명 : '+person),(13,32,'생년월일 : '+birth),
                (13,40,'회사명 : 가상산업'),(13,48,'면접일시 : 2026-03-23 14:20~14:50'),
                (13,56,'면접장소 : 합성 회의실'),(13,64,'면접 참석 사실을 확인합니다'),
                (13,71,'확인일 : 2026-03-24'),(13,77,'발급일자 : '+ISSUE),(13,84,'담당자 : 가상담당 (서명/인)')]
            expected.update({'회사명':'가상산업','면접일':'2026-03-23','확인일':ISSUE})
            absent=['면접일'] if variant=='missing' else ['발급일'] if variant=='no-issue' else []
        if variant=='missing':
            if family=='notification': cells=[c for c in cells if c[1]!=73]
            else:
                prefix={'resident':'발급일자','generic':'발급일자','receipt':'결제일시','interview':'면접일시'}[family]
                cells=[c for c in cells if not c[2].startswith(prefix)]
        if variant=='no-issue': cells=[c for c in cells if not c[2].startswith('발급일자')]
        for f in absent: expected.pop(f,None)
        if variant=='blank': cells=[]; expected={}; absent=['성명','생년월일','발급일']
        unsupported=['성명','생년월일'] if family=='generic' else []
        gold_decision=('INELIGIBLE' if variant=='wrong' else 'UNDETERMINED' if variant in ('missing','lowres','blank','covered','no-issue') else 'ELIGIBLE')
        if variant=='covered': expected={'성명':'표면인'}; absent=[]
        # All printed scored fields must be renderable before freezing the corpus.
        missing=sorted({c for _,_,text in cells for c in text if ord(c)>32 and ord(c) not in cmap})
        if missing: raise ValueError(('missing font glyphs',missing))
        stream=io.BytesIO(); canvas=Canvas(stream,pagesize=(640,900),invariant=1)
        canvas.setTitle('Authored synthetic acceptance '+family+'-'+variant)
        for x,y,text in cells:
            canvas.setFont('study',10);canvas.drawString(x*6.4,900-y*9,text)
        canvas.setFont('study',8);canvas.drawString(35,28,'합성 평가 문서 - 공식 서식 아님')
        canvas.showPage();canvas.save()
        path=out/(family+'-'+variant+'.pdf')
        with pymupdf.open(stream=stream.getvalue(),filetype='pdf') as doc:
            if variant=='covered':
                doc[0].draw_rect(doc[0].rect,color=None,fill=(1,1,1),overlay=True)
                doc[0].insert_font(fontname='visible',fontfile=str(out/'study.ttf'))
                doc[0].insert_text((60,95),'주민등록표 초본',fontname='visible',fontsize=16)
                doc[0].insert_text((60,145),'성명 : 표면인',fontname='visible',fontsize=13)
            if variant in ('scan','lowres'):
                dpi=205 if variant=='scan' else 65
                pix=doc[0].get_pixmap(dpi=dpi,alpha=False)
                image=Image.open(io.BytesIO(pix.tobytes('png')))
                if variant=='lowres':image=image.filter(ImageFilter.GaussianBlur(.8))
                buf=io.BytesIO();image.save(buf,'PNG')
                with pymupdf.open() as result:
                    result.new_page(width=640,height=900).insert_image(doc[0].rect,stream=buf.getvalue())
                    result.save(path,no_new_id=True,deflate=True)
            else:doc.save(path,no_new_id=True,deflate=True)
        rows.append({'id':family+'-'+variant,'file':path.name,'sha256':sha(path),'family':family,'variant':variant,
            'quality':'degraded' if variant=='lowres' else 'nonstandard' if variant in ('missing','blank','covered','wrong','no-issue') else 'normal',
            'requested_type':KINDS[family],'expected_fields':expected,'expected_absent':absent,'unsupported_fields':unsupported,
            'expected_document_decision':gold_decision,'decision_basis':'document completeness/subject identity only; not full administrative eligibility',
            'classification_gold':None if variant in ('blank','wrong') and family=='receipt' or variant=='blank' else KINDS[family]})
    for family in KINDS:
        for variant in ('text','scan','lowres','missing','wrong'):create(family,variant)
    create('resident','covered');create('resident','blank');create('interview','no-issue')
    manifest={'schema':1,'created_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'head':subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip(),
        'identity':{'name':NAME,'birth':BIRTH},'source':'new ReportLab authored cells; no old builders or institution documents',
        'independence':'prospective post-main single-author synthetic; contract-informed; no independent human labels or institution sampling',
        'rules':{'normalize':'strip and collapse whitespace only; numeric equality; exact original field keys',
                 'supported':'generic qualification name/birth unsupported; youth receipt extraction intentionally disabled; retain both all-field and supported denominators',
                 'unverified':'confidence missing/nonfinite/<.85 or TEXT_NOT_SHOWN/TEXT_SHOWN_UNCHECKED, same conservative document-level proxy used in UI',
                 'no_evidence':'only explicitly absent annotated fields are scored; other unannotated output is retained, not assumed hallucinated',
                 'auto_pass':'precision null for no PASS; coverage counts only applicable documents; all decisions are document-level',
                 'statistics':'designed correlated cases, not IID; no population confidence claim; same files across apps not double-counted'},
        'font_source_sha256':sha(source),'rows':rows}
    dump(out/'gold.json',manifest)
    dump(BASE/'evidence/freeze.json',{'gold_sha256':sha(out/'gold.json'),'generator_sha256':sha(__file__),
        'frozen_at':manifest['created_at'],'cases':len(rows),'inference_started':False})
    print('FROZEN',len(rows),sha(out/'gold.json'))

def run(app):
    freeze=json.loads((BASE/'evidence/freeze.json').read_text()); corpus=BASE/'fresh28-v1'
    assert sha(corpus/'gold.json')==freeze['gold_sha256']
    assert sha(__file__)==freeze['generator_sha256'],'study code changed after gold freeze'
    gold=json.loads((corpus/'gold.json').read_text()); appdir=ROOT/'apps'/app
    sys.path.insert(0,str(appdir));os.chdir(appdir)
    os.environ.update(ENGINE_V2_OCR='own',JBAI_ALLOW_REAL_DOCS='false',JBAI_API_KEY='',PROGRAM_LLM_ENABLED='false')
    os.environ.pop('DEMO_FIXTURE_OCR',None)
    from datetime import date
    from demo.backend.engine_adapter import apply_runtime_overrides
    from demo.backend.ocr import read_document
    from demo.backend.rules.doc_types import DocType
    from demo.backend.rules.identity import Identity
    from demo.backend.rules.programs import PROGRAMS
    from demo.backend.rules.required_docs import ApplicantDocInput,WorkCategory,build_checklist
    from demo.backend.rules.subsidy import Selection,SubsidyType
    from demo.backend.upload_assessment import assess_upload
    from engine_v2.tools.fetch_own_models import ASSETS,MODEL_DIR,verify_models,digest
    verify_models();apply_runtime_overrides()
    program='double_savings' if app=='savings-officer' else 'job_package'
    checklist=build_checklist(PROGRAMS[program],ApplicantDocInput(work_category=WorkCategory.EMPLOYEE,subsidy_selections=[Selection(item_type=SubsidyType.SUIT,count=1)]))
    head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();assert head==gold['head']
    meta={'meta':True,'head':head,'gold_sha256':sha(corpus/'gold.json'),'app':app,'program':program,
          'models':{k:digest(MODEL_DIR/k) for k in ASSETS},'status':subprocess.check_output(['git','status','--porcelain'],text=True),
          'started_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'measurement':'single sequential direct read_document+assess_upload; includes first model load; no HTTP/UI/human time'}
    with (BASE/'evidence'/(app+'-fresh28.jsonl')).open('x') as stream:
        stream.write(json.dumps(meta,ensure_ascii=False)+'\n')
        for spec in gold['rows']:
            path=corpus/spec['file'];assert sha(path)==spec['sha256']
            requested=DocType(spec['requested_type']);req=next((r for r in checklist if r.upload and r.doc_type==requested),None)
            row={**spec,'app':app,'applicable':req is not None,'status':'NOT_ASSESSED'}
            started=time.perf_counter()
            try:
                if req and app=='youth' and spec['family']=='receipt':
                    def never_read(*args):
                        raise AssertionError('manual receipt policy must not call the reader')
                    ocr,result=assess_upload(path,req,identity=Identity(NAME,date.fromisoformat(BIRTH)),
                                             checklist=checklist,reader=never_read)
                    row['reader_calls']=0
                    row['production_manual_policy']=True
                else:
                    ocr=read_document(str(path),requested)
                    row['reader_calls']=1
                row.update(fields=ocr.fields,detected=str(ocr.detected_doc_type) if ocr.detected_doc_type else None,
                           confidence=ocr.confidence,fallback=ocr.fallback_reason,engine=ocr.engine,tier=ocr.tier,
                           ocr_issue_date=str(ocr.issue_date) if ocr.issue_date else None)
                if req and not row.get('production_manual_policy'):
                    _,result=assess_upload(path,req,identity=Identity(NAME,date.fromisoformat(BIRTH)),checklist=checklist,reader=lambda *_:ocr)
                if req:
                    row.update(status=result.status,findings=[{'code':f.code,'message':getattr(f,'message',None)} for f in result.findings])
            except Exception as exc:row['error']={'type':type(exc).__name__,'message':str(exc)}
            row['seconds']=time.perf_counter()-started
            stream.write(json.dumps(row,ensure_ascii=False,default=str)+'\n');stream.flush()
            print(spec['id'],row['status'],round(row['seconds'],3),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('command',choices=['generate','run']);parser.add_argument('--app',choices=['savings-officer','youth']);args=parser.parse_args()
    if args.command=='generate':generate()
    else:run(args.app)
