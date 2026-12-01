# 10 라이선스와 전달 권리

[← START HERE](README.md)

**상태: RIGHTS_REVIEW_PENDING.** 이 문서는 2026-11-30에 확인한 **사실**과, 법률 판단이 필요해 **기관·권리자가 정해야 할 것**을 나눠 적습니다.
여기 적은 것은 법률 자문이 아닙니다. 권리가 확인되지 않은 자료는 공개 GitHub에 새로 올리지 않았고, 임의의 LICENSE 파일도 만들지 않았습니다.

## 1. 프로젝트 자체

| 항목 | 확인한 사실 | 기관·권리자가 정할 것 |
|---|---|---|
| LICENSE 파일 | 통합 저장소와 원본 세 저장소 모두 **없음**(`git ls-files`에 LICENSE·COPYING 없음). 통합 때도 만들지 않았다. 각 앱의 `THIRD_PARTY_NOTICES.md`는 제3자 고지일 뿐 프로젝트 라이선스가 아니다 | 프로젝트 라이선스(또는 이용 허락 범위). 정하기 전에는 공개 저장소라도 재사용·수정·재배포 허락이 명시돼 있지 않은 상태다 |
| 기여자 | Git 기록의 작성자 표기 8개(같은 사람의 다른 표기로 보이는 것 포함). 커밋 수(병합 제외): officer 396, youth 373, applicant 243, capstone 214. 기간 2026-08-25 ~ 2026-11-30 | 팀원 각자의 권리 확인, 학교(캡스톤 과제)·수요기관(도청·허브센터) 사이의 결과물 귀속 |
| AI 도구 | 커밋 메시지에 AI 코딩 도구 공동 작성 표기(`Co-Authored-By: Claude`)가 있는 커밋: officer 74, youth 89, applicant 29, capstone 16 | AI 도구로 작성한 부분의 취급(기관 정책이 있으면 그에 따름) |
| 전달 형식 | 개인 GitHub 계정(`zohijin-k`) 소유 공개 저장소. 11-30부터 실행 코드 전체가 통합 저장소 `26-2-capstone`의 `apps/`에 있고, 원본 세 저장소도 남아 있다 | 소유권 이전 또는 기관 계정 fork(R1), 개발 기준 저장소(D13) |

## 2. 실행에 필요한 제3자 구성요소

