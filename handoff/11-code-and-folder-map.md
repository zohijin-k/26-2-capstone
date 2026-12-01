# 11 코드·폴더 지도 (분류)

[← START HERE](README.md)

통합 저장소의 폴더와 파일 묶음을 하나의 분류로 나눴습니다(2026-11-30 감사, 같은 날 통합 반영). 앱 안의 파일은 **옮기거나 지우지 않았습니다** —
옛 도구가 참조하는 경로(`dashboard/` 등)를 바꾸면 안전장치가 약해지기 때문입니다. 아래 §1·§2의 경로는 각 앱 폴더(`apps/<앱>/`) 기준입니다.
통합 때 옮긴 것은 통합 전 capstone 루트의 분리 전 코드뿐입니다(`legacy/capstone-pre-split/`, `git mv`).

| 분류 | 뜻 |
|---|---|
| CURRENT | 지금 실행되거나 실행 코드가 import하는 것, 현재 문서 |
| TEST | 시험과 시험 자료 |
| HISTORICAL | 보존한 옛 코드·문서(실행하지 않음) |
| GENERATED | 명령으로 다시 만드는 생성물(아래 '다시 만드는 명령') |
| EVIDENCE | 작업·검증 기록(저장소 안) |
| KEEP_UNRESOLVED | 출처·용도·권리가 정해지지 않아 그대로 두는 것 |

## 1. `apps/savings-officer` (원본 `26-2-savings-officer`) — `apps/youth`도 같은 모양

| 경로 | 분류 | 메모 |
|---|---|---|
| `demo/backend/` (main.py, api/, ocr/, rules/, forms/, ocr_gate.py, ocr_worker.py, upload_journal.py, application_writes.py, review_revision.py, …) | CURRENT | 두배적금 공용 API(8000). youth는 범용 사업·영수증 검토·사업 게시 API가 더 있다(8010) |
| `demo/backend/tests/` | TEST | CI 필수 목록은 `.github/ci/backend.py` |
| `demo/backend/tools/` | CURRENT | 시드·검증·삭제 도구. `delete_application.py`는 호출자가 없지만 spec review-integrity가 전제 — 유지 |
| `demo/backend/locks/macos-arm64-py314.txt` | GENERATED | 검증 환경(CPython 3.14.6/macOS arm64)의 hash 잠금. **만드는 절차가 저장소에 없다** — 다른 OS 잠금은 R11 |
| `demo/frontend/` (src, vite 설정) | CURRENT | 담당자 화면 5174(youth는 신청자·담당자 5183) |
| `demo/frontend/tests/` | TEST | `.github/ci/frontend.mjs` |
| `demo/frontend/package-lock.json` | GENERATED | `npm install` |
| `demo/frontend/src/assets/fonts/` | CURRENT | 글꼴 서브셋 + OFL. 서브셋 생성 스크립트 없음 |
| `demo/frontend/src/assets/brand/` | GENERATED | 통합 저장소: 합성 로고(`scripts/make_synthetic_assets.py`). 원본 기관 로고는 원본 저장소에(R6). `jb-banner.png`는 CSS 주석에만 나와 대체본 없음 |
| `demo/fixtures/*.py` | CURRENT | 서식 좌표·잘라 내기·합성 표본 생성기 |
| `demo/fixtures/templates/*.pdf`, `form_coords/*.json` | GENERATED | 통합 저장소의 서식 PDF는 합성 대체본(`scripts/make_synthetic_assets.py`). 원본 서식 PDF는 원본 저장소에(R6, 입력 공고문 PDF가 없어 `cut_templates`로 다시 만들 수도 없음). 좌표는 `python -m demo.fixtures.build_form_coords`(원본 서식이 있어야 다시 만들 수 있음) |
| `demo/fixtures/templates/hwp/` | KEEP_UNRESOLVED | 통합 저장소에는 `manifest.json`만 있고 HWP 원본은 없다(원본 저장소에, R6). 없으면 HWP 내려받기가 숨겨진다 |
| `demo/fixtures/expected/` | TEST | 시나리오 기대값 |
| `engine/` | CURRENT | v1 판정 엔진, `engine_adapter.py`가 import |
| `engine_v2/` (pipeline, extractors, rules, schemas) | CURRENT | OCR·Document AI |
| `engine_v2/classifier/` | CURRENT | 오프라인 분류 실험(서버 경로 아님) |
| `engine_v2/common_ocr_manifest.json` | GENERATED | `python -m engine_v2.tools.common_ocr_parity --write`(두 저장소) |
| `engine_v2/tools/` | CURRENT | 측정·진단 명령 |
| `engine_v2/tests/` | TEST | 전체는 `full_pytest.sh`. 일부 합성 안전성 시험은 `.github/ci/backend.py`에서 필수 실행 |
| `tools/legacy_audit/` | KEEP_UNRESOLVED | 과거 위험 감사 시제품(합성 전용), 참조 0 |
| `dashboard/` | HISTORICAL | 옛 화면. **옮기거나 지우지 않는다**: `demo/backend/reset.py`의 `REPO_MARKERS`가 저장소 루트 표지로 쓴다(초기화가 저장소를 지우지 않게 하는 안전장치, 시험 없음) |
| `demo_run.py` | HISTORICAL | v1 단독 예제 |
| `docs/DEVELOPMENT.md`, `USER_GUIDE.md`, `review-revision.md`, `db-transaction-locking.md`(youth: + `receipt-manual-review.md`, `phase7-policy-decisions.md`) | CURRENT | |
| `docs/PROJECT_PLAN.md`, `docs/archive/`, `docs/audit/` | HISTORICAL | |
| `docs/scenario-stabilization.md` | EVIDENCE | 11-23 안정화 기록 |
| `.github/` | CURRENT | CI |
| `.trellis/spec/` | CURRENT | 설계 문서(사람이 읽는다) |
| `.trellis/tasks/`, `.trellis/workspace/` | EVIDENCE | 작업 기록. youth 화면 캡처 210개(R9)는 통합 저장소에 넣지 않음(원본 youth 저장소에) |
| `.claude/`, `.trellis/{scripts,agents,workflow.md,config.yaml}`, `AGENTS.md` | GENERATED | Trellis 0.6.17 템플릿(네 저장소 같음), `trellis update` |

