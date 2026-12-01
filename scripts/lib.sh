# 공통 설정 (다른 scripts/*.sh가 source 한다). 저장소 루트·앱 경로·포트.
ROOT="${0:A:h:h}"
APPS="$ROOT/apps"
OFFICER="$APPS/savings-officer"
APPLICANT="$APPS/savings-applicant"
YOUTH="$APPS/youth"
RUN_DIR="${ONIT_RUN_DIR:-$ROOT/.run}"          # 로그·pid (Git 무시)
# 공식 개발 포트 (handoff/06). 두배적금 API는 8000 고정; 화면 포트만 환경변수로 바꿀 수 있다.
OFFICER_API_PORT=8000; OFFICER_UI_PORT=${OFFICER_UI_PORT:-5174}; APPLICANT_UI_PORT=${APPLICANT_UI_PORT:-5173}
YOUTH_API_PORT=${YOUTH_API_PORT:-8010}; YOUTH_UI_PORT=${YOUTH_UI_PORT:-5183}
# 외부 전송 기능은 언제나 끈다 (합성 데이터 개발 환경).
export JBAI_API_KEY= JBAI_ALLOW_REAL_DOCS=false PROGRAM_LLM_ENABLED=false
die() { print -u2 "오류: $*"; exit 1; }
need_venv() { [ -x "$1/.venv/bin/python" ] || die "$1/.venv 없음 — 먼저 scripts/setup.sh"; }
# lsof can block on unrelated mounts; BSD nc -G silently misdetects busy
# Linux ports. Probe both loopback families with Python's portable socket API.
port_free() {
  python3 - "$1" <<'PY'
import socket
import sys
for address in ("127.0.0.1", "::1"):
    try:
        with socket.create_connection((address, int(sys.argv[1])), timeout=.5):
            sys.exit(1)
    except OSError:
        pass
sys.exit(0)
PY
}
