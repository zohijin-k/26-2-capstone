#!/bin/zsh
# 두배적금 공식 실행: officer API(8000, 실제 OCR) + 담당자 화면(5174) + 신청자 화면(5173). 백그라운드로 띄우고 준비될 때까지 기다린다.
# 끄기: scripts/stop.sh savings. 로그: .run/savings-*.log. 데이터: apps/savings-officer/demo/demo.db·demo/storage/ (합성 전용).
set -eu
source "${0:A:h}/lib.sh"
need_venv "$OFFICER"; [ -f "$OFFICER/.env" ] || die "apps/savings-officer/.env 없음 — scripts/setup.sh"
for p in $OFFICER_API_PORT $OFFICER_UI_PORT $APPLICANT_UI_PORT; do port_free $p || die "포트 $p 사용 중 (scripts/stop.sh savings 또는 다른 서버 확인)"; done
(cd "$OFFICER" && .venv/bin/python -c "from engine_v2.tools.fetch_own_models import verify_models; verify_models()") \
  || die "OCR 모델 없음/해시 불일치 — scripts/fetch-models.sh"
mkdir -p "$RUN_DIR"
start() { local name=$1 dir=$2; shift 2; (cd "$dir" && nohup "$@" > "$RUN_DIR/$name.log" 2>&1 & print $! > "$RUN_DIR/$name.pid"); }
start savings-api "$OFFICER" .venv/bin/python -m uvicorn demo.backend.main:app --env-file .env --host 127.0.0.1 --port $OFFICER_API_PORT
start savings-officer-ui "$OFFICER/demo/frontend" node node_modules/vite/bin/vite.js --port $OFFICER_UI_PORT --strictPort
start savings-applicant-ui "$APPLICANT/demo/frontend" node node_modules/vite/bin/vite.js --port $APPLICANT_UI_PORT --strictPort
print -n "officer API 준비 대기(첫 기동은 OCR 작업 프로세스가 모델을 불러오는 데 약 40초)"
for i in {1..120}; do
  if curl -fsS "http://127.0.0.1:$OFFICER_API_PORT/api/health" 2>/dev/null | grep -q '"worker": *"idle"'; then print " — ok"; break; fi
  [ $i = 120 ] && { print; die "officer API가 준비되지 않음 — $RUN_DIR/savings-api.log"; }
  print -n "."; sleep 2
done
print "신청자 화면  http://localhost:$APPLICANT_UI_PORT"
print "담당자 화면  http://localhost:$OFFICER_UI_PORT   (비밀번호: apps/savings-officer/.env 의 OFFICER_PASSWORD)"
print "API 문서     http://localhost:$OFFICER_API_PORT/docs"