| 구성요소 | 버전(잠금 파일 기준) | 라이선스 | 확인 근거 | 주의·결정 |
|---|---|---|---|---|
| **PyMuPDF (MuPDF)** | 2.1 | **AGPL-3.0 또는 Artifex 상용 라이선스(이중)** | 설치본 메타데이터 `Dual Licensed - GNU AFFERO GPL 3.0 or Artifex Commercial License`, [PyMuPDF 문서](https://pymupdf.readthedocs.io/en/latest/about.html), [Artifex licensing](https://artifex.com/licensing) | 필수 의존성(PDF 판독·렌더링 전부). Artifex 안내에 따르면 AGPL로 쓰면서 이를 포함한 서비스를 네트워크로 제공하면 그 서비스 소스(수정 포함)를 이용자에게 AGPL로 공개해야 하고, 그럴 수 없으면 상용 라이선스가 필요하다. **방침 결정 R3**(AGPL 준수 / 상용 구매 / 교체). `pymupdf_layout`·`pymupdf4llm`은 PyMuPDF 2.x가 끌어오는 호환용 빈 패키지·도우미이고 이 프로젝트 코드는 import하지 않는다 |
| onnxruntime | 1.31.1 | MIT | 설치본 메타데이터 | 이 빌드에는 Microsoft 원격 측정(1DS telemetry) 구성요소가 들어 있고, 실행하면 `~/Library/Application Support/Microsoft/DeveloperTools/`에 장치 ID 파일을 만든다. 11-30 측정(모델 적재+판독 5회, 14초 동안 소켓 감시)에서는 **네트워크 연결이 관찰되지 않았다**. 운영 전 외부 통신 차단 확인 또는 `onnxruntime.disable_telemetry_events()` 호출 여부를 정한다(외부 전송 정책 D8과 함께) |
| 그 밖의 Python 의존성 | `demo/backend/locks/macos-arm64-py314.txt` | MIT·BSD·Apache-2.0·PSF 등 허용적, certifi는 MPL-2.0 | 설치본 메타데이터 전수(11-30) | 고지 보완: officer `THIRD_PARTY_NOTICES.md`는 대부분 '배포본에서 확인 필요'로 남아 있고 fastapi 버전 표기(0.162.4)가 잠금(0.162.2)과 다르다 |
| 프런트 npm 의존성(실행 시) | react·react-dom 19, pdfjs-dist 5 (+전이 의존성) | MIT 15개, Apache-2.0 1개(pdfjs-dist) | 세 프런트 `package-lock.json` | 개발 도구 쪽에 MPL-2.0 12개(빌드에만 쓰임). youth·applicant에는 PDF.js 고지 문서가 없음(officer는 `PDFJS_NOTICES.md`) |

## 3. OCR 모델과 사전

| 파일 | 출처 | 라이선스 | 확인 상태 |
|---|---|---|---|
| `det.onnx` (PP-OCRv5 mobile det) | RapidOCR v3.10.0 배포(ModelScope) | 코드 저장소는 Apache-2.0([RapidOCR LICENSE](https://github.com/RapidAI/RapidOCR/blob/main/LICENSE)), 원 모델 PaddleOCR도 Apache-2.0 | **가중치 파일 자체의 라이선스 표기는 확인 못 함**(ModelScope 모델 페이지가 자동 조회에 내용을 주지 않음, PaddleOCR v3.3.2 README에 가중치 별도 조건 언급 없음) |
| `rec.onnx` (korean PP-OCRv5 mobile rec) | 같음 | 같음 | 같음 |
| `korean_dict.txt` | PaddleOCR v3.3.2 저장소 파일 | Apache-2.0([LICENSE](https://github.com/PaddlePaddle/PaddleOCR/blob/v3.3.2/LICENSE)) | 저장소 라이선스로 확인 |

- 모델은 Git에 없고 `engine_v2/tools/fetch_own_models.py`가 고정 주소에서 받아 SHA-256을 검사한다(해시: [06 §2](06-run-and-verify.md#2-ocr-모델-내려받기와-해시-확인)).
- **오프라인 사본(R4)** 을 기관에 건넬 때: Apache-2.0 재배포 조건(라이선스 사본 동봉, NOTICE가 있으면 그 내용 유지)을 따른다. 가중치 라이선스를
  모델 페이지에서 사람이 직접 확인해 기록한다.

## 4. 저장소에 들어 있는 자료

| 자료 | 위치 | 확인한 사실 | 정할 것 |
|---|---|---|---|
| 글꼴 서브셋 | 각 앱 `apps/*/demo/frontend/src/assets/fonts/` (Noto Sans KR·Noto Serif KR 서브셋, Pretendard GOV 서브셋) | 각 폴더에 OFL·LICENSE 파일 있음. Pretendard 원 저장소는 SIL OFL 1.1(예약 글꼴 이름 'Pretendard') | 서브셋을 만들며 예약 글꼴 이름을 그대로 쓴 것이 OFL 조건에 맞는지(Noto Sans KR의 'Source' 예약 이름 포함). 서브셋 생성 스크립트는 저장소에 없다 |
| 수요기관 서식·공고 유래 자료 | 원본: 원본 세 저장소의 `demo/fixtures/templates/*.pdf`(공고문에서 잘라 낸 서식 쪽 8개)·`templates/hwp/*.hwp`(원본 HWP 2개). **통합 저장소의 작업 트리에는 넣지 않았다**(`apps/SOURCES.json` `excluded`, 이력 상태는 아래 표). 통합 저장소의 `apps/*/demo/fixtures/templates/*.pdf`는 같은 쪽 수·크기에 팀이 만든 좌표(`form_coords/*.json`)의 칸만 그린 **합성 대체본**(`scripts/make_synthetic_assets.py`, "합성 서식 — 공식 서식 아님" 표시) | `cut_templates.py`가 읽는 공고문 PDF 판은 어디에도 없다. HWP 내려받기는 파일이 없으면 화면에서 숨겨진다 | 도청(두배적금)·허브센터(취업지원패키지)의 재사용 허락 — **기관 권리 확인 후 별도 제공 여부 결정**(R6) |
| 기관 로고 | 원본: 원본 저장소의 `demo/frontend/src/assets/brand/`(`jb-logo.png`, `jb-banner.png`, youth `jbyouthhub-logo.png`) | 사용 조건 기록 없음. **현재 main 작업 트리에는 원본이 없다**. 화면이 쓰는 `jb-logo.png`·`jbyouthhub-logo.png`는 같은 픽셀 크기의 합성 로고("ON:IT 합성 로고"), `jb-banner.png`는 코드가 쓰지 않아 대체본 없음 | 사용 허락 — **기관 권리 확인 후 별도 제공 여부 결정**(R6) |
| youth 작업 기록 화면 캡처 | 원본 youth 저장소 `.trellis/tasks/**` PNG 210개(약 28.8MB) | 원본 저장소에 공개 상태로 남아 있다(지우거나 이력을 바꾸지 않았다). 합성 데모 화면. 그중 43개는 별도 제한 검토 대상으로 분류된 적 있음. **현재 main 작업 트리에는 원본이 없다**(작업 기록 문서의 그림 링크만 깨진다, 실행·시험과 무관) | 유지·삭제·비공개 이전 — **기관 권리 확인 후 별도 제공 여부 결정**(R9) |
| 합성 시험 자료·fixture | `engine_v2/tests/`, `demo/backend/tests/`, `demo/fixtures/` | 가상 인물·예시 번호로 팀이 만든 자료(11-29 전수 검색에서 실서류·실개인정보 없음) | 프로젝트 라이선스(§1)를 따른다 |
| 검증 스크립트 | `handoff/verification/`, `scripts/` | 직접 만든 합성 생성기·실행기. 기존 비공개 PDF·원문 로그는 미포함이며 이번 새 합성 정답·결과 JSON은 `handoff/verification/results/`에 공개 | 프로젝트 라이선스(§1)를 따른다 |

### 권리 미확정 자료(R6·R9)의 이력 상태 (2026-11-30, 정확히)

| 위치 | R6·R9 파일 |
|---|---|
| 지금 main의 작업 트리(`apps/`, `legacy/` 포함) | **없음** — `scripts/check_sources.py`가 매번 확인(제외한 blob 162개 중 현재 트리에 있는 것 0) |
| 통합 PR(#45)이 새로 더한 커밋 | **없음** — 새 커밋이 들여온 제외 blob 0 |
| 통합 **전** capstone 이력(옛 main 커밋, 태그 `archive/*`, 브랜치 `history` (옛 `preserve/capstone-pre-monorepo-20261130`, 동일 SHA)) | R6 10개 — 루트 `demo/fixtures/templates/`의 서식 PDF 8개·HWP 2개. 분리 전부터 있던 것이며, 이력 재작성 금지에 따라 그대로 둠 |
| 대체된 브랜치 `feat/monorepo-20261130`과 PR #44(11-30에 올렸다가 병합하지 않음) | **R6·R9 전부**(제외 blob 162개: 서식 PDF·HWP·로고, youth 화면 캡처 210개) — 이 공개 저장소에 남아 있다. 브랜치 삭제 여부는 소유자 결정(D14). GitHub는 브랜치를 지워도 PR 참조(`refs/pull/44/head`)를 남기므로 완전히 없애려면 GitHub 지원 요청이 필요하다 |
| 원본 세 저장소 | R6·R9 원본 그대로(삭제·이력 변경 없음) |

## 5. 저장소 밖 자료

| 자료 | 확인한 사실 | 정할 것 |
|---|---|---|
| 비공개 검증 증거(약 830MB, 개발 기기) | 합성 문서·실행 기록·화면 캡처·결과. 기록에 개발 기기의 절대 경로·사용자 이름이 들어 있다. 일부 생성 PDF에는 macOS 시스템 글꼴(Apple SD Gothic Neo·AppleGothic·AppleMyungjo)이 통째로 들어 있다 | 공개하지 않는다. 기관 전달 전 개인정보·경로 검토, 시스템 글꼴이 든 PDF는 빼고 생성기로 다시 만들게 한다([09 §3](09-delivery-and-receipt.md#3-검증-증거의-공개비공개-구분)) |
| 11-23 비공개 소스 스냅샷·release-manifest | 개발 기기의 연결 8개가 모두 대상 없음(11-30 확인). 암호화 보관본 1건이 USB로 옮겨졌다는 기록만 있고 검증·복원되지 않았으며 복구 키를 찾지 못했다 | 전달할 수 없는 상태 그대로 둔다(R8) |
| 개발 기기의 로컬 DB·실험 데이터 | 합성 데모 DB 사본(`preserved-db-20261126`, 해시 목록 있음) 등 | 처분 결정(R10) |

## 6. 기관·권리 담당자 확인 사항 (법률 판단 필요)

1. 프로젝트 라이선스와 결과물 귀속(팀원·학교·수요기관) — R2
2. PyMuPDF 사용 방침(AGPL 준수 / 상용 / 교체) — R3
3. PP-OCRv5 가중치의 라이선스 표기 직접 확인과 오프라인 사본 동봉 문서 — R4
4. 공고문 유래 서식·HWP 원본·로고 재사용 허락 — R6 (현재 main 작업 트리에는 원본 없음, 과거 공개 참조에는 남음)
5. youth 화면 캡처 처리 — R9 (현재 main 작업 트리에는 원본 없음, 과거 공개 참조에는 남음)
6. 글꼴 서브셋의 OFL 예약 이름 조건
7. onnxruntime 원격 측정 처리(운영 외부 통신 정책) — D8과 함께

권리 확인과 무관하게 기술 문서·시험·실행 절차는 공개 저장소에서 그대로 쓸 수 있습니다(이 허브 06·07).

최신 파일별 공개 위치와 확인 가능한 포크는 [14 감사](14-public-materials-audit.md)와 [목록](audit/rights-inventory-20261130.json)을 확인합니다.
현재 작업 트리의 제외 상태를 과거 Git 공개 이력의 부재로 설명하지 않습니다.
