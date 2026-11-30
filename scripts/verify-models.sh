#!/bin/zsh
# 모델 해시 확인: 받은 파일 = 각 앱 fetch_own_models.ASSETS 고정값 = 각 앱 공통 OCR manifest의 models = apps/SOURCES.json.
set -eu
source "${0:A:h}/lib.sh"
need_venv "$OFFICER"; need_venv "$YOUTH"
python3 "$ROOT/scripts/check_sources.py" --models-only
for app in "$OFFICER" "$YOUTH"; do
  (cd "$app" && .venv/bin/python -c "from engine_v2.tools.fetch_own_models import verify_models; verify_models()") \
    || die "${app:t}: 모델 파일 해시 불일치 또는 없음 — scripts/fetch-models.sh"
  print "${app:t}: MODELS_MATCH_PINNED"
  shasum -a 256 "$app"/engine_v2/models/own/* | sed "s|$ROOT/||"
done
