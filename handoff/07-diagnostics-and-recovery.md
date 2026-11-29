# 07 진단과 복구

[← START HERE](README.md)

officer와 youth의 판독·복구 코드는 같습니다(공통 OCR). 아래 명령은 백엔드 저장소 루트에서 실행합니다.

## 1. 서버 상태: `GET /api/health`

```bash
curl -s http://127.0.0.1:8000/api/health    # youth는 8010
```

`{"status": "ok", "ocr": {...}}`. 문서·경로 정보는 싣지 않고 개수와 상태 이름만 있습니다(`ocr_gate.status`).
서버를 처음 띄우면 작업 프로세스가 모델을 불러오는 동안 `ocr.worker`가 `starting`입니다(검증 기기에서 약 40초). 그 뒤 `idle`.

| 필드 | 뜻 | 볼 때 |
|---|---|---|
| `ocr.mode` | `process`(기본, 판독 작업 프로세스) / `thread`(`OCR_READ_ISOLATION=thread`) | |
| `ocr.worker` | `idle` / `reading` / `starting`(모델 로딩) / `down`(작업 프로세스 없음) / `none`(격리 꺼짐) | `down`이 계속되면 업로드가 모두 '읽지 못함 → 담당자 확인'이 된다. 서버 로그와 모델 파일을 본다 |
| `ocr.worker_restarts`, `ocr.worker_stops`, `ocr.last_stop` | 작업 프로세스를 다시 띄운 횟수, 종료 사유별 횟수(`READ_TIMEOUT` 등), 마지막 종료 | 늘어나면 시한을 넘는 문서·작업 프로세스 비정상 종료가 있다 |
| `ocr.reading`, `ocr.reading_seconds` | 지금 판독 중인가, 몇 초째인가 | 390초(강제 시한, 전북AI를 켜면 응답 대기분이 더해짐) 근처면 곧 종료된다 |
| `ocr.admitted`, `ocr.waiting`, `ocr.max_waiting`, `ocr.queue_wait_seconds` | 받아 둔 업로드 수, 대기 수, 대기 상한(8), 대기 시한(90초) | 대기가 상한이면 새 업로드는 503 `Retry-After` |
| `ocr.host_max_reads` | 같은 호스트의 모든 서버 프로세스를 합친 판독 수(기본 1) | |
| `ocr.aside_worker_restarts` | 판독 외 파일 검사(동의서 표시 확인 등)용 보조 작업 프로세스를 다시 띄운 횟수 | 늘어나면 그 검사가 시한을 넘기거나 죽는다 |

