"""Recheck the preserved partial-history income projection counterexample."""
from pathlib import Path
from copy import deepcopy
import argparse,json,sys,hashlib
BASE=Path(__file__).resolve().parent;ROOT=BASE.parents[3]
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--label',required=True);args=p.parse_args()
dest=BASE/(args.label+'-partial-income.json');assert not dest.exists()
sys.path.insert(0,str(ROOT/'apps/savings-officer'))
from demo.backend.officer_summary import summary_payload
from demo.backend.rules.ocr_trust import project_score_uncertainty
detail=json.loads((BASE/'first-partial-income-projection.json').read_text())['input']
frozen=deepcopy(detail)
projected=project_score_uncertainty(detail['score_sheet'],detail['documents'])
summary=summary_payload(detail)
assert detail==frozen
assert projected['income_status']=='UNDETERMINED'
assert projected['income_percent'] is projected['income_over_limit'] is None
assert summary['score_sheet']['income_status']=='UNDETERMINED'
assert summary['score_sheet']['income_percent'] is None
assert projected['stored_income']['income_status']=='MET'
report={'kind':'adaptive partial historical response regression, not accuracy sample','projected':projected,
  'summary':summary,'input_unchanged':True,'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
dest.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print('PARTIAL_INCOME_REVIEW_OK')
