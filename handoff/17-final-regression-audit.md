# 17 최종 회귀 체계와 인수인계 감사

[← START HERE](README.md) · [이전 필드 개선 기록](16-field-quality-improvements.md)

온잇(ON:IT)은 개발 팀명이며 프로젝트명은 전북 청년정책 신청서류 검토 시스템이다.
시작 시 실제 원격 main은 `df86779ee88e23c260c82019b747c9e49c839179`였다.
이 문서의 과거 시험 조사는 기존 검증 자료를 보존한 상태에서 수행했다. 기관 원본 서식·로고를 복원하지 않았으며
D10 주민등록초본 자동 PASS 제한과 사업별 정책을 완화하지 않았다.

## 과거 수동 시험 16개 전수 처리

이전의 [36개 모듈 전수 기록](verification/results/field-quality-20261130/legacy-scenarios.json)은 그대로 보존한다.
당시 종료 0인 모듈은 20개, 종료 1인 모듈은 16개였다. 이번에는 시작 원격 main의 소스를 `git archive`로 별도 추출하고
실패했던 16개를 각각 새 프로세스로 실행했다. 각 모듈 자체의 합성 임시 DB·저장소 격리를 사용하고 외부 OCR·LLM을 껐다.
**16개 모두 종료 코드·통과/실패 수·실패 라벨·예외가 기존 기록과 일치했다.**
이는 기존 실패 원인의 재현이며 새 독립 성능 표본이 아니다. 최종 수정 코드에서도 36개 전체를 다시 실행해 20개 통과/16개 실패와 모든 실패 라벨·예외가 같았다([현재 36개 재실행](verification/results/final-regression-20261130/current-manual36.json)).
코드·원인·현재 CI 대응과 개별 로그/소스 해시는
[16개 분류 JSON](verification/results/final-regression-20261130/legacy-classification.json)에 기록한다.

분류 기준: `CURRENT_REGRESSION`은 이전에 성립한 현재 지원 계약의 새 파손, `ACTUAL_DEFECT`는 기준 버전부터 있더라도 현재 지원 경로가 안전/필드 계약을 위반하는 결함이다.
`OUTDATED_EXPECTATION`은 정책 변경으로 옛 기대가 달라진 경우, `RIGHTS_DEPENDENT`는 원본 서식의 허가·제공이 필요한 전제,
`HISTORICAL_EVIDENCE`는 과거 결과로 보존할 자료를 뜻한다.

분류는 실패 원인별 주 분류 한 개로 센다. `OUTDATED_EXPECTATION` 10개, `RIGHTS_DEPENDENT` 6개다.
`CURRENT_REGRESSION`·`ACTUAL_DEFECT`로 확인된 실패 원인은 이 16개 안에서는 0개다. 시스템 전체 감사에 결함이 없다는 뜻이 아니다.
`HISTORICAL_EVIDENCE`는 16개 모두의 보존 상태이며 주 분류와 중복 합산하지 않는다.

