"""Coverage controls from approved synthetic regression builders, not independent samples."""
from pathlib import Path
from dataclasses import asdict
from datetime import date
import argparse, hashlib, json, os, sys, time, resource
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[2]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('mode',choices=['generate','evaluate'])
p.add_argument('--source-root',type=Path,default=ROOT)
p.add_argument('--label',default='fixed')
a=p.parse_args()
os.environ.update(ENGINE_V2_OCR='own',JBAI_ALLOW_REAL_DOCS='false',JBAI_API_KEY='',PROGRAM_LLM_ENABLED='false')
sys.path.insert(0,str(a.source_root/'apps/savings-officer'))
import pymupdf as fitz
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
D=BASE/'supplement'
if a.mode=='generate':
    from engine_v2.tests import nhis_form_samples as nhis, p2_business_samples as biz, p2_payment_samples as payment
    from demo.backend.forms import coords
    D.mkdir(exist_ok=False)
    rows=[]
    for kind,builder,slot,category in [('acquisition',nhis.acquisition_cells,'nhis_acquisition_loss','직장가입자'),
        ('qualification',nhis.qualification_cells,'nhis_qualification','직장가입자'),
        ('insurance',nhis.insurance_portal_cells,'work_proof','직장가입자')]:
        path=D/(kind+'-normal.pdf');nhis.text_pdf(path,builder())
        rows.append(dict(kind=kind,slot=slot,category=category,path=path.name,name=nhis.NAME,birth=nhis.BIRTH))
    for kind,builder,slot,category,name in [('payment',payment.payment,'nhis_payment','직장가입자','가상인'),
        ('business',biz.business,'work_proof','사업소득 사업자',biz.NAME)]:
        cells,size=builder();path=D/(kind+'-normal.pdf');biz.text_pdf(path,cells,size)
        rows.append(dict(kind=kind,slot=slot,category=category,path=path.name,name=name,birth='1990-01-01'))
    # Official synthetic replacement consent template; no institutional original.
    spec=coords.load('서식5');path=D/'consent-normal.pdf'
    with fitz.open(spec.template) as doc:
        page=doc[0]
        for i,line in enumerate(['성명 : 가상인','생년월일 : 1990-01-01']):
            page.insert_text((45,65+20*i),line,fontname='korea',fontsize=10)
        box=fitz.Rect(spec.fields['agree.동의함']['box'])
        page.draw_line(box.tl,box.br,width=1.3);page.draw_line(box.tr,box.bl,width=1.3)
        box=fitz.Rect(spec.fields['signature']['box'])
        page.draw_polyline([box.tl+fitz.Point(3,3),box.br-fitz.Point(3,3),box.tr+fitz.Point(-3,3)],width=2)
        doc.save(path)
    rows.append(dict(kind='consent',slot='admin_info_consent',category='직장가입자',path=path.name,name='가상인',birth='1990-01-01'))
    normal=list(rows)
    for r in normal:
        path=D/(r['kind']+'-hidden.pdf')
        with fitz.open(D/r['path']) as doc:
            for page in doc:
                # An opaque image erases visible required data; render mode 3
                # retains only the source text. Valid same-size high-DPI image.
                import io
                from PIL import Image
                buf=io.BytesIO();Image.new('RGB',(1653,2339),'white').save(buf,format='PNG')
                for xref in page.get_contents():
                    doc.update_stream(xref,b'BT 3 Tr ET\n'+doc.xref_stream(xref))
                page.insert_image(page.rect,stream=buf.getvalue(),overlay=True)
            doc.save(path,deflate=True)
            doc[0].get_pixmap(dpi=72).save(D/(path.stem+'.png'))
        rows.append({**r,'path':path.name,'variant':'hidden'})
    for r in rows:r.update(variant=r.get('variant','normal'),sha256=sha(D/r['path']))
    (D/'gold.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
    (D/'freeze.json').write_text(json.dumps(dict(kind='correlated approved regression coverage controls',
        runner_sha256=sha(Path(__file__)),files={r['path']:r['sha256'] for r in rows}),indent=2)+'\n')
    print('Frozen',len(rows),'supplemental synthetic controls');raise SystemExit()
from demo.backend.ocr import read_document
from demo.backend.rules.identity import Identity
from demo.backend.rules.programs import PROGRAMS
from demo.backend.rules.required_docs import ApplicantDocInput,WorkCategory
from demo.backend.rules.criteria import default_criteria
from demo.backend.api.common import checklist_from_inputs
from demo.backend.upload_assessment import assess_upload
out=D/(a.label+'.json');assert not out.exists()
results=[]
for r in json.loads((D/'gold.json').read_text()):
    path=D/r['path'];assert sha(path)==r['sha256']
    inp=ApplicantDocInput(work_category=WorkCategory(r['category']),paper_admin_consent=r['kind']=='consent')
    req=next(q for q in checklist_from_inputs(PROGRAMS['double_savings'],inp,default_criteria('double_savings'),date(2026,11,22)) if q.slot_key==r['slot'])
    t=time.perf_counter();cpu=time.process_time()
    ocr,verdict=assess_upload(path,req,identity=Identity(r['name'],date.fromisoformat(r['birth'])),
        paper_admin_consent=r['kind']=='consent',reader=read_document)
    results.append({**r,'ocr':asdict(ocr),'status':verdict.status,'findings':[asdict(f) for f in verdict.findings],
        'wall_s':time.perf_counter()-t,'cpu_s':time.process_time()-cpu,
        'process_peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})
    out.write_text(json.dumps(results,ensure_ascii=False,indent=2,default=str)+'\n')
    print(r['path'],verdict.status,ocr.confidence,ocr.engine,verdict.codes,flush=True)
