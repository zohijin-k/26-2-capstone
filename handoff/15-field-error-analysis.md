# 15 필드 추출 전수 분석과 전달 판단

[← START HERE](README.md)

온잇(ON:IT)이 청년허브센터에 전달할 기술 결과와 한계다. 2026-11-30 시작 시 실제 원격 main은
`1e9d93d2f22a7224da305a9e2b545f648cd9f384`로 재확인했다. 원본 저장소·기존 평가 증거·Git 이력은 보존했다.
최신 독립 합성 평가의 앱별 필드 불일치 20개를 전수 분석했다. 정상 합성 문서 8건의 엄격한 필드 일치는 21/28(75.0%)이며
정상 자동 PASS는 officer 0/4, youth 0/6이다. 실서류 성능과 사람의 업무시간 절감은 입증하지 않았다.
`RIGHTS_REVIEW_PENDING`·`DELIVERY_PENDING`을 유지하며, 기관 수령 확인은 없다.

## 1. 분석 범위와 정답 누락

[기존 평가](13-final-quality-evaluation.md)의 동일한 28개 입력을 두 사업에 적용했다. 56개의 독립 표본이 아니다.
정상(suitable) 8, 불완전(incomplete) 9, 부적합(unsuitable) 5, 판독 불가(unreadable) 6이다.
불완전은 72dpi 흐림 4·필수 날짜 제거 4·혼합 후속 쪽 1이다. 부적합은 잘못된 종류 3·타인 면접확인서 1·가림 초본 1이다.
판독 불가는 빈 문서 4·암호화 1·손상 구조 1이며, 손상 구조는 `malformed` 한 건이다. 이 범주들을 정상 문서에 섞지 않는다.

`*-missing` 4건의 발급일(초본·자격확인서)·결제일·면접일은 원본에서 의도적으로 제거했으므로 정답 분모에서 제외한다.
이번 결과에도 해당 날짜 값은 없다. 나머지 성명 등 존재하는 정답은 계속 센다.
`resident-mixed-incomplete`는 보이는 첫 쪽 정보가 있으나 필드 정답이 통째로 `{}`다. 암호화·빈 문서와 달리
정답 주석이 부족한 사례이며, 해당 필드의 정확도도 허위값 발생률도 이 평가로 판단할 수 없다.
`resident-covered`의 정답은 보이는 성명 하나뿐이다. 숨은 발급일·신청인 값 반환은 엄격한 필드 표에 드러나지 않는 별도 위험이다.
정답 없는 필드 슬롯과 관측값도 [전수 JSON](verification/results/field-audit-20261130.json)의 `excluded_gold_slots`에 보존한다.
이를 정상 성공으로 채우거나 기존 정답을 소급 수정하지 않는다.

## 2. 오류와 의도적 보류의 구분

| 원인 코드 | 앱별 불일치 필드 수 | 코드 근거와 판단 |
|---|---:|---|
| applicant_schema_alias_only | 4 | `ocr/pdftext.py:read_page_text`는 초본에서 `초본신청인성명/생년월일`을 반환한다. resident-text·missing의 두 값이 정답과 같다. 일반 성명 키의 오인식으로 단정할 수 없고 API 필드 계약 차이다. 신청인과 문서 대상자 의미를 섞지 않기 위해 일반 키로 복사하지 않았다 |
| resident_scan_header_layout_miss | 2 | `resident_abstract._parse_header`는 상단 y<16, x>50의 한글 날짜를 찾는다. 생성기의 발급일은 아래쪽 ISO 날짜다. scan·lowres에서 값이 누락된다. 가독성만의 문제가 아니라 지원 좌표·표기 제약이다. 읽지 못해 REVIEW하는 안전 정책은 의도적이지만 값 누락 자체를 성공으로 세지 않는다 |
| wrong_type_no_target_extractor | 5 | resident-wrong은 등본, receipt-wrong은 접수확인서다. 해당 초본·영수증 전용 추출 경로를 적용하지 않는다. 오인식 값은 없으며 부적합 입력의 필드 공백이다 |
| unsupported_qualification_layout_identity | 8 | 자격확인서 text·scan·lowres·missing의 신원 각 2개다. `localocr.py`의 통보서 전용 `is_notification`은 이 단순 합성 양식에 해당하지 않는다. PdfText 일반 경로는 가입자 신원을 추출하지 않는다. `identity.nhis_subscriber_assessment`가 이름 부재를 REVIEW로 보낸다. 보류는 의도적이나 추출 미지원 한계는 남는다 |
| hidden_text_retained_under_review | 1 | covered는 보이는 박다른 대신 일반 성명이 공백이고 숨은 이가상 신청인·발급일을 반환한다. `ocr.__init__._cap_unshown_text`는 값을 지우지 않고 신뢰도 상한 0.4와 TEXT_NOT_SHOWN 사유를 붙이는 설계다. D10 보류로 PASS를 막았지만 원본과 다른 보조값을 신뢰해서는 안 된다 |

