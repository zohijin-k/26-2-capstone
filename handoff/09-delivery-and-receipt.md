# 09 전달 자료와 수령 체크리스트

[← START HERE](README.md)

이 문서는 공개 GitHub에 무엇이 있고, 무엇을 GitHub 밖에서 따로 받아야 하는지 구분합니다. **아래 체크리스트의 수령 여부는 기관이
직접 표시합니다.** 2026-12-02 기준 **기관이 수령을 확인한 항목은 없습니다**. 기관이 정할 항목만 모은 체크리스트는 [12](12-institution-decisions.md)(상태 표시: 아래 '상태 표시').

## 상태 표시

| 표시 | 뜻 |
|---|---|
| `TECHNICAL_HANDOFF_READY` | 기술 자료·실행·회귀 재현이 공개 자료만으로 끝났다(독립 재검수 근거가 있다) |
| `RIGHTS_REVIEW_PENDING` | 전달 권리·라이선스 확인이 남았다([10](10-rights-and-licences.md)) |
| `DELIVERY_PENDING` | 기관에 실제 자료를 건네지 않았다 |
| `RECEIVED_AND_CONFIRMED` | 기관 담당자가 실제로 받았다고 확인했다 — **기관 확인이 있을 때만** 쓴다 |

## 1. 공개 GitHub에 있는 것 (통합 저장소 하나에 모두, 원본 세 저장소도 공개로 남아 있음)

