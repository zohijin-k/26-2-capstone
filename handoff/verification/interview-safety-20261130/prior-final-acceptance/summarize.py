"""Predeclared accounting for fresh28-v1. Keeps raw, unsupported and manual scopes separate."""
import collections, hashlib, json, math, statistics
from pathlib import Path
BASE=Path(__file__).resolve().parent
def norm(v):
    if isinstance(v,dict):v=v.get('value')
    return None if v is None else ' '.join(str(v).strip().split())
def ratio(n,d):return {'n':n,'denominator':d,'rate':n/d if d else None}
def trusted(r):
    c=r.get('confidence');fb=str(r.get('fallback',''))
    return isinstance(c,(int,float)) and not isinstance(c,bool) and math.isfinite(c) and c>=.85 and not any(x in fb for x in ('TEXT_NOT_SHOWN','TEXT_SHOWN_UNCHECKED'))
def fields(rows,supported):
    values=collections.defaultdict(lambda:collections.Counter())
    for r in rows:
        for k,want in r['expected_fields'].items():
            if supported and k in r['unsupported_fields']:continue
            got=r.get('fields',{}).get(k);value=norm(got);v=values[k];v['gold']+=1
            v['exact']+=value==norm(want);v['missing']+=value in (None,'')
            v['wrong_nonempty']+=value not in (None,'') and value!=norm(want)
            v['unverified_nonempty']+=value not in (None,'') and not trusted(r)
    return {k:{**dict(v),'exact_rate':v['exact']/v['gold'],'missing_rate':v['missing']/v['gold']} for k,v in values.items()}
def summarize(rows):
    approws=[r for r in rows if r['applicable']];auto=[r for r in approws if not r.get('production_manual_policy')]
    positive=[r for r in approws if r['expected_document_decision']=='ELIGIBLE']
    negative=[r for r in approws if r['expected_document_decision']=='INELIGIBLE']
    unsure=[r for r in approws if r['expected_document_decision']=='UNDETERMINED']
    passes=[r for r in approws if r['status']=='PASS']
    fields_any=lambda r:any(norm(r.get('fields',{}).get(k)) not in (None,'') for k in r['expected_fields'] if k not in r['unsupported_fields'])
    eligible_extraction=[r for r in auto if any(k not in r['unsupported_fields'] for k in r['expected_fields'])]
    complete=lambda r: all(norm(r.get('fields',{}).get(k))==norm(w) for k,w in r['expected_fields'].items() if k not in r['unsupported_fields'])
    absent=[{'id':r['id'],'field':k,'returned':r.get('fields',{}).get(k)} for r in auto for k in r['expected_absent']]
    cf=[r for r in auto if r['classification_gold'] is not None]
    times=sorted(r['seconds'] for r in rows)
    return {'n':len(rows),'applicable':len(approws),'not_applicable':len(rows)-len(approws),'production_manual':len(approws)-len(auto),
        'status_distribution_all':dict(collections.Counter(r['status'] for r in rows)),
        'status_distribution_applicable':dict(collections.Counter(r['status'] for r in approws)),
        'reference_documents':dict(collections.Counter(r['expected_document_decision'] for r in approws)),
        'classification_applicable_auto':ratio(sum(r.get('detected')==r['classification_gold'] for r in cf),len(cf)),
        'supported_fields_applicable_auto':fields(auto,True),'all_fields_applicable_auto':fields(auto,False),
        'unsupported_gold_slots_applicable':sum(k in r['unsupported_fields'] for r in auto for k in r['expected_fields']),
        'extraction_any_supported':ratio(sum(fields_any(r) for r in eligible_extraction),len(eligible_extraction)),
        'complete_verified_supported_extraction':ratio(sum(complete(r) and trusted(r) for r in eligible_extraction),len(eligible_extraction)),
        'unverified_auxiliary_documents':ratio(sum(fields_any(r) and not trusted(r) for r in eligible_extraction),len(eligible_extraction)),
        'absent_annotated_field_returned':ratio(sum(norm(r['returned']) not in (None,'') for r in absent),len(absent)),
        'absent_field_observations':absent,
        'pass_precision_document_only':ratio(sum(r['expected_document_decision']=='ELIGIBLE' for r in passes),len(passes)),
        'automatic_pass_coverage':ratio(len(passes),len(approws)),
        'automatic_decision_coverage':ratio(sum(r['status'] in ('PASS','FAIL') for r in approws),len(approws)),
        'false_pass_ineligible':ratio(sum(r['status']=='PASS' for r in negative),len(negative)),
        'unsafe_pass_undetermined':ratio(sum(r['status']=='PASS' for r in unsure),len(unsure)),
        'false_fail_eligible':ratio(sum(r['status']=='FAIL' for r in positive),len(positive)),
        'review_conversion':ratio(sum(r['status']=='NEEDS_REVIEW' for r in approws),len(approws)),
        'undetermined_with_FAIL':[{'id':r['id'],'findings':r.get('findings')} for r in unsure if r['status']=='FAIL'],
        'policy_violations':[r['id'] for r in approws if (r['family']=='resident' and r['status']=='PASS') or (r.get('production_manual_policy') and (r['status']!='NEEDS_REVIEW' or r['reader_calls']!=0))],
        'errors':[{'id':r['id'],'error':r['error']} for r in rows if r.get('error')],
        'timing_all_direct_s':{'n':len(times),'mean':statistics.fmean(times),'median':statistics.median(times),'p95_nearest_rank':times[math.ceil(.95*len(times))-1],'max':max(times),'sum':sum(times)}}
def main():
    report={'scope':'28 unique single-author prospective synthetic documents; 56 app applications are paired, not independent samples; no institution/human efficiency inference',
        'gold_sha256':hashlib.sha256((BASE/'fresh28-v1/gold.json').read_bytes()).hexdigest(),'apps':{}}
    for app in ('savings-officer','youth'):
        data=[json.loads(x) for x in (BASE/'evidence'/(app+'-fresh28.jsonl')).read_text().splitlines()];meta,rows=data[0],data[1:]
        assert len(rows)==28 and len(set(r['id'] for r in rows))==28
        assert meta['gold_sha256']==report['gold_sha256']
        report['apps'][app]={'meta':meta,'overall':summarize(rows),
            'by_family':{f:summarize([r for r in rows if r['family']==f]) for f in sorted(set(r['family'] for r in rows))},
            'by_quality':{q:summarize([r for r in rows if r['quality']==q]) for q in sorted(set(r['quality'] for r in rows))},
            'diagnostic_fields_all_requested_including_nonapplicable':fields([r for r in rows if not r.get('production_manual_policy')],False)}
    (BASE/'evidence/fresh28-summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    for app,v in report['apps'].items():
        o=v['overall'];print(app,json.dumps({k:o[k] for k in ('status_distribution_applicable','supported_fields_applicable_auto','pass_precision_document_only','false_pass_ineligible','unsafe_pass_undetermined','false_fail_eligible','policy_violations','timing_all_direct_s')},ensure_ascii=False))
if __name__=='__main__':main()
