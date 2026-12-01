# 02 OCR과 Document AI

2026-12-01 D10-b 후속: 비초본 글자층 PDF의 자동 PASS도 임시 보류합니다. 현재 경계·과거 값 재사용 방어·추가 검토 비용은 [22](22-nonresident-pdf-safety.md)를 함께 확인하세요.

[← START HERE](README.md)

원칙: **모르면 사람에게.** 읽지 못했거나, 다 읽었다고 확신할 근거가 없거나, 판정에 쓴 글자가 화면과 다를 수 있으면 자동 적합(PASS)을
내지 않고 담당자 확인(NEEDS_REVIEW)으로 보냅니다. 자동 부적합(FAIL)은 확정된 근거가 있을 때만 냅니다.

## 1. 판독 계층 (`demo/backend/ocr/__init__.py` `CHAIN`, officer = youth)

| 순서 | 계층 | 맡는 것 | 비고 |
|---|---|---|---|
| 1 | FixtureOcr | 합성 시험이 명시적으로 켤 때만 | 서버에서는 **항상 꺼짐**. 환경변수로 켤 수 없음. 꺼진 프로세스에 fixture 결과가 나오면 버리고 `FIXTURE_DISABLED` |
| 2 | JbaiOcr (전북AI) | `JBAI_API_KEY`와 `JBAI_ALLOW_REAL_DOCS`가 모두 켜졌을 때, 판독기가 있는 서류의 글자층 없는 파일 | 문서 이미지를 외부로 보냄. 기본 꺼짐. 실패하면 사유를 남기고 다음 계층 |
| 3 | LocalOcr (engine_v2) | 이미지·스캔 PDF 전부, 그리고 글자층 PDF 중 초본·건강보험(납부·득실·자격 통지)·4대보험·사업자등록증명·일용근로내역·취업지원 추가서류 | 이미지·스캔은 서버 안에서 PP-OCRv5 ONNX로 판독(외부 전송 없음, 결과 `ocr_engine=own`). 그림 없는 글자층 PDF는 OCR 없이 글자층을 읽는다(`ocr_engine=pdftext`) |
| 4 | PdfTextOcr | 그 밖의 글자층 PDF | **첫 쪽 글자층만** 읽음. 초본은 첫 쪽만으로 판정되지 않게 막혀 있다: 그림 없는 글자층 초본은 LocalOcr가 모든 쪽 쪽표기를 확인한 뒤 PdfText의 첫 쪽 판독(필드)에 쪽표기를 붙여 돌려주므로 API에는 `ocr_tier=pdftext`로 보인다. 그림 섞인 초본은 렌더링 OCR(`localocr/own`) |
| 5 | UpstageOcr | — | 스텁(실제 연동 아님) |

모든 계층이 실패하면 신뢰도 0의 '판독실패' 결과 → 담당자 확인. 계층 하나가 예외를 내면 다음 계층으로 넘어가므로,
**초본 경로는 일부러 모든 예외를 받아 담당자 확인 결과로 바꿉니다**(예외가 첫 쪽만 읽는 PdfText로 넘어가 PASS가 되지 않게).

