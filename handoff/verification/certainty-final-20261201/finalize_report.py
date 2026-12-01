"""Build the local gate report only after all actual outputs pass; no inference."""
from pathlib import Path
import hashlib
import json
import re
import subprocess

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[2]
full_log = sorted((ROOT / '.run').glob('full-pytest-savings-officer-*.log'))[-1]
officer = full_log.read_text()
assert 'exit=0' in officer and 'failed,' not in officer
assert not (BASE / 'full-final-savings-officer.log').exists()
(BASE / 'full-final-savings-officer.log').write_text(officer)
counts = {}
for app, source in [('savings-officer', officer), ('youth', (BASE / 'full-youth.log').read_text())]:
    match = re.search(r'(\d+) passed, (\d+) skipped', source)
    assert match and int(match[2]) == 2
    assert 'synthetic font absent' not in source
    counts[app] = {'passed': int(match[1]), 'skipped': int(match[2])}
for name in ('test-all.log', 'single-clone-test-all.log'):
    lines = (BASE / name).read_text().splitlines()
    assert len([line for line in lines if line.startswith('PASS  ')]) == 9, name
    assert not any(line.startswith('FAIL  ') for line in lines), name
assert 'API_DB_AUTH_AND_BROWSER_OK' in (BASE / 'single-clone-api-run.log').read_text()
assert len(json.loads((BASE / 'browser-green/results.json').read_text())['rows']) == 6
source = json.loads((BASE / 'final-product-source-sha256.json').read_text())
assert all(hashlib.sha256((ROOT / n).read_bytes()).hexdigest() == h for n, h in source.items())
for app, old_name in [('youth', 'youth'), ('savings', 'savings-officer')]:
    old = json.loads((BASE / f'after-prior14-{old_name}.json').read_text())['results']
    new = json.loads((BASE / f'final-prior14-{app}.json').read_text())['results']
    assert [(r['id'], r['status'], r['fields']) for r in old] == [(r['id'], r['status'], r['fields']) for r in new]
    old = json.loads((BASE / f'after-prior24-{app}.json').read_text())['records']
    new = json.loads((BASE / f'final-prior24-{app}.json').read_text())['records']
    assert [(r['id'], r['status'], r['ocr']['fields']) for r in old] == [(r['id'], r['status'], r['ocr']['fields']) for r in new]
result = {'phase': 'LOCAL_VERIFICATION_COMPLETE',
          'start_remote_main': '17f73c1432a71aa59a09000bb3ce9951c14c6a2f',
          'git_head_at_report_before_final_evidence_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
          'pr': 'https://github.com/zohijin-k/26-2-capstone/pull/52',
          'pytest': counts, 'total_passed': sum(r['passed'] for r in counts.values()),
          'total_skipped': 4, 'model_or_font_missing_skips': 0,
          'final_runtime_test_config_files_sha256': len(source),
          'post_full_test_only_sync': json.loads((BASE / 'ci-test-sync-source-equivalence.json').read_text()),
          'regression': json.loads((BASE / 'regression-summary.json').read_text()),
          'ci_bundle': '9/9; same fresh network clone bundle 9/9',
          'http_db_auth': 'PASS; new unknown/explicit4 + existing smoke6 decisions; officer projections match',
          'browser': 'two apps x three widths6; original canvas/error0/unsaved memo/overflow/404 checks PASS',
          'single_clone': 'fresh remote clone, new2venvs/3npm, offline pinned-model copy, same host; actual API+browser PASS',
          'policy': 'Agency decisions pending; no requirements changed',
          'rights': 'RIGHTS_REVIEW_PENDING', 'delivery': 'DELIVERY_PENDING',
          'deployment': False, 'production_db_operations': False}
