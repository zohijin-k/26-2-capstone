#!/bin/zsh
# OCR 모델(PP-OCRv5 det/rec ONNX + 한국어 사전)을 한 번 받아 officer·youth에 두고 고정 SHA-256으로 확인한다.
#   scripts/fetch-models.sh               공개 주소에서 받기 (engine_v2/tools/fetch_own_models.py ASSETS)
#   scripts/fetch-models.sh --from DIR    폐쇄망: 미리 받은 파일 3개(det.onnx, rec.onnx, korean_dict.txt)를 복사 후 확인
# 모델 파일은 Git에 올리지 않는다(apps/*/.gitignore). 라이선스: handoff/10.
set -eu
source "${0:A:h}/lib.sh"
need_venv "$OFFICER"
dest="engine_v2/models/own"
if [ "${1:-}" = "--from" ]; then
  src="${2:?--from DIR}"; mkdir -p "$OFFICER/$dest"
  for f in det.onnx rec.onnx korean_dict.txt; do cp "$src/$f" "$OFFICER/$dest/$f"; done
else
  (cd "$OFFICER" && .venv/bin/python -m engine_v2.tools.fetch_own_models)
fi
mkdir -p "$YOUTH/$dest"
for f in det.onnx rec.onnx korean_dict.txt; do cp "$OFFICER/$dest/$f" "$YOUTH/$dest/$f"; done
exec "${0:A:h}/verify-models.sh"
