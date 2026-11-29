# START HERE — 온잇 기술 인수인계 안내

이 폴더는 온잇 팀이 개발한 **전북 청년정책 신청서류 검토 시스템**(OCR·Document AI, 신청자·담당자 시스템)을 이어받는
개발자를 위한 시작점입니다. 코드를 처음 보는 사람이 이 안내만 따라가면 저장소 구조를 이해하고, 합성 데이터로 실행·검증하고,
안전장치가 왜 있는지 알고, 문제가 생겼을 때 어디를 봐야 하는지 찾을 수 있게 하는 것이 목표입니다.

이 시스템은 학교 캡스톤디자인 과제의 결과물입니다. 운영 배포·운영 DB·실서류 정확도 보정은 이 인수인계 범위가 아닙니다
([남은 제한](08-limitations-and-decisions.md)).

## 0. 지금 상태 (2026-11-30)

| 표시 | 상태 |
|---|---|
| `TECHNICAL_HANDOFF_READY` | 기술 문서·실행·회귀 재현을 공개 자료만으로 독립 재검수했다([06](06-run-and-verify.md), 근거는 [09](09-delivery-and-receipt.md)) |
| `RIGHTS_REVIEW_PENDING` | 프로젝트 라이선스, PyMuPDF(AGPL) 방침, 모델 가중치 라이선스, 기관 서식·로고 재사용 허락이 미확정([10](10-rights-and-licences.md)) |
| `DELIVERY_PENDING` | 기관에 자료를 실제로 건네지 않았다(R1–R12 모두 미수령) |
| `RECEIVED_AND_CONFIRMED` | 해당 없음 — 기관 담당자의 수령 확인이 있을 때만 쓴다 |

운영 배포·운영 DB는 이 결과물에 없습니다(`PRODUCTION_NOT_READY`).

## 1. 먼저 읽을 순서 (약 1시간)

| 순서 | 문서 | 알게 되는 것 |
|---|---|---|
| 1 | 이 문서 | 저장소 4개, 기준 버전, 문서 지도 |
| 2 | [01 저장소와 아키텍처](01-repositories-and-architecture.md) | 무엇을 실행하는지, 업로드 한 건이 어떤 과정을 거치는지, 데이터가 어디 저장되는지 |
| 3 | [02 OCR과 Document AI](02-ocr-and-document-ai.md) | 판독 계층, OCR 모델과 해시, 서류별 추출·검증 |
| 4 | [03 두 사업의 판정 정책](03-program-policies.md) | 두배적금과 취업지원패키지(youth)가 어떻게 다른지 |
| 5 | [04 안전장치와 설계 불변식](04-safety-and-invariants.md) | 왜 '확인필요'가 나오는지, 고칠 때 깨면 안 되는 규칙 |
| 6 | [05 API·권한·CAS·무결성](05-api-auth-and-integrity.md) | 접근 통제, 담당자 결정 충돌 방지, 파일·DB 쓰기 순서 |
| 7 | [06 실행과 검증](06-run-and-verify.md) | 설치, 모델 내려받기·해시 확인, 합성 데모, 전체 회귀 |
| 8 | [07 진단과 복구](07-diagnostics-and-recovery.md) | 상태 확인, 사유 코드 사전, 강제 종료 뒤 복구 |
| 9 | [08 남은 제한과 정책 결정](08-limitations-and-decisions.md) | 시스템이 보증하지 않는 것, 결정이 필요한 것 |
| 10 | [09 전달 자료와 수령 체크리스트](09-delivery-and-receipt.md) | 무엇을 어디서 받는지, 무엇이 아직 없는지(R1–R12) |
| 11 | [10 라이선스와 전달 권리](10-rights-and-licences.md) | 프로젝트·의존성·모델·서식의 이용 조건과 미확정 사항 |
| 12 | [11 코드·폴더 지도](11-code-and-folder-map.md) | 무엇이 현재 코드·시험·보존본·생성물·기록인지 |
| 참고 | [verification/](verification/README.md) | 합성 검증 말뭉치 생성기·실제 OCR 실행기(재현용) |