성명 8/16의 실패 8개는 전용 키 2·잘못된 종류 1·자격확인서 4·가림 1이다.
생년월일 8/15의 실패 7개는 전용 키 2·잘못된 종류 1·자격확인서 4다.
발급일 6/8의 실패 2개는 스캔 초본의 지원 레이아웃 밖 날짜다. 결제금액 4/5·결제일 3/4·상호 4/5의
실패 각 1개는 접수확인서 입력이다. 회사명 5/5·면접일 4/4·확인일 5/5에는 불일치가 없다.

다음은 불일치 전체 20행이며 두 사업의 관측값·원인·전용 키 값은 같다. 사업 적용 여부와 판정 사유는 서로 다르므로 JSON에 각각 보존한다.

| 사례 | 필드 | 원인 코드 |
|---|---|---|
| resident-text | 성명 | applicant_schema_alias_only |
| resident-text | 생년월일 | applicant_schema_alias_only |
| resident-scan | 발급일 | resident_scan_header_layout_miss |
| resident-lowres | 발급일 | resident_scan_header_layout_miss |
| resident-wrong | 성명 | wrong_type_no_target_extractor |
| resident-wrong | 생년월일 | wrong_type_no_target_extractor |
| resident-missing | 성명 | applicant_schema_alias_only |
| resident-missing | 생년월일 | applicant_schema_alias_only |
| receipt-wrong | 결제금액 | wrong_type_no_target_extractor |
| receipt-wrong | 결제일 | wrong_type_no_target_extractor |
| receipt-wrong | 상호 | wrong_type_no_target_extractor |
| qualification-text | 성명 | unsupported_qualification_layout_identity |
| qualification-text | 생년월일 | unsupported_qualification_layout_identity |
| qualification-scan | 성명 | unsupported_qualification_layout_identity |
| qualification-scan | 생년월일 | unsupported_qualification_layout_identity |
| qualification-lowres | 성명 | unsupported_qualification_layout_identity |
| qualification-lowres | 생년월일 | unsupported_qualification_layout_identity |
| qualification-missing | 성명 | unsupported_qualification_layout_identity |
| qualification-missing | 생년월일 | unsupported_qualification_layout_identity |
| resident-covered | 성명 | hidden_text_retained_under_review |

확인한 것은 기존 필드 계약·지원 양식 범위와 알려진 숨은 글자층 보조값 한계다. 안전장치를 우회하지 않는 범용 추출 수정의
타당성을 이 작은 평가셋으로 검증할 수 없어 판독·정책 코드는 변경하지 않았다. 이번 최소 수정은 보고 누락을 보완하는 문서·감사 도구다.
기존 평가셋으로 판독기를 튜닝하지 않았으며, 이번 재생성·재실행은 재현 검사이지 새로운 독립 성능 평가가 아니다.
추후 추출기를 바꾸면 이 28건은 개발 회귀셋으로 분류하고, 새 값·배치·양식을 사전 고정한 별도 표본으로 최종 평가해야 한다.
주민등록초본 자동 PASS 보류는 유지한다.

## 3. 정상 문서 기준 정확도와 자동 처리

정상은 각 종류 text·220dpi scan 두 건씩, 총 8건이다. 사업 미적용 종류도 아래 판독 관찰에는 포함한다.
엄격한 원래 키와 정규화 값으로 계산하며 전용 키를 정답으로 치환하지 않았다.

| 필드 | 정상 일치/정답 | 정확도 |
|---|---:|---:|
| 성명 | 3/6 | 50.0% |
| 생년월일 | 3/6 | 50.0% |
| 발급일 | 3/4 | 75.0% |
| 결제금액·결제일·상호 | 각각 2/2 | 각각 100.0% |
| 회사명·면접일·확인일 | 각각 2/2 | 각각 100.0% |
| 필드 슬롯 합계 | 21/28 | 75.0% |

일치 21개는 초본 3/6·영수증 6/6·면접확인서 10/10·자격확인서 2/6이다.
모든 정답 필드가 일치한 정상 문서는 4/8(영수증·면접확인서)이다. 초본 text 전용 키 2개를 의미 대조한 진단에서는
23/28이지만 원래 정확도와 다른 지표이며 일반 성명과 신청인의 의미가 항상 같다는 근거가 아니다.

| 판정 지표 | officer | youth |
|---|---:|---:|
| 전체 시도 | 28 | 28 |
| 분류 일치/종류 정답 존재 | 22/22 | 22/22 |
| PASS/전체 | 0/28 | 0/28 |
| FAIL/전체 | 4/28 | 7/28 |
| REVIEW/전체 | 12/28 | 15/28 |
| 사업 미적용/전체 | 12/28 | 6/28 |
| 정상 자동 PASS/정상·사업 적용 | 0/4 | 0/6 |
| 잘못된 PASS/비정상·사업 적용 | 0/12 | 0/16 |
| 잘못된 FAIL/정상·사업 적용 | 0/4 | 0/6 |
| PASS 적합성/PASS | 0/0 정의 불가 | 0/0 정의 불가 |
| 실행 오류/전체 | 0/28 | 0/28 |

