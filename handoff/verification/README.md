# 검증 말뭉치 생성기·실행기 (공개)

[← START HERE](../README.md)

개발 기기의 비공개 검증 증거(R7) 가운데 **재현에 꼭 필요한 합성 자료를 다시 만드는 스크립트**만 모았습니다. 출력 파일(PDF·결과)은 넣지
않았습니다 — 아래 명령으로 다시 만듭니다. 모든 자료는 가상 인물·가상 주소·예시 번호입니다.

전제: 네 저장소를 한 폴더에 나란히 받고, officer·youth에 `.venv`와 해시 확인한 모델이 있다([06 §1~2](../06-run-and-verify.md)).
생성기는 officer(또는 youth) 저장소 루트에서 그 저장소의 venv로 실행합니다(저장소의 합성 표본 도우미 `engine_v2/tests`를 씁니다).

| 파일 | 하는 일 | 쓰는 곳 |
|---|---|---|
| `make_upload_set.py` | 데모 본인인증 신원(김전북/1999-01-01)과 맞는 글자층 초본 PDF(기대 PASS)·스캔 그림(기대 확인필요) | [06 §3](../06-run-and-verify.md#3-합성-데이터로-실행) 업로드 따라 하기 |
| `gen_onepage.py` | 1쪽 글자층 초본 완결성 말뭉치 25건(쪽표기·끝 표시·잘린 줄 등) | 11-29 완결성 감사 |
| `render_scans.py` | 글자층 없는 가상 스캔 PDF(11-26) | 스캔 안전장치 |
| `run_common_ocr.py` | 저장소 하나의 실제 PP-OCRv5 판독(`read_document`)과 그 사업의 초본 판정(`assess_upload`)을 말뭉치마다 JSONL로 | 아래 `run_corpus.sh`가 부른다 |
| `run_corpus.sh` | 두 저장소(officer=두배적금, youth=취업지원패키지)에 같은 말뭉치를 차례로 돌린다 | |
| `summ.py` | 두 저장소 결과를 표로(기대값과 어긋나면 `WRONG PASS`·`LOST PASS` 표시) | |
| `d9_dependency_surface.py` | 공통 OCR 코드가 쓰는 manifest 밖 이름과 그 정의를 두 저장소에서 AST로 비교 | [08 §2-1](../08-limitations-and-decisions.md) D9 |

```bash
# 예: 1쪽 글자층 초본 완결성 말뭉치를 만들고 두 사업에서 돌리기. 네 저장소를 나란히 받은 폴더에서 시작한다(06 §1).
ONIT=$(pwd)                                   # 26-2-savings-officer, 26-2-youth, 26-2-capstone 이 들어 있는 폴더
WORK="$ONIT/verification-work"; mkdir -p "$WORK"   # 말뭉치·결과(결과에 이 기기 경로가 들어간다). 다 보면 rm -rf "$WORK"
cd "$ONIT/26-2-savings-officer" && source .venv/bin/activate
python "$ONIT/26-2-capstone/handoff/verification/gen_onepage.py" "$WORK/onepage"
cd "$WORK" && zsh "$ONIT/26-2-capstone/handoff/verification/run_corpus.sh" onepage "$ONIT" "$WORK/onepage"
python "$ONIT/26-2-capstone/handoff/verification/summ.py" results/onepage
# 기대(11-30 main): flagged rows 8 — C4, C5, F2, F3, F5, R1, R2, R3 이 두 사업 모두 WRONG PASS.
#   C4·C5(잘린 줄 + 끝 표시 없음), F2·F3·F5(쪽표기 없는 3쪽 중 첫 쪽), R1~R3(이력 줄을 지운 글자층) — 08 §2의 '쪽표기도 끝 표시도 없는 1쪽',
#   '글자층을 편집해 이력 줄·쪽표기·끝 표시를 지운 초본' 줄(정책 결정 D3, 진위 문제). 이 밖의 줄이 표시되면 판독이 바뀐 것이다.
# D9 의존 범위
python "$ONIT/26-2-capstone/handoff/verification/d9_dependency_surface.py" "$ONIT/26-2-savings-officer" "$ONIT/26-2-youth"
# 표의 23줄 가운데 '직접 쓰는 이름'이 빈 4줄(사업 블록만 쓰는 모듈)과 manifest가 이미 사업별로 빼 둔 localocr·pdftext를 빼면 08 §2-1의 17개다.
```

주의:
- `render_scans.py`는 macOS 시스템 글꼴(Apple SD Gothic Neo)을 씁니다. 그 도구가 없는 기기에서는 그 사례만 실패하거나 모양이 달라집니다. 만든 PDF에는 시스템 글꼴이 들어가므로
  **공개 저장소에 올리지 않습니다**([10 §5](../10-rights-and-licences.md)).
- 실행기는 JBAI·fixture를 끈 채 실제 OCR만 씁니다. 결과 JSONL에는 실행한 기기의 경로가 들어갑니다.
- 11-30 기준 결과 요약은 [08 §2-2](../08-limitations-and-decisions.md)에 있습니다. 아직 막지 못한 우회 방법(겹친 숨김·글자 대응·읽는 순서)을 만드는 생성기
  (화면·글자층 불일치 말뭉치 `gen_visual.py`, D10 말뭉치 `gen_d10.py`, 두 차례 독립 검토의 공격 스크립트)는 공개하지 않고 비공개 검증 묶음(R7)에만 둡니다.
  글자층·화면 일치 안전장치(S4)의 회귀는 각 저장소의 `test_text_shown_consistency`가 맡습니다.
