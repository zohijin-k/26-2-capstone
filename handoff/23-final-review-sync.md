# 23 최종 담당자 검토 UX·회귀·저장소 동기화

[← 인수인계 시작](README.md)

문서 버전: 2026-12-01 / v1. 개발팀은 **온잇(ON:IT)**이며 서비스명이 아닙니다.
공식 최신 개발 기준은 계속 `26-2-capstone/main`입니다. 이 단계에서는 운영 배포·운영 DB·기관 수령 처리를 하지 않았습니다.

## 재현한 결함과 최소 수정

D10-b 이후 범용 사업 담당자 화면은 실제 API에 성명·생년월일·응시일·발급일 등 보조값이 있어도 화면에 표시하지 않았습니다.
실제 Chromium 360·768·1440px에서 이를 재현했습니다. 서류 카드의 ‘자세히’에 항목별 보조값과 같은 원본을 선택하는 버튼을 추가했습니다.
기존 `fieldDisplay`·`ocrFieldCaution`·`sourceReviewStatus`를 재사용하므로 미확인 값과 PDF 글자층의 한계를 표시하며,
과거 미확인 PASS는 확인 필요로 보이고 독립적인 FAIL은 유지합니다. 체크 지문·Review CAS·선정 조건·판독 정책은 바꾸지 않았습니다.

기존 다른 작업이 5173을 사용 중이었습니다. 다른 서버를 보존하고 공식 스크립트로 재현하기 위해 두배적금 화면 포트만 환경변수로 지정할 수 있게 했습니다.
`APPLICANT_UI_PORT=8273 OFFICER_UI_PORT=8274 scripts/run-savings.sh`; API와 기존 프록시는 8000을 유지합니다.

## 실제 검증과 범위

| 확인 | 결과 |
|---|---|
| officer 전체 pytest | 5,836 passed / 2 skipped |
| youth 전체 pytest | 4,516 passed / 2 skipped |
| 공식 `scripts/test-all.sh --onnx` | 9/9 PASS: 출처·공통 OCR·모델·합성 자산·두 API 핵심 회귀·세 프런트·공통 스타일·실제 ONNX |
| 전체 Node 시험 | officer 79, youth 155, applicant 106; 형식·빌드·lint 통과 |
| 루트 unittest | 13 passed |
| 브라우저 | 기본/역사 원본 9, 문서 전환·메모·404 6, 범용 수정 전후 각 3; 폭 360·768·1440 |
| 공식 단일 clone 실행 | setup·모델 다운로드/해시·두 API와 세 화면 시작·실제 ONNX 합성 업로드·원본·권한·서버 종료 통과 |

전체 pytest의 skip은 각 백엔드에 없는 조회·workspace/서식 기능 두 분기이며, 합성 글꼴을 고정 SHA/OFL 고지와 함께 받아 실제 ONNX 글꼴 시험은 실행했습니다.
디스크 여유가 제한되어 `tmp_path_retention_policy=failed`로 통과 시험 임시 파일을 즉시 정리하고, 앱을 순서대로 실행하며,
6GiB 아래에서는 중단하도록 1초마다 감시했습니다. 이 실행의 독립 잠금·basetemp와 로그를 보존했습니다.
공식 `scripts/full_pytest.sh`의 시작 20GB/중단 6GB 보호는 그대로입니다.

실제 HTTP·새 합성 SQLite에서 신청자 응답의 내부 판정 사유 차단, 신청자별 원본 권한, 교체 후 이전 파일 무효화,
미확인 PDF 자동 PASS 차단과 확정 신원 불일치 FAIL 유지도 확인했습니다.
전체 회귀는 프로세스 격리·자원 한도·Fixture 기본 비활성·종류/쪽/글자층·면접일·주소이력·사업 정책 분리·CAS·도착 순서·제출 불변·복구 저널을 포함합니다.
새 P0/P1 결함은 확인되지 않았습니다. 첫 검증의 잘못 맞춘 합성 이름으로 난 FAIL과 종료 직후 포트 TIME_WAIT는 검증 준비 문제로 분리해 보존했습니다.

[공개 검증 요약](verification/final-sync-20261201/results.json), [앱 파일·모드·SHA-256](verification/final-sync-20261201/source-files.json).
원본 실행 로그·합성 API/DB 스냅샷·전후 화면은 로컬 비공개 증거 묶음에 보존했으며 개별 저장소로 복사하지 않습니다.
합성 검증만으로 실서류 정확도·위변조 판별·실제 검토 시간 또는 업무량을 확정하지 않습니다.

## 소스·모델 기준과 동기화 순서

Python 3.14.6 / Node 26.13.1 / npm 11.20.0 / Chromium 159.0.8154.6에서 검증했습니다.
공통 OCR manifest SHA-256은 `e8f1aa3d89b14c1bba32ca739c1ce98f575fd6ab3c1999cf6d295bdb58753328`이며 모델 고정값은 [apps/SOURCES.json](../apps/SOURCES.json)의 `models`와 같습니다.
초본과 안전성이 확인되지 않은 비초본 글자층 PDF의 자동 PASS 제한을 유지합니다([22](22-nonresident-pdf-safety.md)).

검증된 capstone PR·main CI 뒤 세 저장소의 현재 원격 main을 `preserve/pre-final-sync-20261201`에 먼저 보존·원격 검증하고,
`apps/savings-officer`·`apps/savings-applicant`·`apps/youth`의 추적 파일만 각 저장소로 내보냅니다.
독립 경로 README·출처 metadata·신청자 CI 이외의 앱 파일·모드·바이트는 동일해야 합니다.
개별 저장소는 최신 코드 스냅샷과 분리 개발 이력 참조용이며 전체 설치·개발 기준은 capstone입니다.
동기화 PR·최종 main·브랜치 정리 결과는 완료 시 이 문서에 이어 기록합니다.

## 권리와 전달

R6/R9 원본은 현재 실행 트리에 새로 추가하지 않습니다. 과거 공개 이력·보존 브랜치·PR #44·포크의 권리 문제는 [14](14-public-materials-audit.md)에 남습니다.
권리 관련 브랜치 삭제로 이 문제가 해결됐다고 표시하지 않습니다. 기존 태그와 개발자 작업·과거 검증 증거를 보존합니다.
R8 전달 불가, 실서류 성능 미검증, 자동 PASS 제한, 담당자 업무량 미측정은 [08](08-limitations-and-decisions.md)·[09](09-delivery-and-receipt.md)·[21](21-institution-decision-request.md)을 유지합니다.
`RIGHTS_REVIEW_PENDING`과 `DELIVERY_PENDING`입니다. 수령 기록 없이 수령 완료 상태를 표시하지 않습니다.

## 독립 저장소 시험 이식성 후속 확인

독립 사본의 첫 전체 시험에서 n08 시험이 Monorepo 상위의 합성 PDF를 찾지 못했고, 최소 재현은 1 failed / 74 passed였습니다.
같은 합성 PDF를 두 앱의 `demo/backend/tests/fixtures/`에 넣어 SHA를 먼저 확인하도록 했습니다.
폴더 이름으로 사업을 고르는 시험도 각 앱의 사업을 명시하도록 바꿨으며 두 주소이력 시험 모듈은 각각 18 passed입니다.
판정·OCR·API 실행 코드는 그대로입니다. 재현 로그와 별도의 6GiB 보호 중단 기록을 보존했고, 최종 독립 전체 회귀는 동기화 기준선 확정 뒤 기록합니다.
