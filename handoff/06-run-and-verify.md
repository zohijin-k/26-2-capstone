# 06 실행과 검증

[← START HERE](README.md)

모든 명령은 **합성 데이터**만 씁니다. 실서류·주민번호·운영 DB를 개발 사본에 넣지 않습니다. 외부 전송 기능(전북AI·LLM)은 꺼 둡니다.
검증 환경: CPython 3.14.6 / macOS 26.6.2 / arm64, Node 26.13.1 / npm 11.20.0. 다른 OS·Python 버전은 미검증입니다.

## 1. 설치 (officer 예시, youth도 같음)

네 저장소를 **같은 상위 폴더에 나란히** 받습니다(공통 OCR 비교 `--compare ../26-2-youth`, 검증 스크립트가 이 배치를 가정합니다).

```bash
mkdir onit && cd onit
for r in 26-2-savings-officer 26-2-youth 26-2-savings-applicant 26-2-capstone; do git clone https://github.com/zohijin-k/$r.git; done
cd 26-2-savings-officer
python3.14 -m venv .venv && source .venv/bin/activate
python -m pip install --require-hashes --only-binary=:all: -r demo/backend/locks/macos-arm64-py314.txt
python -m pip check
cp .env.example .env    # OFFICER_PASSWORD, OFFICER_SESSION_SECRET(긴 임의 값)을 채운다. 커밋하지 않는다
(cd demo/frontend && npm ci)
```

hash lock은 macOS arm64 전용입니다. 다른 OS에서는 `demo/backend/requirements.txt`·`engine_v2/requirements.txt`로 설치할 수 있으나
그 조합은 검증되지 않았습니다.

### 주요 설정 (전체 목록과 설명: 각 저장소 `.env.example`)

| 변수 | 기본 | 뜻 |
|---|---|---|
| `OFFICER_PASSWORD`, `OFFICER_SESSION_SECRET` | 없음(필수) | 담당자 로그인 비밀번호·세션 서명 키. 없으면 담당자 API 503 |
| `ENGINE_V2_OCR` | `own` | OCR 엔진(`own`·`applevision`·`easyocr`·`paddle`·`off`). 서버 판독 기본은 모든 OS에서 own(`engine_v2` 명령줄 도구는 macOS에서 applevision 기본) |
| `OCR_READ_ISOLATION` | `process` | 판독을 별도 작업 프로세스에서(`thread`는 시험·도구용) |
| `OCR_MAX_WAITING_READS`, `OCR_MAX_QUEUE_WAIT_SECONDS` | 8, 90 | 판독 대기 상한·대기 시한(넘으면 503 `Retry-After`) |
| `OCR_HOST_MAX_READS` | 1 | 같은 호스트의 모든 서버 프로세스를 합친 동시 판독 수 |
| `OCR_DISCONNECT_STOPS_READ` | 꺼짐 | `1`이면 연결이 끊긴 업로드의 시작한 판독도 멈춤 |
| `OWN_OCR_INTRA_THREADS`, `OWN_OCR_PAGE_WORKERS` | 자동 | ONNX 스레드 고정 |
| `JBAI_API_KEY`, `JBAI_ALLOW_REAL_DOCS` | 비움, false | 둘 다 있어야 전북AI로 문서 이미지 전송(기관 승인 필요) |
| `PROGRAM_LLM_ENABLED` | 꺼짐 | 담당자 AI 종합의견(판정과 무관) |

## 2. OCR 모델 내려받기와 해시 확인

```bash
python -m engine_v2.tools.fetch_own_models          # engine_v2/models/own/ 에 3개 파일, 고정 URL·SHA-256 검증
python -c "from engine_v2.tools.fetch_own_models import verify_models; verify_models()"   # 성공하면 아무것도 출력하지 않는다
shasum -a 256 engine_v2/models/own/*                # 아래 값과 같아야 한다
python -m engine_v2.tools.common_ocr_parity --check # COMMON_OCR_MATCHES_MANIFEST
```

