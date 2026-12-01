"""Read-only built-in checklist inventory, not a document accuracy evaluation."""
import argparse,json,sys
from dataclasses import asdict
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--app',choices=['youth','savings-officer'],required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
root=Path(__file__).resolve().parents[3];sys.path.insert(0,str(root/'apps'/a.app))
from demo.backend.rules.programs import PROGRAMS
from demo.backend.rules.required_docs import ApplicantDocInput,WorkCategory,build_checklist
from demo.backend.rules.subsidy import Selection,SubsidyType,LIMITS
cases=[];unique={}
for program in PROGRAMS.values():
 for category in [None,*WorkCategory]:
  for admin in [False,True]:
   for paper in [False,True]:
    for workplaces in [1,2]:
     selections=[Selection(item,LIMITS[item].max_count) for item in SubsidyType]
     context=ApplicantDocInput(work_category=category,admin_fixed_term=admin,paper_admin_consent=paper,workplace_count=workplaces,subsidy_selections=selections)
     checklist=build_checklist(program,context)
     rows=[asdict(r) for r in checklist]
     for row in rows:unique[json.dumps(row,default=str,ensure_ascii=False,sort_keys=True)]=row
     cases.append({'program':program.code,'context':asdict(context),'requirements':rows})
result={'scope':'All built-in programs and finite work-category/admin/paper branches, workplace1/2, max built-in subsidy counts; excludes infinite custom agency definitions. No OCR, writes or independent document samples.','app':a.app,'contexts':len(cases),'distinct_requirements':len(unique),'distinct_upload_types':sorted({str(r['doc_type']) for r in unique.values() if r['upload']}),'cases':cases}
assert not a.output.exists();a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,default=str)+'\n')
print(a.app,result['contexts'],result['distinct_upload_types'])