판독이 끝난 뒤 `read_document`가 모든 결과에 공통으로 하는 일: 머리표만 있는 값 제거, 필수 항목 보강, 파일 근거(원본 화소·해상도)
붙이기, 주민번호 마스킹, 그리고 **글자층 글자가 실제 화면에 보이는지 확인**(11-29, 보이지 않으면 신뢰도 0.4 → 담당자 확인).
보이는 다른 글자와 겹치게 숨긴 글자·글자 대응을 바꾼 PDF는 이 확인으로 잡히지 않습니다([08 §2-2](08-limitations-and-decisions.md#2-2-화면과-글자층이-다른-초본-d10--결정-기록)).

## 2. PDF를 어떻게 읽는가 (글자층·스캔·혼합)

| 입력 | 읽는 방법 | 자동 PASS 가능? |
|---|---|---|
| 이미지(JPG/PNG), 글자층 없는 PDF(스캔·브라우저 인쇄) | 쪽 그림 → OCR | 초본은 **불가**(스캔 안전장치 Phase 1). 다른 서류는 서류별 검증을 통과하면 가능 |
| 그림 없는 글자층 초본 | PdfText 판독 + 모든 쪽 글자층 쪽표기(`n/N`, 띄어 쓴 `1 / 3` 포함) 검사 | **불가 — D10 보류**. 구조가 정상이어도 담당자 확인 |
| 글자층 초본인데 그림·숨은 글자층(렌더 모드 3)·잘려 안 보이는 글자·빈 쪽이 하나라도 있음 | 300dpi 렌더링 → 모든 쪽 OCR(`RENDER_RETRY:TEXT_RASTER_CONTENT`), 신뢰도 0.4 이하 | 불가 |
| 판독기가 받은 글자 자리에 아무 글자 잉크도 보이지 않음(흰 글자·덮개·투명도 0·아주 작은 글자·바탕색과 같은 색·클립만 하는 글자·글자 모양이 빠진 재저장본) | 판독값 유지, 신뢰도 0.4(`TEXT_NOT_SHOWN`) | 불가 |
| 숨긴 글자를 보이는 다른 글자와 겹치게 짜 맞춘 PDF, 유니코드 대응(ToUnicode)을 바꾼 PDF | 글자층 판독. 화면과의 의미 일치는 보증 못 함 | 초본은 **불가 — D10 보류**. 그 밖의 글자층 서류는 가능성이 남음(D10-b, [08](08-limitations-and-decisions.md)) |
| 암호 PDF | 열지 않음 → '미비' 안내 | 불가 |

상세: [resident-scan-completeness](../apps/savings-officer/.trellis/spec/backend/resident-scan-completeness.md)
(스캔 안전장치·혼합 PDF), [text-layer-visibility](../apps/savings-officer/.trellis/spec/backend/text-layer-visibility.md)
(화면과 글자층 일치), [common-ocr-parity '공통 동작 메모'](../apps/savings-officer/.trellis/spec/backend/common-ocr-parity.md).

## 3. OCR 엔진과 모델

- 엔진 선택: `ENGINE_V2_OCR` = `own`(기본, 모든 OS) | `applevision` | `easyocr` | `paddle` | `off`(시연 전용).
  기본 선택에서 own 모델 파일이 없을 때만 easyocr를 고릅니다(easyocr는 기본 requirements에 없음).
  **명시한 own**의 모델 누락·해시 불일치·추론 오류는 다른 엔진으로 대체하지 않습니다.
- own = PP-OCRv5 검출(`det.onnx`)·인식(`rec.onnx`) ONNX + 한국어 사전(`korean_dict.txt`), CPU(ONNX Runtime).
  내려받기·해시 검증: `engine_v2/tools/fetch_own_models.py`. 출처·전처리·후처리: [engine_v2/docs/own-ocr.md](../apps/savings-officer/engine_v2/docs/own-ocr.md).
- 스레드: 환경변수가 없으면 자동(1쪽 세션 intra 4, 여러 쪽은 쪽 작업 최대 4개 × intra 2). 고정하려면 `OWN_OCR_INTRA_THREADS`,
  `OWN_OCR_PAGE_WORKERS`.
- 작업량 한도(`engine_v2/pipeline/limits.py`): OCR 쪽 30쪽, 쪽 그림 6,000만 화소, 문서 합계 2.7억 화소, 쪽 판독 180초,
  문서 한 건 강제 시한 390초(전북AI를 켜면 그 응답 대기분이 더해짐). 넘으면 **일부만 읽지 않고** 전체를 담당자 확인(`RESOURCE_LIMIT:<코드>`).
  근거 실측: [ocr-resource-limits](../apps/savings-officer/.trellis/spec/backend/ocr-resource-limits.md).
- 모델을 바꾸는 절차는 [06 §5](06-run-and-verify.md#5-모델공통-코드를-바꿀-때)에 있습니다(해시가 여러 곳에 고정돼 있음).

## 4. 공통 OCR 일치 검사 (manifest)

`engine_v2/tools/common_ocr_parity.py`가 공통 파일 전체와, 섞인 파일(`localocr.py`·`pdftext.py`·`doc_check.py`)의 공통 블록을
블록 단위로 해시해 `engine_v2/common_ocr_manifest.json`(`apps/savings-officer`·`apps/youth` 같은 파일)과 견줍니다. 공백·주석만 바꿔도 해시가 바뀝니다.

```bash
python3 scripts/check_sources.py                  # 저장소 루트에서: 두 앱 --check + --compare + 모델 고정값 → SOURCES_OK
cd apps/savings-officer && .venv/bin/python -m engine_v2.tools.common_ocr_parity --compare ../youth   # 직접 비교 → COMMON_OCR_IDENTICAL
```

공통 코드를 바꿀 때: 두 앱에 같은 변경 → 양쪽에서 `--write` → `apps/SOURCES.json`의 manifest 해시 → `scripts/check_sources.py`. CI의 `test_common_ocr_parity`가 어긋남을 막습니다.
제외 블록(사업별 Document AI)은 이름만 기록되고 해시하지 않습니다. 상세: [common-ocr-parity](../apps/savings-officer/.trellis/spec/backend/common-ocr-parity.md).

## 5. Document AI: 서류별 추출과 검증

| 서류(DocType) | 추출기(`engine_v2/extractors/`) | 주요 필드 | 서류 내부 검증의 예 |
|---|---|---|---|
| 주민등록초본 `RESIDENT_ABSTRACT` | `resident_abstract.py`, `address_dates.py` | 성명·생년월일·발급일·신청인·주소이력·쪽표기 | 쪽 간 일치, 쪽 누락·중복(`PAGES_INCOMPLETE` 등), 이력 순번 연속, 끝 표시, 공유 그림(`PAGE_IMAGE_SHARED`) |
| 건강보험료 납부확인서 `NHIS_PAYMENT` | `nhis_payment.py`, `nhis_payment_gov.py`, `payment_period.py` (officer: `payment_paging.py`·`payment_completeness.py`) | 성명·생년월일·발급일·월별 고지·납부액 | 기간·쪽 이어짐, 합계 |
| 건강보험 자격득실확인서 `NHIS_ACQUISITION_LOSS` | `nhis_acquisition_loss.py` | 취득·상실 이력 | 이력 겹침·공백 |
| 건강보험 자격확인서 `NHIS_QUALIFICATION` | `nhis_qualification.py` | 가입자·가구원 | 통지서 서식만 이 추출기, 그 밖은 PdfText |
| 4대보험 가입내역 `INSURANCE_4` | `insurance_4.py`, `insurance_issue.py` (officer: `insurance_workplace.py`) | 가입 이력·발급일 | 사업장명 |
| 사업자등록증명 `BIZ_REG_PROOF` | `business_registration.py` | 상호·개업일 등 | |
| 일용근로내역서 `DAILY_WORK_RECORD` | `daily_work_record.py` | 근로 내역 | |
| 결제영수증·응시확인서·성적표·면접확인서 | `receipt.py`, `exam_docs.py`, `interview_confirmation.py` | 금액·결제일, 성명·응시일 등 | youth 결제영수증은 이 추출기를 **쓰지 않음**(수동 검토, [03](03-program-policies.md)) |
| 그 밖 | PdfText 정규식 / OCR 텍스트 | 발급일 등 | LocalOcr 일반 OCR 경로는 신뢰도 .8 상한. PdfText는 종류·날짜·글자 수 기반 별도 신뢰도(최대 1.0)이며 완전한 구조 지원을 뜻하지 않음 |

추출 결과(`OcrResult`: 서류 종류·필드·좌표·신뢰도·대체 사유)는 `rules/doc_check.py`가 슬롯 기대 서류·발급일 기준·본인 일치·
쪽 완결성 등으로 판정하고(사유 코드), 신청 단계에서는 `engine/`이 자격·소득 기준을 봅니다. 서류 계약의 상세와 사업별 차이:
officer·youth 각각의 `document-form-contracts.md`, `failure-filtering.md`, `income-eligibility.md`.

엔진 신뢰도 임계값은 0.85입니다. 0.85 미만이면 `LOW_OCR_CONFIDENCE`(담당자 확인)가 붙습니다. 안전장치들이 신뢰도를 0.4로 묶는
이유가 이것입니다.

## 6. 담당자에게 보이는 판독 정보

담당자 상세 화면은 서류마다 **대체 사유**(`ocr_fallback_reason`, 있을 때만), 화질 메모, 필드, 사유를 보여 줍니다. 두배적금 상세 화면은 판독 계층·엔진을 따로 표시하지 않고, youth 취업지원패키지 상세 화면은 신뢰도 옆 계층과 판독 엔진을 표시합니다.
youth 범용 사업 상세도 판독 방식을 표시합니다. 담당자 API에서는 다음 값으로 확인합니다: `GET /api/officer/applications/<id>`(youth는 `/api/officer/…` 같은 구조)의 `documents[].ocr_tier`·`ocr_engine` —
`localocr`/`own` = 서버 안 PP-OCRv5 ONNX, `pdftext`/`pdftext` 또는 `localocr`/`pdftext` = 글자층을 그대로 읽음(OCR 없음),
`fixture`는 서버에서 나오면 안 됩니다(`FIXTURE_DISABLED`).
신청자에게는 내부 판정·신뢰도·대체 사유를 보이지 않습니다. 사유 코드 사전은 [07 §3](07-diagnostics-and-recovery.md#3-대체-사유-코드-사전).

## 7. 자격확인 서식별 필드 지원 계약

`NHIS_QUALIFICATION`으로 분류됐다는 사실이 모든 서식의 신원을 읽었다는 뜻은 아닙니다. 아래는 두 앱의 현재 구현 경계입니다.

| 필드 / 출처 | 자격확인(통보)서 전용 경로 | 일반 자격확인서 기존 경로 |
|---|---|---|
| 선택 | `is_notification`: 제목 `자격확인(통보)서` 또는 통보번호+자격확인내역. 손상된 통보서도 전용 검증을 유지 | 통보서 단서 없는 글자층 PDF → `PdfTextOcr`; 스캔 → `LocalOcr._generic`(신뢰도 상한 .8) |
| `성명` | 가입자 표의 성명 값 셀(`person_table_header`) | **미지원**. 화면에 인쇄된 이름이 있어도 일반 이름 정규식으로 추출하지 않음 |
| `생년월일` | 같은 가입자 표 주민등록번호 값 셀에서 산출. 뒷자리 마스킹 유지 | **미지원**. 다른 날짜·가구원 값에서 채우지 않음 |
| `발급일` | 확인문과 발급기관 사이의 유일한 날짜(`confirmation_issue_date`) | 명시적 발급일/발행일/교부일 라벨 뒤 날짜(`pdftext.extract_issue_date`). 라벨 없는 날짜 미지원 |
| `자격확인요청일` | 해당 라벨의 날짜. 발급일과 별개 | 별도 추출 미지원 |
| `가구원목록` / `가구원수` | 가입자와 첫 가구원 일치·완전한 표/끝 표시·단일 쪽 등 구조 검증을 모두 통과할 때만 목록과 수 | 목록 미지원. 명시적 `가구원수 n` 표기만 읽음(완전한 표를 읽은 수라는 보증 없음) |
| 통보번호 / 유효기한 | 내부 구조 검증·메타데이터. 공개 추출 필드/발급일/자격 판정으로 대입하지 않음 | 미지원 |

전용 경로도 단일 쪽 구조·필수 셀·날짜 검증에 실패하면 확인필요입니다. 지원은 각 필드의 성공을 보장하지 않습니다.
신청서의 본인, 초본의 대상자(`성명/생년월일`), 첫 쪽 신청인(`초본신청인성명/초본신청인생년월일`),
통보서의 가입자·가구원은 서로 다른 역할입니다. 빈 대상자/가입자 필드를 신청인 값으로 복사하지 않습니다.
화면은 실제 `extracted` 항목만 표시하며 미지원 이름·생일을 읽은 것으로 채우지 않습니다. 두배적금의 가입자/피부양자 대조와 youth의 사업 적용 정책은 유지합니다.
근거: 각 앱 `ocr/localocr.py`, `ocr/pdftext.py`, `engine_v2/extractors/nhis_qualification.py`,
`demo/backend/tests/test_nhis_qualification.py`, [16 개선 보고](16-field-quality-improvements.md). 미확인 보조값의 후속 사용 경계는 [17 감사](17-final-regression-audit.md).
