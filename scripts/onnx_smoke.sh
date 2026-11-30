#!/bin/zsh
# 실제 PP-OCRv5 ONNX 판독 확인 (두 백엔드, 합성 초본). 서버 없이 각 앱의 판독(read_document)·판정(assess_upload)을 직접 부른다.
#   초본-글자층.pdf          → 글자층 판독(OCR 없음), 기대 NEEDS_REVIEW (D10 초본 자동 PASS 보류)
#   초본-스캔.png            → own ONNX OCR(인식 호출 1회 이상), 기대 NEEDS_REVIEW (스캔 안전장치 + 보류)
#   초본-글자층-타인신원.pdf → 같은 파일을 다른 사람 신원으로, 기대 FAIL (IDENTITY_MISMATCH — 확정 FAIL은 그대로)
# 결과: .run/onnx-smoke/results/*.jsonl, 마지막 줄 ONNX_SMOKE_OK 또는 ONNX_SMOKE_FAILED.
set -eu
source "${0:A:h}/lib.sh"
need_venv "$OFFICER"; need_venv "$YOUTH"
"$ROOT/scripts/verify-models.sh" > /dev/null
W="$RUN_DIR/onnx-smoke"; rm -rf "${W:?}"; mkdir -p "$W/set"
(cd "$OFFICER" && .venv/bin/python "$ROOT/handoff/verification/make_upload_set.py" "$W/set" > /dev/null)
cp "$W/set/초본-글자층.pdf" "$W/set/초본-글자층-타인신원.pdf"
cat > "$W/set/manifest.json" <<'JSON'
{"초본-글자층.pdf": {"expect": "NEEDS_REVIEW", "name": "김전북"},
 "초본-스캔.png": {"expect": "NEEDS_REVIEW", "name": "김전북"},
 "초본-글자층-타인신원.pdf": {"expect": "FAIL", "name": "나다른"}}
JSON
(cd "$W" && zsh "$ROOT/handoff/verification/run_corpus.sh" smoke "$W/set")
python3 - "$W/results" <<'PY'
import json, sys
ok = True
expected = {"초본-글자층.pdf": "NEEDS_REVIEW", "초본-스캔.png": "NEEDS_REVIEW",
            "초본-글자층-타인신원.pdf": "FAIL"}
for app in ("savings-officer", "youth"):
    rows = [json.loads(line) for line in open(f"{sys.argv[1]}/smoke-{app}.jsonl")]
    # A missing/duplicate result must not disappear in the dictionary below.
    names = [r.get("doc") for r in rows[1:]]
    if len(rows) != 4 or len(set(names)) != 3 or set(names) != set(expected):
        print(f"{app}: incomplete or duplicate smoke results: {names}")
        ok = False
        continue
    meta, docs = rows[0], {r["doc"]: r for r in rows[1:]}
    pinned = bool(meta["models"]) and meta["models"] == meta["models_pinned"]
    print(f"{app}: models {'== pinned' if pinned else '!= pinned'}"); ok &= pinned
    for name, row in docs.items():
        status = row.get("verdict", {}).get("status"); read = row.get("read", {})
        codes = [c for c, _ in row.get("verdict", {}).get("findings", [])]
        calls = len(row.get("calls", []))
        good = status == expected[name] and row.get("expect") == expected[name]
        if name.endswith(".png"):
            good &= read.get("tier") == "localocr" and read.get("engine") == "own" and calls > 0
        else:
            good &= read.get("engine") == "pdftext"
        if expected[name] == "NEEDS_REVIEW":
            good &= "RESIDENT_ABSTRACT_MANUAL_REVIEW" in codes
        else:
            good &= "IDENTITY_MISMATCH" in codes and "RESIDENT_ABSTRACT_MANUAL_REVIEW" not in codes
        print(f"  {'OK ' if good else 'BAD'} {name}: {status} (expect {row['expect']}) tier={read.get('tier')}/{read.get('engine')} "
              f"ocr_calls={calls} findings={','.join(codes) or '-'}")
        ok &= good
print("ONNX_SMOKE_OK" if ok else "ONNX_SMOKE_FAILED")
sys.exit(0 if ok else 1)
PY
