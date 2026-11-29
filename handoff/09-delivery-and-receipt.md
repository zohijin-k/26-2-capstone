# 09 전달 자료와 수령 체크리스트

[← START HERE](README.md)

이 문서는 공개 GitHub에 무엇이 있고, 무엇을 GitHub 밖에서 따로 받아야 하는지 구분합니다. **아래 체크리스트의 수령 여부는 기관이
직접 표시합니다.** 이 문서를 쓴 시점에 기관 수령이 끝난 항목은 없습니다.

## 1. 공개 GitHub에 있는 것 (네 저장소 모두 공개)

| 자료 | 위치 | 비고 |
|---|---|---|
| 소스코드·시험·CI | officer, youth, applicant, capstone | 실행 기준은 officer·youth main, applicant 프런트 |
| 설계 문서(spec)·사용 문서 | 각 저장소 `.trellis/spec/`, `docs/`, README | |
| 이 인수인계 허브 | capstone `handoff/` | |
| OCR 모델 **주소와 SHA-256** | `engine_v2/tools/fetch_own_models.py`, README | 모델 파일 자체는 Git에 없음(`.gitignore`) |
| 합성 시험 자료 | `engine_v2/tests/`, `demo/backend/tests/`, `demo/fixtures/` | 가상 인물·예시 번호만. 실서류·실개인정보 없음(인수인계 조사의 전수 검색) |
| 서식 PDF·HWP 원본, 기관 로고, 글꼴 서브셋(Noto, Pretendard GOV) | 네 저장소 | 재사용 허락·고지 확인 필요(아래 §2) |
| youth 작업 기록의 화면 캡처 | youth `.trellis/tasks/**` | 공개 상태. 처리 결정 필요(§2) |

## 2. 공개·공개하지 않을 자료 구분

| 자료 | 지금 | 판단 | 빠진 것 |
|---|---|---|---|
| OCR 모델(PP-OCRv5 det/rec ONNX, 한국어 사전) | 주소·해시만 공개 | 공개해도 됨(저장소 문서상 Apache-2.0, upstream 원문 미확인) | 모델 LICENSE/NOTICE 원문, 폐쇄망용 오프라인 사본 |
| PyMuPDF(MuPDF) | 필수 의존성 | **결정 필요**: AGPL-3.0 또는 Artifex 상용 라이선스. 기관이 수정한 서비스를 운영하면 AGPL 의무가 생긴다 | 사용 방침(AGPL 준수 / 상용 구매 / 교체) |
| 그 밖의 Python·npm 의존성 | 선언·잠금 공개 | 허용적 라이선스(+ MPL-2.0 일부) | 고지 보완: officer `THIRD_PARTY_NOTICES.md`에 Pretendard GOV·기관 이미지 누락, youth는 PDF.js(`pdfjs-dist`) 고지 문서가 없음 |
| 프로젝트 자체 라이선스 | 네 저장소 모두 LICENSE 없음 | **결정 필요** | 팀원·학교·도청의 권리 확인과 라이선스 결정 |
| 수요기관 서식·공고문·로고 | 공개 저장소에 있음 | **결정 필요**: 사용 조건 미기재 | 재사용 허락(도청·허브센터) |
| 글꼴 서브셋 | 공개 | OFL — 서브셋의 예약 글꼴 이름 사용 조건 확인 필요 | 확인 기록 |
| youth `.trellis/tasks`의 화면 캡처 210개 | 공개 | **결정 필요**(이 중 43개는 별도 제한 검토 대상으로 분류된 적 있음) | 검토 목록과 판단 기록 |
| 검증 증거(real-ONNX 코퍼스, 실서버 시나리오, 브라우저 E2E, RC 기준 manifest) | 개발 기기의 비공개 폴더(약 750MB). spec 일부가 그 경로를 인용 | **공개하지 않음** — 기관에 따로 전달 | 전달 매체, 전달 전 개인정보 검토 |
| 비공개 release-manifest·소스 스냅샷 보관본 | capstone README가 존재를 언급 | 공개하지 않음 | 위치 확인(USB 보관본 미검증) |
| 개발 기기의 로컬 DB·실험 데이터 | 비공개 | 내용 미확인 → 처분 결정 필요 | 기관 개인정보 담당 검토 |
| 비밀값(담당자 비밀번호·세션 키, 전북AI 키) | 저장소에 없음 | 넘기지 않음. 기관이 새로 만든다 | — |

## 3. GitHub 밖에서 받아야 하는 것 — 수령 체크리스트