암호화·손상에 대한 FAIL은 서류 내용의 확정 부적합과 다르다. 원본을 열 수 없다는 `UNREADABLE_FILE` 사유와 함께 전달한다.
초본 보류 상태의 잘못된 PASS 0건은 높은 자동화 성능의 증거가 아니다.

## 4. 검토 보조 효율의 측정 범위

사용 가능한 결과로 측정한 것은 정상 문서의 정답 필드 제공량 21/28(75.0%)과 완전 제공 문서 4/8이다.
이는 사람의 입력·검토를 대체한 비율이 아니다. 틀리거나 누락된 값 7개와 숨은 글자층의 보조값 위험 때문에 원본 대조가 필요하다.
기관 담당자·다른 사람 참여 0명, 수동 대비 시간·오류 발견률·수정량·이해도는 미측정이다. 업무시간 절감률·인건비 절감액은 산출하지 않는다.
[13 사용성](13-final-quality-evaluation.md)의 6개 화면 시나리오와 클릭 수는 브라우저 기능 검증이며 사람 업무 효율 실험이 아니다.

## 5. 권리와 실제 전달 상태

[PR #44](https://github.com/zohijin-k/26-2-capstone/pull/44)는 재조회 시 closed·merged=false,
head `638ea594d45bafd4e3c2f7f4519b568660eeb36c`다. R6·R9의 현재 트리 제외 여부와 공개 이력 잔존을 구분한다.
파일별 상세 공개 위치는 [14 감사](14-public-materials-audit.md)에 보존한다. 이력 재작성·참조 삭제·권리 미확정 자료 신규 공개는 하지 않았다.

프로젝트 LICENSE는 정해지지 않았고 새로 부여하지 않았다. PyMuPDF의 AGPL/상용 이중 라이선스는
[공식 문서](https://pymupdf.readthedocs.io/en/latest/about.html#license-and-copyright)로 재확인했다.
[RapidOCR 코드](https://github.com/RapidAI/RapidOCR/blob/main/LICENSE)와
[PaddleOCR 코드·사전](https://github.com/PaddlePaddle/PaddleOCR/blob/v3.3.2/LICENSE)의 Apache-2.0 표기를
변환 ONNX 가중치 자체의 허락 확인으로 대체하지 않는다. 가중치 권리 확인은 여전히 R4다.
기관 결정은 [12](12-institution-decisions.md)의 R1 관리 계정·R2 귀속과 프로젝트 라이선스·R3 PDF 라이브러리 방침·R4 모델·R6 서식/로고·R9 캡처·D14 공개 참조 처리 등이다.
기관 결정 문서와 수령 확인이 없으므로 [09 수령표](09-delivery-and-receipt.md)의 체크는 비워 둔다.
이번 결과는 검토 가능한 기술 인수인계 자료이며 실제 기관 전달 완료를 뜻하지 않는다. 배포·운영 DB 작업은 하지 않았다.

## 6. 재현과 검증

감사 재현: `python3 handoff/verification/field_audit.py` 출력이 [전수 JSON](verification/results/field-audit-20261130.json)과 같아야 한다.
`python3 -m unittest discover -s scripts/tests -v`는 기존 분모 회귀와 이번 전수 대조를 확인한다.
[기준 main CI](https://github.com/zohijin-k/26-2-capstone/actions/runs/46381696816)는 success로 재확인했다.
새 clone에서 `scripts/setup.sh` 해시 잠금 설치·pip check·세 프런트 npm ci가 완료됐다.
`fetch-models.sh --from`으로 기존 사본 3개를 복사한 뒤 양쪽 모델의 고정 SHA-256을 확인했다.
두 앱의 28건을 생성기 그대로 재생성해 실제 ONNX로 실행했고, 원래 결과의 종류·필드·판정·사유가 모두 일치했다
([재현 대조와 결과 해시](verification/results/field-audit-rerun-20261130.json)). 기존 평가와 값·양식을 공유하므로 새 독립 표본으로 세지 않는다.
실서버 API E2E는 두 사업 각각 글자층·스캔·타인 신원 3건, 총 6건을 통과했다. 초본 보류·확정 신원 불일치 FAIL·
교체 원본 미노출·소유자와 담당자의 원본 바이트 일치·타인과 미인증 접근 거부를 확인했다. 이번 합성 서버는 확인 후 종료했다.
새 감사 집계의 회귀 1개와 기존 분모 회귀 4개가 통과했고, 문서 링크도 검사했다.
CI 필수 백엔드·세 프런트 최종 결과는 PR 검증 기록에 남긴다. 이번 검증 로그·재생성 입력은 별도 로컬 증거 폴더에 보존한다.
전체 pytest와 브라우저의 기존 검증 결과는 [13](13-final-quality-evaluation.md)의 실행 SHA·범위를 따르며 이번에 다시 실행한 것으로 설명하지 않는다.
코드 주석·폴더 구조 검토는 [11](11-code-and-folder-map.md)의 공식 실행 경계와 이번 원인별 함수 대조를 기준으로 한다.