## 2. 저장소 4개

| 저장소 | 역할 | 실행하는가 |
|---|---|---|
| [26-2-savings-officer](https://github.com/zohijin-k/26-2-savings-officer) | 두배적금 **공용 백엔드**(신청자·담당자 API, OCR·Document AI) + 담당자 프런트 | 예 — API 8000, 담당자 화면 5174 |
| [26-2-savings-applicant](https://github.com/zohijin-k/26-2-savings-applicant) | 두배적금 신청자 프런트. 안의 `demo/backend`는 분리 당시의 **보존 사본**(실행하지 않음) | 프런트만 — 5173 (officer API에 연결) |
| [26-2-youth](https://github.com/zohijin-k/26-2-youth) | 취업지원패키지·범용 청년사업의 **독립** 백엔드 + 신청자·담당자 프런트 | 예 — API 8010, 화면 5183 |
| [26-2-capstone](https://github.com/zohijin-k/26-2-capstone) (이 저장소) | 과제 소개, 이 인수인계 허브, 분리 전 코드와 이력 보관 | 아니오 — 분리 전 코드는 최신 엔진이 아님 |

officer와 youth는 **공통 OCR 기술**(PDF 판독 경계, PP-OCRv5 ONNX 판독, 초본 구조 추출, 판독 실행 격리, 업로드 복구 저널)을
바이트 단위로 똑같이 갖고, 사업별 Document AI 판정 규칙은 따로 갖습니다. 공통 부분은 manifest로 지켜집니다
([02 §4](02-ocr-and-document-ai.md#4-공통-ocr-일치-검사-manifest)).

capstone 루트의 `demo/`·`engine*/`·`docs/`는 **분리 전(2026-11 초) 코드와 문서**입니다. 최신 판독·안전장치·정책은 들어 있지 않습니다.
최신 동작은 항상 officer·youth main을 기준으로 봅니다.

## 3. 기준 버전 (이 문서를 쓴 시점의 main)

| 항목 | 값 |
|---|---|
| officer main | `b0aaa52d8e7b6ac9e9428892237a8d44d320212b` |
| youth main | `42644f37bc1c1a2ed458b6f5963c964bda579a44` |
| applicant main | `a4fb1c59a9bcd321744e285111f1014e3b01088c` |
| 공통 OCR manifest (`engine_v2/common_ocr_manifest.json`, officer = youth) | sha256 `d9971e171828adf8c93aa39f89ef1e55fed99e6296d39648958198dc39cc1391` |
| OCR 모델 `det.onnx` | `4d97c44a20d30a81aad087d6a396b08f786c4635742afc391f6621f5c6ae78ae` |
| OCR 모델 `rec.onnx` | `cd6e2ea50f6943ca7271eb8c56a877a5a90720b7047fe9c41a2e541a25773c9b` |
| OCR 사전 `korean_dict.txt` | `a88071c68c01707489baa79ebe0405b7beb5cca229f4fc94cc3ef992328802d7` |
| 검증 환경 | CPython 3.14.6 / macOS 26.6.2 / arm64, Node 26.13.1 / npm 11.20.0 |
| 전체 pytest (위 main 코드, own 모델 있음·합성 글꼴 없음 → 글꼴 시험 3건과 저장소별 해당 없음 2건 skip) | officer `5,675 passed / 5 skipped / 0 failed`, youth `4,338 passed / 5 skipped / 0 failed` (11-30, 회전 쪽 수정 head에서 측정 — 그 뒤 병합은 주석·문서만이고 코드 AST 동일) |

현재 main은 저장소마다 `git ls-remote origin refs/heads/main`으로 다시 확인합니다. 모델 해시는 세 곳이 같아야 합니다:
`engine_v2/tools/fetch_own_models.py`의 `ASSETS`, manifest의 `models`, 내려받은 파일([06 §2](06-run-and-verify.md#2-ocr-모델-내려받기와-해시-확인)).

## 4. 처음 하루에 할 일

1. officer를 설치하고 모델을 내려받아 해시를 확인한다 → [06 §1~2](06-run-and-verify.md).
2. `python -m engine_v2.tools.common_ocr_parity --check`가 `COMMON_OCR_MATCHES_MANIFEST`를 내는지 본다.
3. CI 필수 시험(`.github/ci/backend.py` 목록)을 돌린다 → [06 §4](06-run-and-verify.md#4-회귀-시험).
4. 합성 시드로 담당자 화면을 띄워 신청 한 건을 열어 본다 → [06 §3](06-run-and-verify.md#3-합성-데이터로-실행).
5. [04 안전장치](04-safety-and-invariants.md)의 표를 읽고, 고칠 일이 생기면 해당 행의 spec과 시험부터 본다.

## 5. 자주 나오는 말

| 말 | 뜻 |
|---|---|
| 초본 | 주민등록표 초본(주소 이력이 있는 서류). 두 사업의 핵심 자동 판독 서류 |
| PASS / FAIL / NEEDS_REVIEW | 서류 판정: 적합 / 부적합 / 담당자 확인필요. 신청자에게는 그대로 보이지 않는다(두배적금: `UPLOADED`·`REUPLOAD_REQUIRED`) |
| 글자층 PDF / 스캔 PDF | 글자를 텍스트로 가진 PDF / 글자가 그림뿐인 PDF(OCR로 읽음) |
| 대체 사유(`fallback_reason`) | 판독 경로·안전장치가 남기는 코드. 담당자 화면 전용 ([07 §3](07-diagnostics-and-recovery.md#3-대체-사유-코드-사전)) |
| 공통 OCR / manifest | officer·youth가 똑같이 가져야 하는 판독 코드와 그 블록 해시 목록 |
| 스캔 안전장치 Phase 1 / Phase 2 | 스캔 초본 자동 PASS 금지(지금) / 독립 실서류 표본으로 조건을 충족하면 다시 허용(결정 사항 D1) |
| RC | 11-29에 고정한 기술 기준선(release candidate). 태그는 만들지 않았다 |
| P1–P19, P20 | youth 정책표(phase7)의 행 번호 — officer에만 있던 판정 변경을 youth에 들일지 묻는 항목 |
| O13·Y8·… (capstone README §12) | 11-23 README 정리 작업의 내부 미결 항목 번호. 정의는 공개 저장소에 없다(전달 자료 R8) |
| 두배적금 / 취업지원패키지 / 범용 사업 | officer가 맡는 사업 / youth가 맡는 사업 / youth에서 담당자가 공고문으로 만드는 사업 |

## 6. 문서가 어디에 있는가

- **이 허브(capstone `handoff/`)**: 저장소를 가로지르는 개요·색인·절차. 같은 내용을 다른 저장소에 복사하지 않았습니다.
- **각 소스 저장소의 `.trellis/spec/backend/*.md`**: 안전장치·판독 경계·실행 격리·복구 저널 등의 상세 설계와 '왜'(실측 근거 포함).
  이름은 AI 도우미용 폴더지만 사람이 읽는 설계 문서입니다. 공통 OCR 관련 spec은 officer·youth에 같은 내용으로 있습니다.
- **코드 주석·docstring**: 각 안전장치의 동작·도입 결함·불변식·관련 시험.
- **각 저장소 README·`docs/`**: 그 저장소의 설치·실행·사용 안내.
- 검증 증거(실서버 시나리오·real-ONNX 코퍼스·브라우저 E2E 기록)는 공개 저장소 밖에 있습니다([09](09-delivery-and-receipt.md)).