상세: [ocr-execution '상태 확인'](https://github.com/zohijin-k/26-2-savings-officer/blob/main/.trellis/spec/backend/ocr-execution.md).

## 2. 업로드가 왜 503인가

| 상황 | 원인 | 조치 |
|---|---|---|
| 업로드 즉시 503 + `Retry-After` | 판독 대기 8건이 가득 참(파일을 저장하지 않음) | 신청 화면이 안내 후 다시 시도. 잦으면 서버를 늘리기 전에 판독 시간(문서 쪽 수)을 본다 |
| 90초 기다린 뒤 503 | 대기 시한 초과(읽지 않음) | 같음 |
| 저장 단계 503 | SQLite 쓰기 대기(커밋 1초) 초과 | 동시 쓰기 경합. 다시 시도하면 된다 |
| 담당자 API 503 | `.env`의 `OFFICER_PASSWORD`·`OFFICER_SESSION_SECRET` 없음 | `--env-file .env`로 실행 |

## 3. 대체 사유 코드 사전

담당자 화면 서류 상세의 '대체 사유'(`ocr_fallback_reason`)에 나옵니다. 신청자에게는 보이지 않습니다. 여러 개면 ` / `로 이어집니다.

| 코드 | 뜻 | 결과 |
|---|---|---|
| `RENDER_RETRY:<코드>` | 1차 판독이 서식을 정하지 못해 300dpi 렌더링으로 다시 읽음. `<코드>`: `IMAGE_UNCLASSIFIED`, `IMAGE_OCR_EMPTY`, `IMAGE_PREPROCESS_ERROR`, `IMAGE_TEXT_PAGE`, `TEXT_RECLASS_NONE`, `TEXT_RECLASS_DISCARD`, `TEXT_RASTER_CONTENT`(글자층 초본에 그림·숨은 글자·잘린 글자·빈 쪽) | 다시 읽은 결과로 판정. `TEXT_RASTER_CONTENT`는 신뢰도 0.4 이하 → 확인필요 |
| `RENDER_RETRY_FAILED:TEXT_RASTER_CONTENT:<원인>` | 위 다시 읽기를 못 함(`NO_RESULT`, `NOT_ABSTRACT`, `RESOURCE_LIMIT_<코드>`, 예외 클래스) | 신뢰도 0 → 확인필요. 첫 쪽만 읽는 판독으로 돌아가지 않는다 |
| `RENDER_RETRY_FAILED:TEXT_ABSTRACT:<예외>` | 글자층 초본 경로 자체의 오류 | 신뢰도 0 → 확인필요 |
| `RENDER_RETRY_ERROR:<예외>` | 다시 읽기 중 오류, 1차 결과의 쪽표기만 남김 | 확인필요 |
| `RESOURCE_LIMIT:<코드>` | 작업량 한도로 **읽지 않음**: `PAGES`(30쪽 초과), `PAGE_PIXELS`, `DOCUMENT_PIXELS`, `SECONDS`, `READ_TIMEOUT`(390초 강제 시한), `READ_FAILED`(작업 프로세스 종료) | 서류 종류 미판별·신뢰도 0 → 확인필요. 화질 미달 같은 '읽어 보았으나' 판정은 붙지 않는다 |
| `TEXT_NOT_SHOWN:<쪽 수>` | 글자층 글자 중 화면에 보이지 않는 글자가 있는 쪽 수(11-29) | 판독값 유지, 신뢰도 0.4 → 확인필요. 담당자가 원본 화면과 판독값을 견준다 |
| `TEXT_SHOWN_UNCHECKED:<코드>` | 위 확인을 끝내지 못함(`PAGES`, `PAGE_PIXELS`, 예외 클래스) | 신뢰도 0.4 → 확인필요 |
| `<계층>_EXCEPTION:<예외>` | 판독 계층 하나가 예외(예: `LOCALOCR_EXCEPTION:ValueError`) | 다음 계층으로 넘어감 |
| `FIXTURE_DISABLED` | 꺼진 프로세스에 시연 고정 결과가 나옴(있어서는 안 됨) | 결과를 버리고 확인필요 |
| `전북AI …` (한국어 문장) | 전북AI 계층 실패 사유(설정했을 때만) | 로컬 OCR이 이어받음 |

예외 문장은 서류 내용이 섞일 수 있어 남기지 않습니다(클래스 이름만).

서류 판정 사유 코드(`doc_check`의 `PASS/FAIL/NEEDS_REVIEW` 근거, 예: `LOW_OCR_CONFIDENCE`, `ADDRESS_HISTORY_INCOMPLETE`,
`PAGES_INCOMPLETE`, `DOCUMENT_ISSUED_TOO_EARLY`)는 담당자 화면에서 한국어 문구로 묶여 보입니다. `demo/backend/review_reasons.py`에서
코드 → 분류는 `_CODE_CATEGORY`(표에 없는 코드는 `other`), 분류 → 화면 제목·순서는 `CATEGORIES`입니다(`CATEGORIES`는 분류 이름으로 찾는 표라 사유 코드로는
찾을 수 없다). 확인필요인 '누락' 분류는 `MISSING_REVIEW_LABEL`('필수 정보 확인 필요')로 보인다. **사유 코드 하나하나의 뜻은 담당자 API의
`documents[].finding_views[].message`(화면 문구와 같음)가 원본이다** — 위 표는 판독 경로 사유만 다룬다.
규칙: [officer-reason-projection](https://github.com/zohijin-k/26-2-savings-officer/blob/main/.trellis/spec/backend/officer-reason-projection.md).

## 4. 강제 종료 뒤 복구

서버가 판독·저장 중에 강제 종료돼도 다음 기동 때 `upload_journal.recover`가 저널을 근거로 잔여물을 정리합니다
(커밋되지 않은 업로드 파일 삭제, 커밋된 것은 보존, 판단할 수 없으면 감사용으로 남김). 손으로 확인할 때:

```bash
python -m demo.backend.upload_journal --report   # 무엇을 할지 보고만 (JSON)
python -m demo.backend.upload_journal --apply    # 실제 정리 (서버를 끈 상태에서)
```

**대량 삭제(rm, git clean, DB 초기화)로 정리하지 않습니다.** 종료 시점별 상태와 사유 코드(`orphan_removed`, `kept_for_audit`,
`application_busy_kept` 등): [upload-recovery](https://github.com/zohijin-k/26-2-savings-officer/blob/main/.trellis/spec/backend/upload-recovery.md).

## 5. 로그

로깅 설정 파일은 없습니다. uvicorn 기본 로깅으로 표준 출력/오류에 나갑니다. 판독 관련 경고(엔진 대체 사유, 작업량 한도, 연결 끊김,
복구 실패)는 문서 내용 없이 코드·클래스 이름만 남깁니다. 운영 로그 수집·보존 정책은 정해지지 않았습니다([08](08-limitations-and-decisions.md)).

## 6. 자주 보는 증상

| 증상 | 먼저 볼 것 |
|---|---|
| 모든 초본이 확인필요 | 스캔·이미지 초본이면 정상(스캔 안전장치 Phase 1). 글자층 초본이면 대체 사유(`TEXT_RASTER_CONTENT`, `TEXT_NOT_SHOWN`) |
| 모든 서류가 '자동 판독이 되지 않아' | `ENGINE_V2_OCR`, 모델 파일·해시(`verify_models`), `/api/health`의 `worker` |
| 판독이 느림 | 문서 쪽 수, `ocr.reading_seconds`, CPU 코어 수(스레드 자동 결정) |
| youth 영수증이 확인필요 | 정상(수동 검토 정책) |
| 공통 OCR 시험 실패 | 한쪽 저장소만 바꿨거나 manifest를 다시 쓰지 않음 → [02 §4](02-ocr-and-document-ai.md#4-공통-ocr-일치-검사-manifest) |