| 자료 | 위치 | 비고 |
|---|---|---|
| 소스코드·시험·CI | 통합 저장소 `apps/`(savings-officer·savings-applicant·youth), `scripts/`, `.github/workflows/monorepo-ci.yml` | 원본 SHA·트리는 `apps/SOURCES.json`. 분리 전 코드는 `legacy/`(실행 금지) |
| 설계 문서(spec)·사용 문서 | 각 앱 `apps/*/.trellis/spec/`, `docs/`, README | |
| 이 인수인계 허브 | `handoff/` | |
| 검증 말뭉치 생성기·실행기 | `handoff/verification/`, `scripts/onnx_smoke.sh`·`e2e_smoke.py` | 업로드 따라 하기 표본, 1쪽 글자층 완결성·스캔 합성 초본 생성기, 두 저장소 실제 ONNX 판독·판정 실행기, D9 의존 범위 비교. 출력은 넣지 않았다 — 다시 만든다. 아직 막지 못한 우회 방법을 만드는 생성기는 비공개(R7) |
| OCR 모델 **주소와 SHA-256** | `engine_v2/tools/fetch_own_models.py`, README | 모델 파일 자체는 Git에 없음(`.gitignore`) |
| 합성 시험 자료 | `engine_v2/tests/`, `demo/backend/tests/`, `demo/fixtures/` | 가상 인물·예시 번호만. 실서류·실개인정보 없음(인수인계 조사의 전수 검색) |
| 글꼴 서브셋(Noto, Pretendard GOV) | `apps/*/demo/frontend/src/assets/fonts/` | 고지 확인 필요([10 §4](10-rights-and-licences.md#4-저장소에-들어-있는-자료)) |
| 서식 PDF·로고 **합성 대체본** | `apps/*/demo/fixtures/templates/*.pdf`, `apps/*/demo/frontend/src/assets/brand/*.png` | 공식 서식·로고가 아님(`scripts/make_synthetic_assets.py`). 원본 서식 PDF·HWP·로고는 통합 저장소에 없음 — 원본 저장소에만 있음(R6) |
| youth 작업 기록의 화면 캡처 | 원본 youth 저장소 `.trellis/tasks/**`만(PNG 210개, 약 28.8MB). 통합 저장소에는 없음 | 처리 결정 필요(R9) |

## 2. 공개·공개하지 않을 자료 구분

| 자료 | 지금 | 판단 | 빠진 것 |
|---|---|---|---|
| OCR 모델(PP-OCRv5 det/rec ONNX, 한국어 사전) | 주소·해시만 공개 | 주소·해시 공개 유지. 파일은 공개 저장소에 올리지 않는다 | 가중치 라이선스 표기 직접 확인, 폐쇄망용 오프라인 사본(R4) |
| PyMuPDF(MuPDF) | 필수 의존성 | **결정 필요**: AGPL-3.0 또는 Artifex 상용 | 사용 방침(R3) |
| 프로젝트 자체 라이선스 | 통합·원본 저장소 모두 LICENSE 없음 | **결정 필요** | 권리 확인과 라이선스 결정(R2) |
| 수요기관 서식·공고문·로고 | 원본 세 저장소에 있음. 통합 저장소 작업 트리는 합성 대체본(이력 상태: [10](10-rights-and-licences.md)) | **기관 권리 확인 후 별도 제공 여부 결정** | 재사용 허락(R6) |
| youth 화면 캡처 210개 | 원본 youth 저장소에 있음. 통합 저장소 작업 트리에는 없음(이력 상태: [10](10-rights-and-licences.md)) | **기관 권리 확인 후 별도 제공 여부 결정** | 검토 목록과 판단 기록(R9) |
| 검증 증거(약 830MB) | 개발 기기 비공개 폴더 | 공개하지 않음. 재현에 필요한 생성기·실행기만 공개(§3) | 전달 매체, 전달 전 검토(R7) |
| 11-23 비공개 소스 스냅샷·release-manifest | 개발 기기에 없음 | 전달 불가 | R8 |
| 개발 기기의 로컬 DB·실험 데이터·작업 클론 | 비공개 | 처분 결정 필요 | R10 |
| 비밀값(담당자 비밀번호·세션 키, 전북AI 키) | 저장소에 없음 | 넘기지 않음. 기관이 새로 만든다 | — |

## 3. 검증 증거의 공개·비공개 구분

개발 기기 `demo-runtime/verification-*` 15개 폴더(11-26 ~ 11-30, 링크 제외 832.7MB — 11-30 측정). 내용 종류별로 나눴습니다.

| 내용 | 양(대략) | 공개 | 이유 | 수령자가 재현하는 방법 |
|---|---|---|---|---|
| 합성 말뭉치 생성기·실행 스크립트 | 160개, 2.5MB | **공개**(대표 생성기·실행기를 capstone `handoff/verification/`에 정리) | 팀이 만든 코드, 개인정보 없음 | 그대로 실행 |
| 합성 입력 PDF | 311개, 646.9MB | 비공개 | 크고 다시 만들 수 있다. 일부(11-26 스캔 표본, 11-30 글꼴 사례)는 macOS 시스템 글꼴이 통째로 들어 있어 재배포 조건이 불명확 | 생성기로 다시 만든다(같은 글꼴이 없는 기기에서는 글꼴 사례만 다르게 나온다) |
| 판독·판정 결과(JSONL·JSON) | 358개, 45.6MB | 비공개(요약 수치는 허브 08·이 문서에 옮김) | 합성 내용뿐이지만 절대 경로가 섞였다 | 실행기로 다시 만든다 |
| 실행 기록(log·txt) | 530개, 11.0MB | 비공개 | 개발 기기 경로·사용자 이름 | — |
| 화면 캡처(브라우저·확인용 렌더링) | 813개, 119.4MB | 비공개 | 합성 데모 화면이지만 양이 크고 일부에 주소창·경로 | 06 §3 절차로 직접 본다 |
| 데모 DB 사본 | 6개, 2.0MB | 비공개 | 합성 데모 DB(11-24 사본에는 fixture PASS 행) — 내용 전수 확인 안 함 | 쓰지 않는다(R10) |
| 새 개발자 독립 재검수 기록(11-30) | 로그·화면·보고서 | 비공개(결과는 이 허브에 반영) | 개발 기기 경로 | 06의 절차 자체가 재현 방법 |

전달할 때(R7)는 폴더 단위 SHA-256 목록(`EVIDENCE-SHA256SUMS.txt`)을 함께 건네 수령 측이 대조합니다.

## 4. 수령 체크리스트 R1–R12

공통: 전달 대상 = 청년허브센터 기술 담당(취업지원패키지)·전북특별자치도 담당 부서(두배적금). 담당자는 아직 정해지지 않았습니다.
'수령' 열은 기관이 표시합니다.

| # | 무엇을 | 정확한 위치 | 형식 | 공개 GitHub / 별도 비공개 | 실제 존재 | 해시·버전 | 전달 가능 | 기관 확인 필요 | 아직 전달하지 않은 이유 | 수령 |
|---|---|---|---|---|---|---|---|---|---|---|
| R1 | 통합 저장소 하나(코드·시험·문서·이력, 11-30부터 실행 코드 전체) + 원본 세 저장소(통합 전 이력·PR) | github.com/zohijin-k/26-2-capstone (main). 원본: -savings-officer, -savings-applicant, -youth | GitHub 소유권 이전 또는 기관 조직으로 fork + 관리 권한 | 공개 GitHub | 있음 | 원본 SHA는 `apps/SOURCES.json`, 검증 버전·PR 기록은 [13](13-final-quality-evaluation.md). 수령 시 PR 병합 commit과 `git rev-parse HEAD`를 대조 | 기술적으로 가능 | 기관 GitHub 조직·관리자, 개발 기준 저장소(D13) | 기관 계정 미정, 권리 결정(R2) 전 | ☐ |
| R2 | 프로젝트 라이선스·권리 결정 | — | 결정 문서 | — | 없음(결정 전) | — | 해당 없음 | 팀원·학교·도청·허브센터 | 결정 주체 미정 | ☐ |
| R3 | PyMuPDF 사용 방침 | — | 결정 문서(AGPL 준수/상용/교체) | — | 없음(결정 전) | PyMuPDF 2.1 | 해당 없음 | 기관(법무·정보화) | 결정 전 | ☐ |
| R4 | OCR 모델 3개 오프라인 사본 + upstream LICENSE | 공개 주소(`fetch_own_models.ASSETS`), 개발 기기의 받은 사본 | 파일 3개 + `SHA256SUMS` + Apache-2.0 사본 | 별도(파일), 주소·해시는 공개 | 있음(개발 기기) | det `4d97c44a…`(4,819,576B), rec `cd6e2ea5…`(13,488,748B), dict `a88071c6…`(47,451B) | 가능(가중치 라이선스 표기 확인 후) | 폐쇄망 여부, 가중치 라이선스 확인 | 전달 매체 미정. 인터넷이 되면 `fetch_own_models`로 직접 받으면 된다 | ☐ |
| R5 | 전북AI 접속 정보·이용 조건·개인정보 처리 근거(선택 기능) | 팀에 없음 | 기관 내부 | — | 팀에 없음 | — | 해당 없음(도청이 가진 정보) | 담당 부서, 승인 여부(D8) | 팀이 가진 자료가 아님 | ☐ |
| R6 | 공고문·신청서 원본(HWP·PDF 판), 잘라 낸 서식 PDF, 기관 로고, 재사용 허락 | HWP 원본·잘라 낸 서식 PDF·로고는 원본 세 저장소(`demo/fixtures/templates/`, `demo/frontend/src/assets/brand/`)에만 있고 **통합 저장소에는 넣지 않았다**(합성 대체본 사용). 공고문 PDF 판은 어디에도 없음 | 파일 + 허락 문서 | 원본 저장소(공개) | PDF 판 없음 | 제외 파일의 blob id: `apps/SOURCES.json` | **기관 권리 확인 후 별도 제공 여부 결정** | 도청(두배적금)·허브센터(취업지원패키지) | 원본 보유처가 기관, 허락 미확인 | ☐ |
| R7 | 검증 증거 묶음 | 개발 기기 `demo-runtime/verification-*` 15개 폴더 + E2E 시작·종료 스크립트 | 암호화 압축 + SHA-256 목록, 기관이 정한 매체 | 별도 비공개(생성기·실행기는 공개 §3) | 있음(832.7MB) | `verification-handoff2-20261130/EVIDENCE-SHA256SUMS.txt`(전달 시 동봉) | 검토 후 가능 | 전달 매체, 받을 범위(전체/요약) | 전달 전 경로·개인정보 검토와 시스템 글꼴 PDF 제외가 남음, 매체 미정 | ☐ |
| R8 | 11-23 비공개 release-manifest·소스 스냅샷 | 개발 기기 연결 8개 모두 대상 없음(11-30 확인). USB로 옮겼다는 암호화 보관본 1건은 검증·복원 안 됨, 복구 키 없음 | — | 별도 | **없음(열 수 없음)** | 보관본 SHA-256 기록만 있음 | **불가** | 필요 여부(공개 저장소 이력으로 대신할 수 있는지) | 자료를 열 수 없음 | ☐ |
| R9 | youth 화면 캡처 처리 결정 | 원본 youth 저장소 `.trellis/tasks/**` PNG 210개(통합 저장소에는 넣지 않음) | 결정 문서 | 원본 youth 저장소(공개) | 있음 | 약 28.8MB, blob id: `apps/SOURCES.json` | **기관 권리 확인 후 별도 제공 여부 결정** | 유지·삭제·이력 정리 | 결정 전 | ☐ |
| R10 | 개발 기기 로컬 데이터 처분 결정 | `demo-runtime/`(작업 클론·데모 DB 사본·실행 기록), `전북청년정책-캡스톤/archive/` | 결정 문서 | 별도 | 있음 | DB 사본은 `preserved-db-20261126/SHA256SUMS.txt` | 해당 없음(결정 사항) | 기관 개인정보 담당 | 결정 전 | ☐ |
| R11 | 운영 서버 OS용 의존성 잠금 | — | 잠금 파일 | — | **없음**(macOS arm64 잠금만) | — | 불가(아직 없음) | 운영 OS 결정 | 후임 개발자가 만든다 | ☐ |
| R12 | 실서류 정확도·오탐 검증 자료 | — | 표본·측정 결과 | 비공개(실서류) | **없음** | — | 불가(아직 없음) | 표본 확보 절차(D1·D10의 근거) | 기관 절차로 마련 | ☐ |

## 5. 코드 정리 후보

11-29 인벤토리에서 '사용처 없음'으로 확인된 후보입니다. **지우지 않았습니다.** 정리할 때는 시험·manifest·정책 영향을 확인합니다.

| 후보 | 근거 | 주의 |
|---|---|---|
| applicant `demo/backend`, `engine*`, `demo/fixtures` (보존 사본) | 실행하지 않음. officer와 크게 다름 | **실행 금지**: `/api/officer/*`에 담당자 인증이 없고, fixture가 파일 이름만으로 고정 결과를 낸다. 11-26~11-29 안전장치가 하나도 없다 |
| `legacy/capstone-pre-split/` (분리 전 코드, 태그 `archive/main-before-split`, 11-30 루트에서 옮김) | 같은 성질의 보관본 | 실행 금지 이유 동일. 태그·이력은 보존 |
| officer·youth `pdftext.split_pdf_pages`, `api/documents._upload_merged` | 운영 호출자 없음(슬롯 `auto` 업로드는 400으로 막힘) | 시험이 참조하고 manifest가 해시함 — 지우려면 두 저장소 함께. 다시 연결하려면 판독 차례·격리·저널을 먼저 갖춘다 |
| `demo/fixtures/preview_form_coords.py`(officer·youth) | 참조 0건 | |
| youth 프런트 `CriteriaEditor.tsx`, `FileLink.tsx`, `ManagedProgramWorkspace.tsx`, `NewProgram.tsx`, `api.ts`의 `uploadMerged` | import 0건(동적 import 해당 없음) | |
| `rules/doc_types.confusable_with`, `rules/required_docs.slot_for_doc_type`, officer `payment_paging.shape_adopted` | 참조 0건 | 병합 업로드용 잔재 |
| officer `demo/frontend/src/assets/brand/jb-banner.png` | CSS 주석에만 나옴 | 화면은 `jb-logo.png` |
| officer `demo/backend/tools/delete_application.py` | 이름 참조는 자기 자신뿐 | spec(review-integrity)이 이 도구를 전제 — **유지 권장** |
| `apps/*/dashboard/`(세 앱 같음) | 실행하지 않는 옛 화면 | **지우지 않는다**: `demo/backend/reset.py`가 저장소 루트 표지로 씀 |
| CI workflow의 읽히지 않는 환경변수(`JBAI_ENABLED`, `JBAI_LLM_PROVIDER`, `OFFICER_SUMMARY_PROVIDER`, `ENGINE_V2_OWN_ENABLED`) | 코드가 읽지 않음 | 지워도 동작 같음. 실제 스위치는 `JBAI_ALLOW_REAL_DOCS`, `PROGRAM_LLM_ENABLED` |

파일·폴더 전체 분류(CURRENT / TEST / HISTORICAL / GENERATED / EVIDENCE / KEEP_UNRESOLVED)는 [11 코드·폴더 지도](11-code-and-folder-map.md).

## 6. 인수 확인 절차 (기관 쪽)

1. R1·R4를 받은 뒤 [06](06-run-and-verify.md)의 설치·모델 해시·`--check`·CI 필수 시험을 기관 기기에서 재현한다.
2. 합성 시드로 담당자·신청자 화면을 띄워 업로드 한 건을 끝까지 확인한다.
3. R2·R3·R6의 권리 결정 전에는 서비스를 외부에 배포하지 않는다.
4. [08](08-limitations-and-decisions.md)의 결정 사항 D1~D10의 담당 부서를 정한다.


## 7. 최종 기술 자료 묶음 검수 (실제 전달 전)

청년허브센터 검토용 자료는 현재 통합 저장소의 `apps/` 실행 코드·시험, `scripts/` 실행/검증 명령,
`handoff/01–25`와 `verification/`의 합성 정답·결과다. 배포본이나 실제 수령 자료로 표시하지 않는다.
버전은 전달 후보 checkout의 `git rev-parse HEAD`와 PR/CI 링크로 고정하고, 모델은 `scripts/verify-models.sh`의 세 SHA-256으로 확인한다.
모델 파일·비공개 R7 증거 묶음은 저장소에 자동 동봉되지 않으며 [위 R1–R12 표](#4-수령-체크리스트-r1r12)에서 별도 제공 조건을 확인한다.

최신 실행 결과·최초 실패/수정 후 회귀·현재 수동 시험과 권리 의존 시험의 경계는 [17](17-final-regression-audit.md)에 모았다.
일반 자격확인서 미지원 성명/생일, 통보서의 별도 가입자/가구원 출처는 [02 §7](02-ocr-and-document-ai.md#7-자격확인-서식별-필드-지원-계약)이다.
R6·R9는 현재 트리의 원본 제외와 과거 공개 참조 잔존을 모두 유지한다. 라이선스·기관 서식 제공·D10 영구 정책은 미결이다.
이 문서에 수령 체크를 추가하지 않았고 `RIGHTS_REVIEW_PENDING`·`DELIVERY_PENDING`을 유지한다.

최신 정책 정합성·검증·전달 후보 버전의 관측 범위는 [19](19-final-policy-audit.md)를 따릅니다. 18–19 및 새 검증 폴더에는 검토를 마친 합성 결과·동결 자료가 추가되었습니다. 위 §3의 크기와 비공개 표는 11-30 당시 묶음의 기록이며 이후 전체 증거가 비공개라는 뜻은 아닙니다. R8은 확인된 전달 불가 상태를 유지하며 새 복원·수령을 주장하지 않습니다.

현재 주소이력 판독 경계와 기술 검증은 [20](20-reading-certainty-audit.md), 기관 담당자 회신 양식은 [21](21-institution-decision-request.md)입니다. 위 과거 검증·크기 기록을 현재 결과로 덮어쓰지 않습니다.

2026-12-02 재동기화 후 네 저장소 기준선·PR/CI·파일 동일성·브랜치 보존 목록은
[25 최종 재동기화 인수인계](25-final-resync-handoff.md)를 확인합니다. 실제 전달 소스는 capstone/main이며,
세 분리 저장소는 최신 스냅샷과 개발 이력을 보존합니다. 기관 수령 확인 전까지 `DELIVERY_PENDING`입니다.