## 2. `apps/savings-applicant` (원본 `26-2-savings-applicant`)

| 경로 | 분류 | 메모 |
|---|---|---|
| `demo/frontend/` | CURRENT | **실행하는 유일한 부분**: 신청자 화면 5173 → officer API 8000 |
| `demo/frontend/scripts/` | CURRENT | youth가 원본인 공유 스타일 스크립트의 사본 |
| `demo/frontend/tests/`, `src/**/*.test.ts` | TEST | 루트 통합 CI의 applicant-frontend 작업이 `node --test` 실행 |
| `demo/backend/`, `demo/fixtures/`, `demo/form_numbers.py`, `engine/`, `engine_v2/`, `demo_run.py` | HISTORICAL | 분리 당시 보존 사본. **실행 금지**(담당자 인증 없음, 파일 이름만 보는 fixture, 11-26 이후 안전장치 없음) |
| `.trellis/spec/backend/` | HISTORICAL | 보존 백엔드 설명. 현재 백엔드 spec은 officer |
| `.trellis/spec/frontend/` | CURRENT | 신청자 화면 spec |
| `dashboard/` | HISTORICAL | 보존 백엔드 `reset.py`의 표지 — 유지 |
| `demo/frontend/src/assets/brand/` | GENERATED | 합성 로고(원본은 원본 저장소에, R6) |

## 3. 저장소 루트 (통합 저장소 `26-2-capstone`)

| 경로 | 분류 | 메모 |
|---|---|---|
| `README.md`, `scripts/`, `.github/workflows/monorepo-ci.yml`, `apps/SOURCES.json` | CURRENT | 설치·모델·실행·회귀·출처 검사, 통합 CI, 원본 SHA·트리 기록 |
| `handoff/` | CURRENT | 이 허브. `handoff/verification/`은 공개 검증 생성기·실행기 |
| `apps/*/.github/workflows/` | HISTORICAL | 원본 저장소용 CI 정의. 하위 폴더라 GitHub가 실행하지 않는다(`.github/ci/` 시험 묶음은 통합 CI가 그대로 부른다) |
| `legacy/capstone-pre-split/{demo,engine,engine_v2,demo_run.py,dashboard,docs,.trellis/spec}` | HISTORICAL | 분리 전(2026-11 초) 코드·문서. 태그 `archive/main-before-split` 등 9개, 통합 직전 상태는 브랜치 `history` (옛 `preserve/capstone-pre-monorepo-20261130`, 동일 SHA) |
| `legacy/capstone-pre-split/{docs/phase8-technical-finalization.md,.trellis/tasks,.trellis/workspace}` | EVIDENCE | |
| `.run/` | GENERATED (Git 무시) | scripts의 로그·pid·시험 임시 폴더 |

## 4. 생성물 점검 결과

- 캐시·`.DS_Store`·`node_modules`·빌드 결과·DB·모델 파일이 추적되지 않는다(통합 전 네 저장소 `git ls-files` 전수, 통합 뒤 `scripts/check_sources.py`가 `.env`·DB·키·심볼릭 링크를 매번 확인).
- 1MB 넘는 추적 파일은 `NotoSerifKR-subset.ttf`(1.48MB, 실행용 글꼴) 하나.
- 사고로 들어간 생성물로 보이는 것은 youth `.trellis/tasks/11-16-jbai-schema-check/probe-run1.err`(0바이트, 참조 0) 하나. 작업 기록 폴더 안이라
  지우지 않았다.
- 다시 만들 수 없는 생성물: 원본 서식 PDF(입력 공고문 PDF 없음 — 원본 저장소의 커밋된 파일이 유일한 사본, 통합 저장소에는 합성 대체본), hash 잠금(만드는 절차 없음), 글꼴 서브셋(스크립트 없음).

## 5. 주석 감사 (11-30)

안전장치·핵심 함수 주석을 독립 감사했습니다(목적·입출력, 도입 배경, 불변식, 사업별 차이, 실패·복구 경로, 관련 시험, 코드와 일치, 보존 코드 경고).
찾은 결함 22건(틀림 6, 낡음 7, 꼭 필요한 설명 누락 7, 그 밖의 누락 2 — 시험 이름·저장소 사이 계약) 중 코드와 어긋나거나 오해를 부르는 것을 officer(#63)·youth(#60)·applicant(#28)·capstone의
주석 정리 PR에서 고쳤습니다(코드 동작 변경 없음, 공통 OCR 주석은 두 저장소 같게 + manifest 재생성). 'CI 필수'라고 적힌 주석은 모두
`.github/ci/backend.py` 목록과 맞았습니다.
