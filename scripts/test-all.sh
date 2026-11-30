#!/bin/zsh
# 회귀 시험 묶음. 사용: scripts/test-all.sh [--full] [--onnx]
#   기본: 출처·공통 OCR·모델 고정값 확인 → officer·youth CI 필수 시험(OCR 없이) → 세 프런트(형식·빌드·lint·Node 시험)
#   --onnx: 실제 PP-OCRv5 ONNX로 합성 초본을 두 사업에서 판독·판정 (scripts/onnx_smoke.sh, 모델 필요)
#   --full: 두 백엔드 전체 pytest (scripts/full_pytest.sh — 디스크 20GB 이상 필요, 약 20~40분)
set -u
source "${0:A:h}/lib.sh"
results=()
step() { local label=$1; shift; print "\n=== $label"; if "$@"; then results+=("PASS  $label"); else results+=("FAIL  $label"); fi; }
ci_backend() {
  local app=$1; need_venv "$app"
  mkdir -p "$RUN_DIR"; local tmp=$(mktemp -d "$RUN_DIR/ci-tmp.XXXXXX")
  (cd "$app" && CI_SYNTHETIC_ROOT="$tmp" PYTHONPATH=.github/ci/safety:. ENGINE_V2_OCR=off .venv/bin/python .github/ci/backend.py)
  local rc=$?; rm -rf "${tmp:?}"; return $rc   # 한 번에 1.4~1.8GB를 남기므로 바로 지운다
}
frontend_ci() { (cd "$1/demo/frontend" && node node_modules/typescript/bin/tsc -b && npm run build && npm run lint && node ../../.github/ci/frontend.mjs); }
shared_styles() { (cd "$YOUTH/demo/frontend" && node scripts/sync-shared-styles.mjs --check ../../../savings-applicant/demo/frontend); }
applicant_frontend() { (cd "$APPLICANT/demo/frontend" && npm run lint && npm run build && node --test tests/*.test.ts src/forms/*.test.ts); }
step "출처·공통 OCR·모델 고정값 (check_sources.py)" python3 "$ROOT/scripts/check_sources.py"
step "합성 대체 서식·로고 (make_synthetic_assets.py --check)" "$OFFICER/.venv/bin/python" "$ROOT/scripts/make_synthetic_assets.py" --check
step "savings-officer CI 필수 백엔드 시험" ci_backend "$OFFICER"
step "youth CI 필수 백엔드 시험" ci_backend "$YOUTH"
step "savings-officer 프런트" frontend_ci "$OFFICER"
step "youth 프런트" frontend_ci "$YOUTH"
step "savings-applicant 프런트" applicant_frontend
step "신청자 화면 공용 디자인 파일 일치 (youth ↔ savings-applicant)" shared_styles
[[ " $* " = *" --onnx "* ]] && step "실제 ONNX 판독 (onnx_smoke.sh)" "$ROOT/scripts/onnx_smoke.sh"
[[ " $* " = *" --full "* ]] && step "전체 pytest (full_pytest.sh all)" "$ROOT/scripts/full_pytest.sh" all
print "\n=== 요약"; print -l $results
[[ ${(j: :)results} != *FAIL* ]]
