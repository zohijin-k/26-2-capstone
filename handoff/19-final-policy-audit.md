# 19 최종 사업 정책 감사와 전달 기준

[← START HERE](README.md)

이 문서는 이전 감사 시점의 기록입니다. 이후 입증된 주소이력 미확인→미포함 실행 결함의 수정과 현재 동작은 [20](20-reading-certainty-audit.md), 기관 회신은 [21](21-institution-decision-request.md)을 따릅니다.

2026-12-01, 온잇(ON:IT). 시작 원격 main은 `26423701fe5345ec9abbf37f715331e3ff0d046e`이며 [해당 CI](https://github.com/zohijin-k/26-2-capstone/actions/runs/46543193631)는 성공이었다. 이 SHA에서 별도 clone·격리 브랜치를 만들었다. 기존 Git·stash·worktree·태그·최초 실패·증거는 보존했다. 실행 코드의 판정은 변경하지 않았다. 변경한 Python 두 파일은 docstring·주석뿐이며 [실행 AST 대조](verification/policy-final-20261201/executable-equivalence.json)로 확인했다.

## A. youth 주소이력 불일치: 원인과 근거

| 분류 | 확인한 사실 | 처리 |
|---|---|---|
| `DOCUMENTATION_ERROR` | `required_docs._resident_abstract`·USER_GUIDE는 취업패키지에 주소이력 요건이 없다고 확정했으나 코드와 충돌하고 기관 확인도 없었다. 영수증 안내도 실제 수동 검토와 달랐다 | 현재 동작과 미확정 사항을 명시하도록 문서·주석 정정 |
| `POLICY_CONFLICT` | youth `doc_check._check_document`는 초본의 `주소변동내역` 값이 `미포함`·`없음`이면 `MISSING_ADDRESS_HISTORY` FAIL. 사업·OCR 신뢰도 조건이 없다 | 기존 FAIL 유지. 정책표 P3의 미결 상태와 구분하여 기관 질문으로 남김 |
| `INSUFFICIENT_EVIDENCE` | 공식 2026-32·2026-134 공고 2쪽에는 초본·2026-01-01 이후 서류가 명시되어 있으나 최근 5년 주소이력 포함 요건은 확인되지 않았다. 명시 부재는 허용의 증명이 아니다 | 주소이력 불필요·필수 어느 쪽도 확정하지 않음 |
| `IMPLEMENTATION_DEFECT` | 이번 감사에서 정책 판단과 독립적으로 수정할 추가 실행 결함은 입증되지 않았다 | 새 자동 FAIL/완화 규칙을 만들지 않음 |

공식 자료: [도청 상반기 공고 게시](https://www.jeonbuk.go.kr/board/view.jeonbuk?boardId=BBS_0000044&dataSid=656578&menuCd=DOM_000000104006003000&paging=ok&startPage=1), [센터 하반기 접수 안내](https://www.jb2030.or.kr/app/a1_pol_view.html?id=45&offset=0&search=&findvalue=), [완주군 하반기 공고 PDF 첨부](https://youth.wanju.go.kr/board/view.wanju?boardId=BBS_0000001&dataSid=77474&menuCd=DOM_000000114001000000). 두 PDF 전체를 읽고 해당 제출표를 렌더 확인했다. 원본 SHA·다운로드 주소는 [정책 근거 기록](verification/policy-final-20261201/policy-sources.json)에 있다. 공고 원문은 권리 승인 자료로 간주해 새로 배포하지 않는다.

정확한 경로는 `read_document` → `PdfTextOcr/LocalOcr` → `assess_upload` → `check_document` → DB `Document.stage1_status` → 담당자 응답, 제출 시 `to_engine_documents` → `run_stage1`이다. `check_document`의 앞단 유형·판독불가 분기가 조기 반환하면 주소이력 조건까지 도달하지 않을 수 있다. 이 조건에 도달한 초본에서만 아래 결과가 성립한다.

- `미포함`·`없음`: 기본 severity FAIL인 `MISSING_ADDRESS_HISTORY`. D10은 이 FAIL을 완화하지 않는다.
- 필드 미존재·`포함`·`불확실`: 이 사유의 FAIL 없음. 실제 판독 초본은 D10으로 자동 PASS가 보류된다.
- 이력 한 건: 별도 `PAST_ADDRESS_OMISSION_SUSPECTED` REVIEW. 불완전 이력: 별도 `ADDRESS_HISTORY_INCOMPLETE` REVIEW.

중요한 판독 한계: `ocr/pdftext.has_address_history`는 명시 누락 문구뿐 아니라 이력 힌트를 찾지 못한 경우도 false이고, 호출부가 이를 `미포함`으로 저장한다. 따라서 이 값만으로 원본의 실제 누락을 증명하지 못한다. LocalOcr의 한 건·불완전 표 처리와도 다르다. 이 동작의 업무 적용은 정책 결정과 연결되므로 임의로 바꾸지 않았다. `pdftext`의 “공고문 미비 사유”라는 기존 설명도 취업패키지의 정책 근거로 사용해서는 안 된다.

통합 import `4986d3a`에 이미 같은 FAIL이 있었고, 이번 주소이력 문제는 PR #50의 신규 면접일 수정에서 생긴 것이 아니다. 공통 OCR 동기화 P14는 완결성 신호의 기술 동기화이며, 사업별 FAIL 정책을 합칠 권한이 아니다. savings의 불확실 누락 완화 규칙을 youth에 복사하지 않았다. [독립 감사](verification/policy-final-20261201/independent-review.txt), [10개 통제 재현](verification/policy-final-20261201/independent-controlled-address.json)은 실제 판독 정확도 표본과 분리한다.

## B. 기관에 제시할 결정 질문과 영향

청년허브센터 취업지원패키지 담당자에게 다음 질문을 서면 공고·지침 버전과 함께 확인한다.

1. 취업패키지 초본에 필요한 범위는 무엇인가: 현재 주소 확인 / 최근 N년 주소변동 / 전체 이력? 해당 연도·상하반기·지원항목·범용사업 적용 범위는?
2. 원본에 명시적으로 이력이 미포함된 경우 처리: 보완 요청 / 담당자 확인 / 부적합? 근거 조항은?
3. OCR가 이력을 찾지 못한 경우와 원본의 실제 누락을 어떻게 구분하고, 구분할 수 없을 때는 어떤 판정을 적용할 것인가?
4. 기존 `MISSING_ADDRESS_HISTORY` FAIL과 “최근 5년 포함” 재발급 안내를 유지할지, 변경한다면 적용 시점·기존 접수 건 재검토 담당과 범위는?
5. 공식 공고의 신분증 사본·한 PDF 제출을 데모의 온라인 작성·개별 슬롯·통장 첨부로 대체할 수 있는가? 대체를 인정할 업무·개인정보 근거는?

결정 전 현재 판정을 유지한다. 향후 변경은 사업별 명시 요건, 판독 출처·확실성, 신청자 안내, 제출 blocker, DB/API/화면·저장 문서 재사용 경계를 함께 검증해야 한다. 기존 저장 DB를 소급 수정하지 않는다. 주소이력 정책 결정과 D10 해제는 별도이며, 결정 하나로 초본의 잘못된 PASS를 재허용해서는 안 된다.

## C. 필수 증빙 판정 연결 감사

두 사업의 체크리스트 생성·지원 판독기·최종 판정 경계를 전수 읽었다. `audit_requirements.py`로 각 앱의 두 내장 사업·근로유형·기간제·종이동의 분기와 사업장1/2개·기본 지원횟수 상한을 96맥락씩 열거해 `checklist-inventory-{youth,savings}.json`에 기록했다. 임의 개수 사업장·무한한 담당자 정의 공고를 전수 생성했다는 뜻은 아니다. 모든 실제 양식과 임의 문구를 전수 시험했다는 뜻은 아니다. 상세 함수·근거·실행 회귀는 [독립 검토](verification/policy-final-20261201/independent-review.txt)에 있다.

| 검사 | youth | savings |
|---|---|---|
| 필수 서류/항목 누락 | 업로드 슬롯 누락은 제출 blocker. 면접 성명·회사명·면접일 미확인 REVIEW. 응시일은 확실한 부재와 OCR 미확인을 구분 | 공통·근로유형별 필수 슬롯 누락 blocker. NHIS·사업자·일용·4대보험 구조/필수값 미확인 REVIEW |
| 신원 불일치 | 확실한 타인 FAIL, 저신뢰 REVIEW. 초본 신청인과 본문 대상자 구분 | 동일 원칙과 별도 NHIS 가입자·피부양자·가구원 규칙 |
| 날짜 불일치 | 선택 날짜 basis·값에 묶인 신뢰도로 기준일/입력일 검사. 독립 확정 FAIL 유지 | 동일 계약, 고지월·조회기간은 savings 전용 |
| 필수 금액 누락 | 결제영수증은 OCR 제외·원본 수동 REVIEW. 금액 자동 확인을 주장하지 않음 | NHIS 고지금액·산술·월/표 완결성 별도 검증. 미확인 금액은 소득 사실로 재사용 금지 |
| 문서 종류 불일치 | 본문 유형 확실하면 FAIL, 불확실/UNKNOWN REVIEW. 수동 영수증 슬롯은 자동 분류 제외 | 본문 유형 확실 FAIL·불확실 REVIEW. 등록증/등록증명 구분 |
| 페이지 누락 | 초본 확실한 folio 누락/중복 FAIL, 불확실 REVIEW. 면접/응시 쪽 미확인 REVIEW | 공통 초본 경계 + 별도 NHIS 납부표 완결성. 표기 없는 실제 누락을 모두 탐지하지 못함 |
| OCR 미확인 값 | 필수 근거 REVIEW·저장 PASS 재사용 재검증·미확인 fact 차단 | 불확실 facts를 가구원·소득·점수·교차문서 사실로 확정하지 않음 |
| 판독 불가 | 손상·암호 원본 거부/판독불가 FAIL 경계, 자원한도는 문서 전체 REVIEW. 화질 규칙은 사업별 유지 | 별도 저화질 업무 규칙 유지. 부분 OCR 결과로 PASS 금지 |

실제 적용 서류 범위: youth 초본·면접·응시확인서/성적표·사진사본·영수증·담당자 정의 UNKNOWN, savings 초본·납부확인서·자격확인서(일반/통보서)·자격득실·4대보험·일용·사업자등록증명·농업/어업증명·근로계약·종이/전자 행정동의. 신청서·계좌 첨부는 업로드 서류와 구분했다. 사진 내용과 농업/어업·계약 내용은 사업별 지원 경계에 따라 수동 원본 검토다. 자유문 정보성 경고를 일괄 실패로 승격하지 않는다.

## D–G. 안전 회귀·실행·단일 clone

이번 실행 증거는 [검증 폴더](verification/policy-final-20261201/)에 보존한다. `PLAN.txt`는 범위, `full-*.log`는 전체 pytest, `test-all.log`는 로컬 CI 필수 시험·세 프런트·실ONNX, `api-browser.json`·`browser*/results.json`은 실제 합성 API/SQLite·담당자 화면이다. 최종 로컬 검증은 전체 pytest10,253 passed/4 skipped, 첫 환경과 새 의존성 환경의 `test-all --onnx` 각각9/9, HTTP/DB23/23, 실제 API E2E와 youth 담당자3폭 모두 통과했다. savings 담당자도 공식 합성 시드 UI 전용 대조에서 DB/API5문서와 화면3폭·메모·원본·404 검사를 통과했다(`savings-browser*`). 이 시드 대조는 FixtureOcr이므로 실제 OCR·독립 문서 분모에 넣지 않는다. 상세 상태는 같은 폴더의 `RESULTS.json`과 `REPORT.txt`에 기록한다.

평가셋은 합산하지 않는다.

| 셋 | 출처·분모 | 용도 |
|---|---|---|
| 기존 v3 회귀 | 이전 독립 고유PDF23·사업24건, 원본 입력/gold 유지 | 이전 미확정→FAIL youth1건과 독립 날짜 FAIL3건 재검증. 이번 신규 독립 표본 아님 |
| 새 독립 평가 | 별도 agent의 새 합성 PDF12개·사업14건(youth11/savings3), 추론 전 입력·gold·source/model/evaluator 동결 | 위험 PASS0/11, 정상 FAIL0/3, 정상 PASS2/3(나머지 REVIEW), 미확정→FAIL2/6(양사업 같은 초본 바이트 적용) |
| 통제 재현10 | 합성 `OcrResult` 신뢰도2종×주소이력5값 | 정확한 코드 조건 검사. 실ONNX/독립 문서 분모 아님 |
| API/DB·E2E | 위 회귀와 합성 smoke 입력 재사용 | 상태·원본·권한·제출·화면 일치. 추가 독립 문서로 계산 안 함 |

새 평가의 정상 면접 text/실제 ONNX scan은 PASS2/2다. 새 savings 자격통보서 정상1건은 지원하지 못한 셀 배치로 REVIEW이며 정상 자동 PASS로 세지 않는다. 미확정→FAIL은 정상 오FAIL0/3과 다른 분모이고 행정 정당성이 확인된 FAIL로 표현하지 않는다. 새 평가 [보고서](verification/policy-final-20261201/new-independent/REPORT.txt)에 최초 결과와 한계가 있다. 글꼴은 이후 공식 MuPDF 고정 태그의 원본과 정확한 바이트 일치를 확인했으며 [사후 권리 근거](verification/policy-final-20261201/new-independent/FONT-RIGHTS-ADDENDUM.txt)·[해시/출처](verification/policy-final-20261201/new-independent/font-license-verification.json)·[원문 NOTICE](verification/policy-final-20261201/new-independent/DROID-NOTICE.txt)를 별도로 보존했다. 이는 내장 글꼴의 출처·Apache-2.0 고지 확인이며 프로젝트·PyMuPDF·모델·기관 자료 전체의 권리 승인과 구분한다.

공식 실행 소스는 `apps/`에 모두 있다. 다른 소스 저장소 없이 루트 [README](../README.md) → [06 실행](06-run-and-verify.md)의 setup·모델검증·test-all·서버·E2E 순서로 실행한다. `legacy/`와 savings-applicant 보존 백엔드는 실행 금지다. [11 폴더 지도](11-code-and-folder-map.md), [02 처리 흐름](02-ocr-and-document-ai.md), [04 안전장치](04-safety-and-invariants.md), [07 복구](07-diagnostics-and-recovery.md)를 함께 인계한다.

첫 로컬 검증은 격리 소스 clone에서 기존 macOS arm64/CPython3.14/Node26의 해시 잠금 의존성·모델·합성 글꼴을 재사용했다. 이어 `62e6b70` 단일 clone에서 `scripts/setup.sh`로 Python venv2개와 프런트 node_modules3개를 새로 설치했다(기존 폴더 symlink 없음, 양쪽 pip check 통과). 문서의 `fetch-models.sh --from`으로 오프라인 모델을 복사·해시 확인한 뒤 새 독립14사례 입력/상태/raw 필드 일치와 실제 API E2E를 재현했다. 기본 화면 포트5173은 다른 프로젝트가 사용해 공식 서버 스크립트가 정상 거부했고 그 프로세스는 보존했다. 비어 있는 API8000/8010에서 API-only E2E를 수행했다. 첫 clone의 화면3폭 검증과 새 clone의 프런트 빌드/CI 결과는 구분한다. 새 호스트·네트워크 모델 다운로드 재현은 아니다. `single-clone-dependencies.json`·`single-clone-source-equivalence.json`·`single-clone-*` 로그가 이 범위의 근거다. 전체 pytest는 savings5,786/youth4,467 passed·각2 skipped(총10,253 passed/4 skipped)였다. skip은 앱 비적용 기능이며 모델/글꼴 부재는 없다. 기존 `full_pytest.sh`의 20GB 시작 가드를 낮추지 않고, 성공 tmp를 즉시 정리하는 보존된 대체 실행기 `run_full.py`로 실행했다(6GB 중단 조건). 이전 증거는 삭제하지 않았다. CI의 Linux 핵심 경로와 macOS 전체/실ONNX/E2E 범위는 구분한다.

## H–J. 버전·기관 전달

최종 main SHA는 병합 후 실제 GitHub 조회로 외부 전달 영수증에 고정한다. 저장소 안에 미래 병합 SHA를 추정해 넣지 않는다. 수령 측은 `git rev-parse HEAD`·해당 PR/CI·`scripts/verify-models.sh`·증거 SHA 목록을 함께 대조한다. 모델 det `4d97c44a20d30a81aad087d6a396b08f786c4635742afc391f6621f5c6ae78ae`, rec `cd6e2ea50f6943ca7271eb8c56a877a5a90720b7047fe9c41a2e541a25773c9b`, 사전 `a88071c68c01707489baa79ebe0405b7beb5cca229f4fc94cc3ef992328802d7`은 유지했다.

인계 목록: 통합 소스·시험·CI, README·handoff01–19·앱별 spec, 고정 모델 주소/해시·의존성 lock, 합성 생성기·gold·freeze·최초/최종 결과·독립 검토, 최종 버전/CI/해시 영수증, 기관 결정 질문과 R1–R12 표. 모델 파일·별도 R7 자료는 자동 동봉된 것이 아니다.

2026-12-01 재조회에서 [PR #44](https://github.com/zohijin-k/26-2-capstone/pull/44)는 closed/미병합, head `638ea594d45bafd4e3c2f7f4519b568660eeb36c`이며 공개 포크1개가 남아 있다. [14 파일별 감사](14-public-materials-audit.md)의 기존 공개 이력·R6/R9 권리미확정 상태를 유지한다. 이번 재조회가 과거93개 branch 전체 재감사를 뜻하지는 않는다. 현재 트리 원본 제외와 과거 참조 잔존을 구분한다. 프로젝트 LICENSE 없음·PyMuPDF 사용방침·모델 가중치 표기 미확정은 [10](10-rights-and-licences.md), R8 전달 불가는 [09](09-delivery-and-receipt.md)의 확인 상태 그대로다. 새 라이선스·새 R8 복원본을 만들지 않았다.

기술 자료와 합성 재현 준비는 업무 정책 승인·권리 정리·운영 준비와 별개다. 주소이력 정책과 공식 제출방식 차이는 기관 결정이 필요하다. `RIGHTS_REVIEW_PENDING`·`DELIVERY_PENDING`을 유지한다. 기관에 자료를 보내거나 수령 확인을 받지 않았고 실제 배포·운영 DB 작업도 하지 않았다. 실서류 정확도·실제 업무시간 절감은 주장하지 않는다.