| 파일 | SHA-256 |
|---|---|
| `det.onnx` | `4d97c44a20d30a81aad087d6a396b08f786c4635742afc391f6621f5c6ae78ae` |
| `rec.onnx` | `cd6e2ea50f6943ca7271eb8c56a877a5a90720b7047fe9c41a2e541a25773c9b` |
| `korean_dict.txt` | `a88071c68c01707489baa79ebe0405b7beb5cca229f4fc94cc3ef992328802d7` |

모델 출처·사용 조건은 [09 §2](09-delivery-and-receipt.md#2-공개공개하지-않을-자료-구분)를 봅니다. 모델 파일은 Git에 올리지 않습니다.

## 3. 합성 데이터로 실행

**두배적금 (officer + applicant)**

```bash
# 터미널 1 — officer 루트
JBAI_API_KEY= JBAI_ALLOW_REAL_DOCS=false PROGRAM_LLM_ENABLED=false \
  python -m uvicorn demo.backend.main:app --env-file .env --host 127.0.0.1 --port 8000
# 터미널 2 — officer demo/frontend: 담당자 화면
npm run dev -- --port 5174 --strictPort
# 터미널 3 — applicant 저장소 demo/frontend: 신청자 화면 (officer API에 /api 프록시)
npm ci && npm run dev -- --port 5173 --strictPort
# 담당자 화면용 합성 신청 2건(정상·확인필요) — officer 루트. 시연 PDF는 Git에 없으므로 먼저 만든다
python -m demo.fixtures.make_samples
python -m demo.backend.tools.seed_officer_demo          # 정리: --clean
```

- 담당자 화면 <http://localhost:5174> — `.env`의 `OFFICER_PASSWORD`로 로그인. 신청자 화면 <http://localhost:5173>(본인인증은 데모).
  두 화면은 같은 호스트명(`localhost`)으로 엽니다(쿠키). API 문서 <http://localhost:8000/docs>.
- 확인: `curl -s http://127.0.0.1:8000/api/health` → `"status": "ok"`, `ocr.worker`가 `idle`(첫 기동 때 모델을 불러오는 약 40초 동안은 `starting`).
- 시드 도구는 생성한 합성 PDF와 시험용 고정 판독을 그 도구 안에서만 씁니다. 서버의 판독은 항상 실제 OCR입니다
  (시연 파일 이름을 바꾸거나 다른 파일을 올리면 실제 판독 결과가 나옵니다).
- 전체 초기화(합성 환경만): `python -m demo.backend.reset` — 확인(`y`)을 묻고(스크립트에서는 `--yes`) `demo/demo.db`·`demo/storage/`를 지웁니다
  (업로드 복구 저널 폴더 `demo/storage.upload-journal/`은 지우지 않음).

**신청 한 건을 직접 올려 담당자 화면에서 보기 (두배적금, 실제 OCR)**

1. 업로드할 합성 파일을 만든다(officer 루트, venv 활성):
   - 초본: `python ../26-2-capstone/handoff/verification/make_upload_set.py /tmp/onit-upload` → `초본-글자층.pdf`(기대 **PASS**, 신뢰도 0.95),
     `초본-스캔.png`(기대 **확인필요**, 신뢰도 0.4 — 사유 `ISSUE_DATE_MISSING`·`LOW_OCR_CONFIDENCE`·`PAGES_UNREADABLE`·`ADDRESS_HISTORY_INCOMPLETE`:
     스캔 안전장치와, 200dpi 작은 글자의 발급일·이력 줄을 OCR이 다 읽지 못한 것이 함께 나온 결과다). 신원은 가상인 **김전북 / 1999-01-01**.
   - 나머지 칸(건강보험료 납부확인서·자격확인서·자격득실확인서·근로확인서류): `python -m demo.fixtures.make_samples`가 만드는
     `demo/fixtures/samples/S2_*_적합.pdf`(Git에 없음, 이 명령으로 생성)를 올리면 된다. 실제 OCR에서는 **확인필요가 정상**이고 제출을 막지 않는다.
2. 신청자 화면(5173)에서 데모 본인인증: 이름·생년월일(위 신원), 휴대폰, 서약 체크, 서명. 화면을 여는 것만으로 초안 신청이 하나 생긴다
   (시험 중 초안이 쌓이면 `python -m demo.backend.reset`으로 합성 환경 전체를 지운다 — 터미널이 없는 스크립트에서는 `--yes`).
3. 서식을 채운다. 제출에 꼭 필요한 것: **서식2(참여 신청서)**의 '기간 산정에 쓰는 날짜'(전북 최종 전입일·현 직장 입사일, 달력에서 연→월→일)와
   근로 형태, **서식5** 동의·서명. 서식 입력은 원본 PDF 위에 겹쳐 보인다.
4. 서류 업로드 화면에서 **근로유형**(직장가입자 등)을 먼저 고른다(근로확인서류 칸이 정해진다). 칸마다 **서류에 적힌 발급일**을 먼저 넣어야 파일 선택이
   켜진다. 신청자에게는 판정 대신 '업로드됨'만 보인다. 모든 칸을 채워 **제출**한다.
5. 담당자 화면(5174) 목록에는 **제출된 신청만** 보인다. 상세에서 서류별 사유·원본 보기를 확인한다. 어떤 판독기가 읽었는지는 화면에 나오지 않으므로
   담당자 API로 본다(숫자 id는 담당자 화면 주소 `/officer/review/<id>`의 숫자, 신청번호 `DS-…`가 아니다. 제출 전 초안은 404):

   ```bash
   curl -s -c /tmp/onit-cj -H 'Content-Type: application/json' -d '{"password":"<.env의 OFFICER_PASSWORD>"}' http://127.0.0.1:8000/api/officer/login
   curl -s -b /tmp/onit-cj http://127.0.0.1:8000/api/officer/applications/<숫자 id> \
     | python -c "import json,sys; [print(d['slot_key'], d['ocr_tier'], d['ocr_engine'], d['status'], d['ocr_confidence']) for d in json.load(sys.stdin)['documents']]"
   ```

   `localocr own` = 서버 안 PP-OCRv5 ONNX, `pdftext pdftext` 또는 `localocr pdftext` = 글자층(OCR 없음, [02 §6](02-ocr-and-document-ai.md#6-담당자에게-보이는-판독-정보)).

**youth**

API `--port 8010`, 화면 `VITE_API_TARGET=http://127.0.0.1:8010 npm run dev -- --port 5183 --strictPort`(<http://localhost:5183>).
`python -m demo.backend.tools.seed_application`은 본인인증된 초안의 2단계(자가진단·서식·동의·서명)만 채웁니다. 담당자 화면에서
보려면 그 신청을 화면에서 서류 업로드·제출까지 진행합니다(합성 초본은 위 `make_upload_set.py`로 만든 파일을 씁니다. youth 업로드 흐름은 11-30 독립 재검수에서 따라 하지 않았다).
범용 사업은 담당자 화면에서 공고문·서식 초안을 확인·게시한 뒤 신청합니다
([youth demo/README](https://github.com/zohijin-k/26-2-youth/blob/main/demo/README.md)).

## 4. 회귀 시험

| 단계 | 명령 (저장소 루트, venv 활성) | 기대 |
|---|---|---|
| CI 필수 시험(OCR 없이) | `R=$(mktemp -d); CI_SYNTHETIC_ROOT=$R PYTHONPATH=.github/ci/safety:. ENGINE_V2_OCR=off python .github/ci/backend.py; rm -rf "$R"` (한 번에 1.4~1.8GB를 남기므로 지운다) | 실패 0. 네트워크·임시 폴더 밖 SQLite를 막은 상태로 돈다. skip 2건은 그 저장소에 해당 기능이 없는 시험(`test_storage_path_exposure`: query-string 검색·사업 작업공간). |
| 전체 pytest | `B=$(mktemp -d); JBAI_API_KEY= JBAI_ALLOW_REAL_DOCS=false PROGRAM_LLM_ENABLED=false python -m pytest -q -p no:cacheprovider --basetemp="$B"; rm -rf "$B"` (시험 임시 파일이 약 12GB — 디스크 여유를 먼저 본다) | 기준 main, own 모델 있음·합성 글꼴 없음에서 officer `5,675 passed / 5 skipped / 0 failed`, youth `4,338 passed / 5 skipped / 0 failed` |
| 공통 OCR 일치 | `python -m engine_v2.tools.common_ocr_parity --compare ../26-2-youth` | `COMMON_OCR_IDENTICAL` |
| 프런트(officer·youth) | `cd demo/frontend && node node_modules/typescript/bin/tsc -b && npm run build && npm run lint && node ../../.github/ci/frontend.mjs` | 실패 0 |
| 프런트(applicant, CI 없음) | `cd demo/frontend && npm run lint && npm run build && node --test tests/*.test.ts src/forms/*.test.ts` | 실패 0 (11-30 main: node 시험 106개 통과) |

- 전체 pytest의 skip 5건: 합성 글꼴이 없어 건너뛰는 글꼴 시험 3건(`python -m engine_v2.tools.fetch_synth_fonts`로 받으면 실행 — 출처·조건 확인 후)과
  저장소별 해당 없음 2건. 모델이 없으면 더 많은 시험이 skip·실패합니다. skip을 통과로 세지 말고, 시험·해시 규칙을 완화하지 않습니다.
- `test_officer_frontend_integration`(officer 백엔드 pytest)은 node를 하위 프로세스로 부르므로 `demo/frontend/node_modules`가 있어야 합니다.
- GitHub Actions(`.github/workflows/review-safety.yml`, officer·youth)는 PR마다 event / pr-head / latest-main × backend / frontend 6개 작업을
  돌립니다. 필수 시험 목록은 `.github/ci/backend.py`의 `shared`와 저장소별 목록입니다(새 안전장치 시험은 여기에 추가). `engine_v2/tests`는 CI에서
  돌지 않으므로 전체 pytest로 확인합니다.

### 저장소 밖에서 돌린 검증 (참고)

real PP-OCRv5 ONNX 코퍼스 비교, 실서버 2대 동시 업로드·강제 종료 시나리오, 브라우저 E2E는 개발 기기의 비공개 검증 폴더에서
스크립트로 돌렸고 공개 저장소에 없습니다([09](09-delivery-and-receipt.md)). 판독 코드를 바꿀 때는 최소한 다음을 다시 확인합니다:
정상 글자층·스캔 초본의 판정이 그대로인지, 안전장치 시험(아래 04의 표)이 모두 통과하는지.

## 5. 모델·공통 코드를 바꿀 때

**모델 교체**(det/rec/사전): 해시가 여러 곳에 고정돼 있습니다.

1. `engine_v2/tools/fetch_own_models.py`의 `ASSETS`(URL·SHA-256) — officer·youth 둘 다(공통 파일).
2. 두 저장소에서 `python -m engine_v2.tools.common_ocr_parity --write` → manifest `models`와 파일 해시 갱신 → `--compare`.
3. README의 모델 해시 표(officer·youth·applicant·capstone)와 이 허브의 표.
4. `engine_v2/docs/own-ocr.md`의 출처·전처리 설명.
5. 판독 결과 비교: 정상·비정상 합성 코퍼스로 바꾸기 전후 판정이 같은지(다르면 임계값·안전장치를 다시 검증), 전체 pytest.

**공통 OCR 코드**: 두 저장소에 같은 변경 → 양쪽 `--write` → `--compare` → 두 저장소 전체 pytest. 주석·공백만 바꿔도 같은 절차입니다.
**사업별 코드**(manifest 제외 블록, `rules/` 대부분): 그 저장소만 바꾸고 그 사업의 시험을 돌립니다.
