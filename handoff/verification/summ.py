"""usage: summ.py RESULT_PREFIX  -> table doc | expect | officer | youth (status, fallback, fields)"""
import json, sys
pre = sys.argv[1]
rows = {}
for repo in ('26-2-savings-officer', '26-2-youth'):
    for line in open(f'{pre}-{repo}.jsonl'):
        r = json.loads(line)
        if r.get('meta'): continue
        v = r.get('verdict', {}); rd = r.get('read', {})
        rows.setdefault(r['doc'], {'expect': r['expect']})[repo] = (v.get('status') or r.get('verdict_error') or r.get('read_error'),
            (rd.get('fallback') or '')[:40], rd.get('fields', {}).get('발급일'), rd.get('fields', {}).get('초본신청인성명'), r['sec'],
            ','.join(c for c, s in v.get('findings', [])))
print('| doc | expect | officer | youth | read fallback | 발급일 / 성명 | sec O | findings O |')
print('|---|---|---|---|---|---|---|---|')
bad = 0
for d, x in sorted(rows.items()):
    o, y = x['26-2-savings-officer'], x['26-2-youth']
    flag = ' **WRONG PASS**' if x['expect'] in ('NO_PASS',) and 'PASS' in (o[0], y[0]) else ''
    flag += ' **LOST PASS**' if x['expect'] == 'PASS_OK' and 'PASS' not in (o[0],) else ''
    bad += bool(flag)
    print(f"| {d[:-4]} | {x['expect']} | {o[0]} | {y[0]} | {o[1]} | {o[2]} / {o[3]} | {o[4]} | {o[5][:60]} |{flag}")
print(f'\nflagged rows: {bad}')