| 앱 | 모듈 | 재현 결과 | 주 분류 | 실패 원인 |
|---|---|---|---|---|
| savings-officer | P2 `run_p2_scenarios` | 52 통과/1 실패 | OUTDATED_EXPECTATION | 글자층 초본의 옛 PASS 기대. D10에 따라 NEEDS_REVIEW |
| youth | P2 `run_p2_scenarios` | 52 통과/1 실패 | OUTDATED_EXPECTATION | 같은 글자층 초본 PASS 기대 |
| savings-officer | P8 `run_p8_localocr_scenarios` | 85 통과/4 실패 | OUTDATED_EXPECTATION | 판독·본인·정상 이력 초본 PASS 4개. 과거 scan guard만 껐으며 D10 보류는 작동 |
| youth | P8 `run_p8_localocr_scenarios` | 85 통과/4 실패 | OUTDATED_EXPECTATION | 같은 초본 PASS 4개 기대 |
| savings-officer | P9 `run_p9_identity_scenarios` | 116 통과/2 실패 | OUTDATED_EXPECTATION | 본인/정상 초본 PASS 2개. 타인·다른 생년월일 확정 FAIL은 통과 |
| youth | P9 `run_p9_identity_scenarios` | 96 통과/2 실패 | OUTDATED_EXPECTATION | 같은 본인/정상 초본 PASS 2개 기대 |
| savings-officer | P15 `run_p15_jbai_scenarios` | 130 통과/1 실패 | OUTDATED_EXPECTATION | 모의 JBAI 연결 실패 뒤 로컬 초본 원판정 PASS 기대. 업로드·대체 사유·비노출 검사는 통과 |
| youth | P15 `run_p15_jbai_scenarios` | 128 통과/1 실패 | OUTDATED_EXPECTATION | 같은 로컬 대체 초본 PASS 기대 |
| savings-officer | P18 `run_p18_applicant_precheck_scenarios` | 182 통과/3 실패 | OUTDATED_EXPECTATION | 완전한 1쪽/2쪽 초본 및 저장 원판정 PASS 기대. 누락·중복 쪽 검사는 통과 |
| youth | P18 `run_p18_applicant_precheck_scenarios` | 179 통과/3 실패 | OUTDATED_EXPECTATION | 같은 완전한 초본 2개 및 API PASS 기대 |
| savings-officer | P7 `run_p7_scenarios` | LookupError | RIGHTS_DEPENDENT | 원본에서 좌표를 재추출하는 첫 단계가 합성 대체본에 없는 `사업명 :` 앵커를 요구 |
| youth | P7 `run_p7_scenarios` | LookupError | RIGHTS_DEPENDENT | 같은 원본 앵커 의존 |
| savings-officer | P14 `run_p14_pdf_forms_scenarios` | AssertionError | RIGHTS_DEPENDENT | 원본 제목·인쇄 글자·표 기하 비교가 서식2 원본 제목 불일치로 중단 |
| youth | P14 `run_p14_pdf_forms_scenarios` | AssertionError | RIGHTS_DEPENDENT | 같은 원본 제목·기하 의존 |
| savings-officer | P16 `run_p16_job_docs_scenarios` | IndexError | RIGHTS_DEPENDENT | 첫 텍스트 면접 합성기의 원본 회사명·소재지·연락처·연도 앵커 검색 중단 |
| youth | P16 `run_p16_job_docs_scenarios` | IndexError | RIGHTS_DEPENDENT | 같은 면접 원본 앵커 의존. 뒤 안전성 시험까지 도달하지 못함 |

D10과 맞지 않는 과거 시험의 기대값은 고치지 않았다. 현재 계약은 두 앱의
`test_resident_auto_pass_hold.py`(모든 실제 판독 경로의 REVIEW, 추출값 유지, 확정 FAIL, 신청/담당자 투영),
`test_resident_scan_guard.py`, `test_p2_resident_uploads.py`, `test_text_abstract_completeness.py`,
`test_mixed_pdf_read_boundary.py`, `test_fixture_ocr_isolation.py`가 합성 자료로 검증한다. 이들은 이미 필수 CI에 포함되어 있다.
P9/P18에서 지켜야 하는 신원·쪽 무결성은 정상 PASS 기대와 분리해서 유지한다.

## 기관 원본에 의존하는 시험과 현재 합성 검증의 경계

현재 [합성 서식 생성기](../scripts/make_synthetic_assets.py)는 공식 서식과 같은 쪽 수·크기에 팀이 만든 입력 좌표만 그린다.
`합성 서식 — 공식 서식 아님` 표시가 있고 기관 원본의 인쇄 제목·본문·회사 라벨·로고를 재현하지 않는다.
따라서 P7/P14의 원본 좌표 재추출·제목 일치·인쇄물과의 충돌 검사를 통과시키도록 합성본을 고치는 것은 부적절하다.
현재 서버의 `demo/backend/forms/render.py:render`는 저장된 JSON 좌표를 읽어 값을 얹으며 원본 앵커 재추출을 호출하지 않는다.
P16의 `engine_v2/tools/make_job_docs.py:interview_official`은 개발용 생성기이고 업로드 판독 경로가 아니다.
원본 템플릿이 없는 현재 상태에서 해당 생성기의 기본 CLI 전체 성공도 주장하지 않는다.

현재 실행 가능한 대체 검증은 다음 범위다.

