"""Repeated local reader benchmark; process warm-up and per-document timing separated.

Run only after other test/server processes finish. Synthetic controls only; no
accuracy/administrative-productivity claim. RSS is process-wide, not allocation.
"""
from pathlib import Path
import argparse,json,os,resource,statistics,sys,time
B=Path(__file__).resolve().parent;R=B.parents[2]
p=argparse.ArgumentParser();p.add_argument('--source-root',type=Path,default=R);p.add_argument('--label',required=True);p.add_argument('--app',choices=['youth','savings-officer'],required=True);a=p.parse_args()
os.environ.update(ENGINE_V2_OCR='own',JBAI_API_KEY='',JBAI_ALLOW_REAL_DOCS='false',PROGRAM_LLM_ENABLED='false')
sys.path.insert(0,str((a.source_root/'apps'/a.app).resolve()))
import psutil
from demo.backend.ocr import read_document
from engine_v2.pipeline.ocr import own
count=[0];recognize=own.recognize

def measured(*args,**kw):count[0]+=1;return recognize(*args,**kw)
own.recognize=measured
if a.app=='youth':
 cases=[B/'independent/inputs'/(k+'-ordinary.pdf') for k in ('interview','exam','transcript')]
 cases.append(B/'independent/inputs/interview-scan.pdf')
else:
 cases=[B/'corrected-coverage'/(k+'-normal.pdf') for k in ('acquisition','qualification','insurance','payment','business')]
 cases += [B/'controls/daily-normal.pdf',B/'consent-issued/consent-normal.pdf']
rows=[];proc=psutil.Process()
for path in cases:
 t=time.perf_counter();warm=read_document(str(path));warm_s=time.perf_counter()-t
 samples=[];rss_start=proc.memory_info().rss;before=count[0]
 for _ in range(7):
  t=time.perf_counter();c=time.process_time();ocr=read_document(str(path))
  samples.append({'wall_s':time.perf_counter()-t,'cpu_s':time.process_time()-c})
 rows.append(dict(path=str(path.relative_to(B)),warm_s=warm_s,engine=ocr.engine,
  wall_median_s=statistics.median(s['wall_s'] for s in samples),cpu_median_s=statistics.median(s['cpu_s'] for s in samples),
  samples=samples,onnx_calls=count[0]-before,rss_after_warm_bytes=rss_start,rss_after_repeats_bytes=proc.memory_info().rss,
  process_peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
D=B/'performance';D.mkdir(exist_ok=True);out=D/(a.label+'-'+a.app+'.json');assert not out.exists();out.write_text(json.dumps(rows,indent=2)+'\n')
print(a.label,a.app,'measured',len(rows),'documents x7 repetitions')