(BASE / 'RESULTS.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
text = f'''2026-12-01 KST / ON:IT 최종 판독 확실성 감사
공식 저장소: https://github.com/zohijin-k/26-2-capstone
시작 원격 main: 17f73c1432a71aa59a09000bb3ce9951c14c6a2f
PR52: https://github.com/zohijin-k/26-2-capstone/pull/52

1 주소이력 실제 영향과 수정
PdfText has_address_history False가 명시 부재와 힌트 미검출을 합쳤고, 문서 다른
곳의 없음도 부재로 해석했다. _fields raw미포함→doc_check MISSING_ADDRESS_HISTORY
FAIL→저장·담당자 판정으로 이어졌다. 기존 n08 양사업은 신뢰도.9, 명시 부재 없음,
이 사유 하나로 FAIL이었다. LocalOcr의 구조·불확실성 경계와 달랐다.
True/False/None(힌트/국소 명시부재/미확인)을 구분하고 None은 불확실·
HISTORY_NOT_OBSERVED로 보존한다. 신뢰가 부족한 부재 사유만 REVIEW로 보낸다.
전체confidence·사업 요건·독립FAIL·D10 자동PASS제한은 바꾸지 않았다.
최종18경계시험 양사업 GREEN; 원래main 모듈을 메모리에서 복원한 동일시험
RED youth10/officer8. 최초 RED·중간 실패·수정 후 결과를 별도 보존했다.

2 기존 판정과 새 평가
prior14(이전 독립평가의 재실행): PASS2/FAIL5/REVIEW7→2/3/9.
미확정FAIL2/6→0/6, 확정FAIL3/3와 정상PASS2 유지. n08 두 건만 상태변경.
prior24(기존 v3 회귀): PASS4/FAIL7/REVIEW13→4/6/14.
미확정FAIL1/11→0/11, 확정FAIL6/6·정상PASS4 유지. youth r01만 상태변경.
최종 Python동결 재실행의 상태/raw도 첫 수정후 결과와 동일했다.
새 authored controls: 고유PDF8/사업16사례, 각앱 FAIL2/REVIEW6/PASS0.
정상 초본 스캔은 실제ONNX를 호출했으나 표구조 불완전·신뢰도.4의 보수REVIEW다.
정상자동화 성공으로 세지 않는다. 기존 정상 면접 글자층/실제ONNX scan PASS 유지.
세 평가집단·통제·API·UI 분모는 합산하지 않는다. 새 통제는 독립 실서류 표본이 아니다.

3 API·DB·권한·담당자·뷰어
실제 HTTP unknown/explicit4건에서 raw/DB/응답계약 일치, 원본 바이트 일치.
두배적금 주소이력FAIL은 담당자용이므로 신청자 API는 UPLOADED를 유지한다.
재제출 allowlist 코드의 확정FAIL만 REUPLOAD_REQUIRED다. 내부FAIL을 완화하지 않았다.
기존 실제HTTP/ONNX smoke6판정, 교체원본·다른소유자·비로그인·담당자 권한 검사 통과.
youth 미확인 초본을 실제 제출해 담당자/Review에 REVIEW가 유지됨을 확인했다.
savings 화면은 실제 판독 초본1과 Fixture보조4행의 혼합이며 보조행은 OCR분모에서 제외.
탭 왕복 시 파괴된 PDF proxy가 재사용되어 오류문구가 남는 UI결함을 두 번 재현해
기존 URL변경 분기에서 loaded를 비우는 최소수정. 동일 E2E 양사업×3폭6행 GREEN.
원본 canvas·오류0·미저장메모·가로넘침·404 안내 검사, 전후 PNG와 독립검토 보존.

4 전체 검증
savings-officer {counts['savings-officer']['passed']} passed/2 skipped,
youth {counts['youth']['passed']} passed/2 skipped.
합계 {result['total_passed']} passed/4 skipped. skip은 앱 비적용 기능이며 모델·글꼴 skip0.
첫 officer 전체의 구 사유 기대1실패/글꼴3skip 로그도 보존했다. 기대코드만 갱신하고
고정 글꼴/OFL을 검증해 officer 전체를 공식 full_pytest.sh로 다시 통과했다.
공통OCR parity·고정모델·안전스캔·API/DB/권한/CAS CI필수·세프런트 타입/빌드/lint/
Node·실제ONNX 묶음9/9, 루트unittest13/13. 브라우저6행 통과.
새 원격clone의 새venv2/npm3 설치·pip check·모델SHA·묶음9/9·실제API/브라우저 통과.
같은 macOS arm64/CPython3.14/Node26 호스트, 모델은 문서화된 --from 폐쇄망 사본,
브라우저는 설치된 Chromium 캐시를 사용했다. 새 호스트/새 네트워크 모델 다운로드 검증은 아니다.
최초 전체회귀 뒤 실행제품 소스는 그대로이며 시험helper2파일만 실제worker 시작을
기다리도록 강화했다. CI 실패는 outer gate 시작을 실제읽기 시작으로 간주하던 시험
사전조건의 틈과 일치하며, .6초 준비지연으로 같은 실패형태를 독립 재현했다.
사건 당시 스택은 없어 원인을 100% 단정하지 않는다. 같은 지연에서 수정후GREEN,
격리시험 파일 전체 양앱30건씩 재통과. 종료·PID·정리·8초 단언은 유지했다.
검사 완화·무조건재시도·제품 worker 코드변경 없이 원격CI도 다시 확인한다.
최종1627개 runtime/test/config 해시를 별도고정(기존대비1625동일, 시험helper2변경).

5 기관 전달 준비
온잇은 팀명이다. 현재 안내의 과거 운영상태 문자열을 일반 운영 미검증 문장으로
정리했다. 원본 Git·태그·보존 이력·이전 증거는 지우거나 재작성하지 않았다.
기관 요청서 handoff21: youth주소이력, 미확인 처리·과거 건 재검토/보존, 공식제출
대체 승인, D10 수동검토, 프로젝트/PyMuPDF/모델권리, R6/R9·PR44 공개이력,
R8 전달불가, 보존기간, 실제 인증·권한·조직감사 체계. 기술사실과 결정을 분리했다.
R8 링크8개 대상없음을 재확인, 프로젝트LICENSE 없음, PR44 closed/미병합 재확인.
권리 RIGHTS_REVIEW_PENDING, 수령 DELIVERY_PENDING. 배포·운영DB작업·기관전송 없음.
과거raw미포함에는 원인정보가 없어 저장FAIL 일괄정정 없음. 교체업로드는 이전 DB행을
대체하므로 과거 건 처리 전 원본/기존 결과의 별도 보존 방법과 재검토 범위는 기관결정.

6 버전과 최종 영수증
본 문서는 완료한 로컬 검증을 고정한다. 최종 PR head/CI6개·병합main SHA·main CI는
GitHub PR52와 병합 후 별도 인수 영수증에서 확인한다. 기관권리·정책·실제수령과 구분한다.
'''
(BASE / 'REPORT.txt').write_text(text)
print('LOCAL_GATES_COMPLETE', result['total_passed'], 'passed / 4 skipped')