- `scripts/make_synthetic_assets.py --check`: 세 앱의 대체 서식 24개·로고 3개의 존재, 쪽 수·크기·합성 표시 확인.
- officer `test_officer_forms_access.py`, youth `test_security_access.py`: 실제 합성 PDF 렌더링과 인증·소유권·inline/no-store 경계.
- 두 앱 `engine_v2/tests/test_make_job_docs.py`: 기관 PDF 바이트 없이 직접 작성한 면접 앵커 템플릿으로 합성기→판독기 왕복. 기존 필수 CI에 포함.
- 두 앱의 새 `demo/backend/tests/test_job_issue_provenance.py`: P16의 초기 중단으로 가려졌던 영수증·면접확인서 텍스트 PDF의 발급일 출처를 각각 검증. **결제일·면접일·확인일/기존 `issue_date` 별칭이 있어도 실제 `발급일` 필드가 없으면 REVIEW**이며, 별도로 관측한 발급일 필드를 주면 기존 정상 동작을 유지한다. 두 앱 모두 필수 CI에 추가.
- officer 기존 `test_issue_date_source.py`와 `test_issue_date_never_optional.py`: 라벨/고정 위치의 발급일 출처와 기본 정책의 날짜 필수 조건을 필수 CI에 승격. youth에는 없는 officer 전용 시험 파일을 복사하지 않았다.

이번에 추가·승격한 시험의 로컬 결과는 officer 134 통과, youth 2 통과다. 신규 합성 시험은 기존 정상 동작을 회귀로 고정한 것이며
제품 결함의 수정 전 실패/수정 후 통과 근거로 세지 않는다. 초기 시험 작성 때 `OcrResult.issue_date`를 무조건 `None`으로 기대했던
가정은 기존 이벤트/확인일 별칭 계약과 달라 바로잡았다. 제품의 별칭·추출값·사업 정책은 변경하지 않았다.
기관 원본 자체의 좌표 동등성·인쇄물 충돌·브랜드 사용 허락은 이 합성 시험으로 입증되지 않는다.
R6·R9 공개 이력과 라이선스, 실제 전달·수령 상태는 기존 미결 상태로 남긴다.

## 미확인 보조값의 소비 경로와 최소 수정

숨은 글자층(`TEXT_NOT_SHOWN`), 가시성 미확인(`TEXT_SHOWN_UNCHECKED`), 낮거나 유효하지 않은 신뢰도는
추출을 지우는 조건이 아니라 후속 사실 확정에 쓰지 않는 조건이다. 임계값 .85와 정상 값·좌표·기존 OCR 판정 계약은 유지한다.
현재 저장 행은 `document_fact`에서 신뢰도/가시성 출처를 전달한다. 신뢰도 키 자체 없는 최소 legacy fact의 호환과
실제 저장 행의 누락 신뢰도(None)를 구분하며, 실제 누락·bool·비유한 수는 미확인이다.

| 소비 경로 | 확인한 결함 / 현재 처리 |
|---|---|
| 담당자 원본 검토 | raw `extracted`·bbox·원본 바이트를 보존한다. 기존 값별 미확인 안내도 유지. 정상 필드를 새로 숨기거나 신청인/대상자를 복사하지 않음 |
| 자동 서류 판정 | 기존 신뢰도·쪽 완결성·D10 및 독립 확정 FAIL 유지. 미확인 건강보험 서류로 다른 서류의 가입자/피부양자 관계를 확정하는 INFO/PASS 재사용을 차단 |
| 신청·문서 신원 및 가구 연결 | `assess_nhis_identity`의 관련 서류 묶음과 `qualification_members`의 신청 간 가구 중복 탐지에서 미확인 신원·가구원목록을 제외. 정상 고신뢰도 대조 유지 |
| 새 심사 기록 저장 | `document_fact` → `_run_review` → `build_facts` → `Review.score_json/tiebreak_json`의 미확인 전입일·취업일 확정 사용 차단. 신청서 값에 의한 기존 참고 계산은 출처·원본 확인 필요를 표시 |
| 과거 심사표 응답 | 연결된 거주/근로/소득 항목의 basis에 `미확인 보조값 기반 심사 기록 — 원본 재확인 필요` 추가. 납부확인서가 정상이어도 가구원수의 자격확인서 의존성을 검사. DB 숫자·정렬·기존 담당자 결정·CAS revision은 수정하지 않음 |
| 담당자 요약·후속 제공자 API | 미확인 문서의 facts/OBS 근거를 만들지 않는다. 해당 과거 점수·구간·총점·동점 차원·소득 상태/자격 충족·초과의 재확정을 제외하고 원본 재검토로 표시. payload 해시가 바뀌어 과거 요약 캐시는 재사용되지 않음. youth에는 이 외부 요약 구현 없음 |
| 결과 내보내기 | 현재 활성 PDF `forms.values.BUILDERS`/`api.forms`는 작성·본인인증 입력 기반이며 `Review.score_json`/서식6 builder가 없음. 원본 다운로드는 저장 바이트 반환. 신청자 allowlist 추출 응답은 기존 관찰값 계약을 유지하며 현재 프런트의 자동 본인인증/신청서 채움에는 사용하지 않음 |