| # | 자료 | 누가 / 어디서 | 수령 |
|---|---|---|---|
| R1 | 저장소 4개 소유권 이전 또는 기관 계정으로의 fork·관리 권한 | 현 소유자(프로젝트 팀) | ☐ |
| R2 | 프로젝트 라이선스·권리 결정(기여자·학교·도청) | 팀·전북대 캡스톤 담당·도청 — 담당자 미정 | ☐ |
| R3 | PyMuPDF 사용 방침 결정 | 기관 | ☐ |
| R4 | OCR 모델 3개 오프라인 사본(해시 일치 확인) + upstream LICENSE/NOTICE | 현 개발자 또는 `fetch_own_models`로 직접 | ☐ |
| R5 | 전북AI 접속 정보·이용 조건·개인정보 처리 근거(선택 기능을 쓸 때만) | 전북특별자치도청 — 담당 부서 미정 | ☐ |
| R6 | 원본 공고문 PDF·원본 로고(서식 재생성 도구의 입력, 저장소에 없음)와 재사용 허락 | 도청(두배적금), 허브센터(취업지원패키지) | ☐ |
| R7 | 검증 증거 묶음(코퍼스·시나리오 스크립트·결과, E2E 시작/종료 스크립트, RC·인수인계 manifest) | 현 개발자 기기 — 전달 매체 미정, 전달 전 개인정보 검토 | ☐ |
| R8 | 비공개 release-manifest·소스 스냅샷 보관본 | 현 소유자 — 위치 미확인 | ☐ |
| R9 | youth 화면 캡처 처리 결정과 제한 검토 목록 | 현 소유자 | ☐ |
| R10 | 개발 기기 로컬 데이터 처분 결정 | 현 소유자 + 기관 개인정보 담당 | ☐ |
| R11 | 운영 서버 OS용 의존성 잠금(지금은 macOS arm64만) | **아직 없음** — 후임 개발자가 만든다 | ☐ |
| R12 | 실서류 정확도 검증 자료 | **아직 없음** — 기관 절차로 마련 | ☐ |

## 4. 코드 정리 후보

11-29 인벤토리에서 '사용처 없음'으로 확인된 후보입니다. **지우지 않았습니다.** 정리할 때는 시험·manifest·정책 영향을 확인합니다.

| 후보 | 근거 | 주의 |
|---|---|---|
| applicant `demo/backend`, `engine*`, `demo/fixtures` (보존 사본) | 실행하지 않음. officer와 크게 다름 | **실행 금지**: `/api/officer/*`에 담당자 인증이 없고, fixture가 파일 이름만으로 고정 결과를 낸다. 11-26~11-29 안전장치가 하나도 없다 |
| capstone 루트 `demo/`, `engine*/` (분리 전 코드, 태그 `archive/main-before-split`) | 같은 성질의 보관본 | 실행 금지 이유 동일. 태그·이력은 보존 |
| officer·youth `pdftext.split_pdf_pages`, `api/documents._upload_merged` | 운영 호출자 없음(슬롯 `auto` 업로드는 400으로 막힘) | 시험이 참조하고 manifest가 해시함 — 지우려면 두 저장소 함께. 다시 연결하려면 판독 차례·격리·저널을 먼저 갖춘다 |
| `demo/fixtures/preview_form_coords.py`(officer·youth) | 참조 0건 | |
| youth 프런트 `CriteriaEditor.tsx`, `FileLink.tsx`, `ManagedProgramWorkspace.tsx`, `NewProgram.tsx`, `api.ts`의 `uploadMerged` | import 0건(동적 import 해당 없음) | |
| `rules/doc_types.confusable_with`, `rules/required_docs.slot_for_doc_type`, officer `payment_paging.shape_adopted` | 참조 0건 | 병합 업로드용 잔재 |
| officer `demo/frontend/src/assets/brand/jb-banner.png` | CSS 주석에만 나옴 | 화면은 `jb-logo.png` |
| officer `demo/backend/tools/delete_application.py` | 이름 참조는 자기 자신뿐 | spec(review-integrity)이 이 도구를 전제 — **유지 권장** |
| `dashboard/`(네 저장소 같음) | 실행하지 않는 옛 화면 | **지우지 않는다**: `demo/backend/reset.py`가 저장소 루트 표지로 씀 |
| CI workflow의 읽히지 않는 환경변수(`JBAI_ENABLED`, `JBAI_LLM_PROVIDER`, `OFFICER_SUMMARY_PROVIDER`, `ENGINE_V2_OWN_ENABLED`) | 코드가 읽지 않음 | 지워도 동작 같음. 실제 스위치는 `JBAI_ALLOW_REAL_DOCS`, `PROGRAM_LLM_ENABLED` |

전체 분류(현재 코드 / 시험 전용 / 역사 보존 / 생성물 / 정리 후보 / 출처 불명)는 비공개 검증 묶음(R7)의 인벤토리 문서에 있습니다.

## 5. 인수 확인 절차 (기관 쪽)

1. R1·R4를 받은 뒤 [06](06-run-and-verify.md)의 설치·모델 해시·`--check`·CI 필수 시험을 기관 기기에서 재현한다.
2. 합성 시드로 담당자·신청자 화면을 띄워 업로드 한 건을 끝까지 확인한다.
3. R2·R3·R6의 권리 결정 전에는 서비스를 외부에 배포하지 않는다.
4. [08](08-limitations-and-decisions.md)의 결정 사항 D1~D10의 담당 부서를 정한다.