과거 저장 스냅샷 전체를 재심사하거나 소급 수정한 것이 아니다. 출처 연결이 없는 과거 외부 사본은 자동 복원하지 못하며 원본 대조가 필요하다.
현재 목록의 점수·정렬과 기존 담당자 결정은 저장 이력이다. 이번 응답 경고를 기관의 원본 확인 완료로 해석하면 안 된다.
글자층과 보이는 글자의 의미 일치를 완전하게 입증하는 기술은 여전히 없고 D10-b는 기관 결정 대기다.

최초 소비자 반례는 기준 main에서 officer 20 실패/1 통과였다. 확대 회귀를 같은 기준 소스에서 실행해
**officer 39 실패/2 통과, youth 32 실패/2 통과**를 확인했다. 새 helper의 존재만 검사하는 1건씩은 기준 실행에서 제외했다.
독립 검수가 발견한 과거 소득의 간접 의존성 반례도 추가로 **수정 전 3 실패 → 수정 후 통과**했다.
최종 신규 회귀는 officer 45개/youth 36개 통과이며, 실제 합성 SQLite에 새 Review를 저장하는 통합 시험을 포함한다.
기존 정상 사실 대조 시험은 고신뢰도 복사본을 명시하고, 기존 낮은 신뢰도 fixture와 새 차단 반례를 함께 보존했다.
관련 기존 소득·근로 예외·신원·무결성·요약 시험까지 최종 293/224개가 통과했다. 모두 합성 회귀이며 실서류 성능 표본이 아니다.

## 검증 실행기가 실패를 놓치던 결함

`verification/run_corpus.sh`는 판독 subprocess가 실패해도 뒤 echo로 성공 종료했다. `scripts/onnx_smoke.sh`는
실제 스캔 행 누락·중복·결과 자체가 바꾼 기대 상태·타인 FAIL의 신원 근거 부재를 통과시킬 수 있었다.
실행 실패를 전파하고, 고정 3건이 중복/누락 없이 존재하며 D10 REVIEW·실제 own 호출·신원 불일치 FAIL을 충족할 때만 성공하도록 고쳤다.
`scripts/tests/test_onnx_smoke_contract.py`는 기존 실행기의 실제 검증 블록을 실행한다. **수정 전 5 실패/1 통과 → 수정 후 6 통과**다.
가짜 실행기 시험을 실제 ONNX 성능 증거로 세지 않으며, 실제 모델 연기 시험은 별도로 실행했다.

## 코드·문서·현재 실행 경계 검수

루트 README·handoff 01–16·실행 스크립트·필수 CI·핵심 판독 주석을 대조했다.
발견한 낡은 D10 PASS 가능 설명, youth 상세의 엔진 표시 설명, engine 시험/신청자 프런트의 CI 범위,
일반 OCR 신뢰도 상한 설명, legacy 성명-only 호환 주석을 실제 코드에 맞췄다. 공통 인터페이스의
'미구현 OCR/항상 성공하는 fixture/옛 3계층' 주석과 측정하지 않은 화면 학습비용 주장도 정정했다.
공통 파일 주석 변경은 양쪽 manifest와 `SOURCES.json`에 반영했으며 OCR 모델은 변경하지 않았다.

지원 통보서와 일반 자격확인서의 필드별 출처/미지원 계약은 [02 §7](02-ocr-and-document-ai.md#7-자격확인-서식별-필드-지원-계약)에 명시했다.
`apps/`의 현재 백엔드/프런트, applicant 보존 백엔드, `legacy/` 실행 금지, 하위 workflow 보존본,
과거 수동 시험과 현재 합성 CI를 구분한다. 원본 앱 README의 서식 앵커 의존 명령도 과거/권리 의존 경로로 안내했다.
원본 저장소·보존 브랜치·9개 archive 태그·PR #44의 이력은 변경하지 않았다.

독립 검수는 소득 간접 의존성 반례까지 보완한 최종 코드를 확인했고, 별도 officer 90개/youth 49개와 루트 회귀 13개를 통과했다.
확정 FAIL·근로 명칭-only 예외·D10·원본 보존을 약화한 변경은 발견되지 않았다.

## 기관에 검토용으로 제공 가능한 자료와 미결

현재 통합 저장소 코드·시험·설계 문서, handoff 01–17, 합성 정답·결과 JSON, 모델 고정 주소·해시,
설치/실행/검증 명령이 검토 가능한 자료다([09 전달 목록](09-delivery-and-receipt.md)). 버전은 전달 후보 checkout SHA와 CI 링크로 고정한다.
모델 자체와 비공개 R7 증거는 별도 제공 조건을 따른다. 복구되지 않은 R8을 있는 자료로 세지 않는다.

R6·R9 원본은 현재 트리에 없지만 통합 전 이력·보존 참조·원본 저장소·확인된 공개 참조에 남아 있다.
PR #44는 이번 읽기 확인에서도 closed/merged=false이며 head `638ea594d45bafd4e3c2f7f4519b568660eeb36c`다.
프로젝트 LICENSE·PyMuPDF 방침·변환 모델 가중치 조건·서식/로고/캡처 권리는 해결 완료 처리하지 않았다.
기관 계정/귀속·공개 참조 처리·운영 OS 잠금·실서류 검증·D10 영구 정책은 [12 결정표](12-institution-decisions.md)를 따른다.
`RIGHTS_REVIEW_PENDING`·`DELIVERY_PENDING`을 유지하고 실제 전달·수령 체크는 비워 둔다. 배포·운영 DB 작업은 수행하지 않았다.


## 최종 검증 명령과 증거 범위

런타임 수정은 `6ba557d7ae0b10a1e1e6f003786d1ff12b7d7113`에 고정했다.
후속 `1b06b42c3ef89ec3e825a5eadfdc8f57e481d588`는 CI 러너의 zsh 설치만 추가한다.
첫 PR CI의 출처 작업은 제품 단언 실패가 아니라 `zsh` 누락으로 실패했다. 실제 실행기의 실패 전파 회귀를 건너뛰지 않고
Ubuntu CI에 의존성을 명시했으며 후속 출처 작업이 통과했다. 프로젝트 런타임 의존성은 추가하지 않았다.

```bash
python3 scripts/check_sources.py
scripts/verify-models.sh
python3 scripts/check_handoff_links.py
python3 -m unittest discover -s scripts/tests -v
scripts/test-all.sh --onnx
scripts/full_pytest.sh all
scripts/run-savings.sh
scripts/run-youth.sh
apps/savings-officer/.venv/bin/python scripts/e2e_smoke.py
scripts/stop.sh
```

이번 로컬 검증은 기존 해시 잠금 venv·프런트 의존성·고정 모델을 링크로 재사용했으며 신규 설치 실험으로 세지 않는다.
실제 모델 3개와 합성 글꼴의 해시는 별도로 확인했다. 전체 pytest는 여유 공간 20GiB 미만인 이 기기에서
제품의 자원 제한을 바꾸지 않고 pytest의 `-o tmp_path_retention_policy=failed`를 사용해 성공 임시 자료를 즉시 정리했다.
알려진 `.run/` basetemp/TMPDIR에서 앱별 직렬 실행하며, 로컬 실행기가 2초마다 6GiB 예비 공간을 감시했다.
기본 제공 `full_pytest.sh`의 시작 20GB/중단 6GB 보호는 유지한다. 모델·글꼴 부족 skip을 통과로 세지 않았다.
독립 검수의 마지막 소득 의존성 보완 중 수집된 초기 officer 전체 시험은 최종 수치로 사용하지 않고, 보완 후 전체를 다시 실행해 아래 최종 수치로 기록했다.

실서버 API E2E는 최종 코드로 시작한 별도 합성 포트 8030/8031에서 실행했다. 브라우저는 5204/5205의 실제 API·로그인·PDF.js canvas를 썼다.
첫 화면 시험은 합성 제출 상태만 준비하고 빈 심사표를 빠뜨려 중단됐고, 이를 명시적으로 준비한 뒤 8개 화면을 모두 검증했다.
이 준비는 제출 정책/실제 접수 완료 검증이 아니다. 가림·정상 원본 해시 일치, 가림 값의 미확인 표시, 정상 표시 유지,
360/1440px 가로 넘침 없음과 pageerror 0건을 확인했다. 합성 서버는 검증 후 종료했다.

현재 증거: [검증 요약](verification/results/final-regression-20261130/verification.json),
[브라우저 관측](verification/results/final-regression-20261130/browser-observations.json),
[로컬 로그 해시](verification/results/final-regression-20261130/evidence-log-hashes.json).
공통 OCR manifest는 `e99bee9c6896892c6d4de64922d062a696d5698e8a14288241d7fa3e1011c033`이며 두 앱이 같고 모델 해시는 기존 그대로다.


### 최종 실행 결과

| 검증 | 결과 |
|---|---|
| officer 전체 pytest, 최종 보완 후 새 프로세스 | **5,763 passed / 2 skipped / 0 failed** |
| youth 전체 pytest, 최종 보완 후 새 프로세스 | **4,417 passed / 2 skipped / 0 failed** |
| 공식 `scripts/test-all.sh --onnx` | 9개 단계 모두 PASS. 필수 backend officer **1,116 passed/2 skip**, youth **989 passed/2 skip** |
| 프런트 3개 | 타입·lint·build 통과. Node officer **77**, youth **153**, applicant **106** 통과 |
| 공통 OCR·모델·출처·합성 자료 | `SOURCES_OK`, `COMMON_OCR_IDENTICAL`, 양쪽 모델 3개와 합성 글꼴/고지 해시 일치, `SYNTHETIC_ASSETS_OK` |
| API·권한·CAS·파일 무결성·복구 | 필수 backend/전체 pytest 통과. 최종 실서버 API E2E 6건 통과 |
| 실제 ONNX | 두 앱×3건: 스캔의 실제 own 호출, 글자층 D10 REVIEW, 타인 신원 확정 FAIL 모두 통과 |
| 실제 Chrome | 두 앱×가림/정상×360/1440px = 8개 화면 통과. API 모의 대체 없음 |
| 과거 수동 모듈 | 36개 중 20 종료0/16 종료1. 이전 집계·실패 라벨·예외와 같음 |
| 집계·실행기·문서 | 루트 unittest **13 통과**; 현재 문서 링크 검사 0실패; diff 검사 통과 |
| 코드/CI 의존성 커밋 GitHub CI | [run 46399390272](https://github.com/zohijin-k/26-2-capstone/actions/runs/46399390272), 6개 체크 모두 SUCCESS |

전체 pytest의 skip은 officer의 검색 문자열/사업 게시 기능 부재 2개, youth의 officer 시드/신청자 투영 기능 부재 2개다.
기관 원본 의존 또는 모델·글꼴 부족을 skip으로 숨긴 결과가 아니다. 최초 officer 전체 5,760 통과 결과는 최종 소득 의존성 회귀 3개가
수집되기 전 결과이므로 위 최종 수치에 사용하지 않았다. 제품의 스레드·시간·메모리·판독 안전 한도는 바꾸지 않았다.

[격리 PR #49](https://github.com/zohijin-k/26-2-capstone/pull/49)의 최종 문서 head도 동일한 필수 CI를 통과한 뒤 병합한다.
최종 merge SHA와 main CI는 PR의 병합 기록/Actions에서 확인한다. 문서 자체의 커밋 SHA를 자기 안에 순환 기입하지 않는다.
기존 원본 저장소·태그·과거 결과는 보존하며, 실제 기관 전달·수령과 운영 승인을 완료 처리하지 않는다.
