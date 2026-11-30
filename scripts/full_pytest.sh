#!/bin/zsh
# 전체 pytest (앱 하나씩, 디스크 보호). 사용: scripts/full_pytest.sh [savings-officer|youth|all]
# 11-30 교훈: 전체 실행 한 번이 tmp_path에 약 12GB(youth 7.5GB)를 남기고 지우지 않아 디스크가 가득 찼다.
#  - 시작할 때 여유 공간이 20GB 미만이면 거부한다.
#  - 도는 동안 6GB 미만으로 떨어지면 pytest를 멈춘다.
#  - basetemp·TMPDIR을 .run/pytest-tmp/ 안에 두고, 끝나면(성공·실패 모두) 지운다. 한 번에 하나만 돈다.
# 로그: .run/full-pytest-<앱>-<시각>.log (마지막 줄에 exit·basetemp 크기·남은 공간)
set -u
source "${0:A:h}/lib.sh"
mkdir -p "$RUN_DIR"
lock="$RUN_DIR/full-pytest.lock"
mkdir "$lock" 2>/dev/null || die "전체 pytest가 실행 중이거나 이전 실행 잠금이 남았습니다: $lock (pid 파일 확인)"
print $$ > "$lock/pid"
active_pid= active_base=
cleanup() {
  if [ -n "$active_pid" ] && kill -0 "$active_pid" 2>/dev/null; then
    pkill -TERM -P "$active_pid" 2>/dev/null || true
    kill -TERM "$active_pid" 2>/dev/null || true
    wait "$active_pid" 2>/dev/null || true
  fi
  [ -z "$active_base" ] || rm -rf "${active_base:?}"
  rm -f "$lock/pid"
  rmdir "$lock"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
free_gb() { df -Pk "$ROOT" | awk 'NR==2{print int($4/1048576)}'; }
run_one() {
  local name=$1 app="$APPS/$1"
  need_venv "$app"
  [ "$(free_gb)" -ge 20 ] || { print -u2 "REFUSED: $(free_gb)GB free (20GB 필요)"; return 3; }
  local stamp=$(date +%Y%m%d-%H%M%S); local base="$RUN_DIR/pytest-tmp/$name-$stamp"; local log="$RUN_DIR/full-pytest-$name-$stamp.log"
  mkdir -p "$base/tmp"
  active_base="$base"
  git -C "$ROOT" log --oneline -1 > "$log"
  (cd "$app" && TMPDIR="$base/tmp" .venv/bin/python -m pytest -q -p no:cacheprovider -rs --basetemp="$base/pt" >> "$log" 2>&1) &
  local pid=$!
  active_pid=$pid
  while kill -0 $pid 2>/dev/null; do
    if [ "$(free_gb)" -lt 6 ]; then print "STOPPED: free space $(free_gb)GB < 6GB" >> "$log"; pkill -TERM -P $pid; kill $pid; break; fi
    sleep 10
  done
  wait $pid; local rc=$?
  active_pid=
  print "exit=$rc basetemp_size=$(du -sh "$base" | cut -f1) free_after=$(free_gb)GB" >> "$log"
  rm -rf "${base:?}" && print "basetemp removed" >> "$log"
  active_base=
  print "$name: $(grep -E '^[0-9]+ (passed|failed)|passed|failed' "$log" | tail -1) (log: ${log#$ROOT/})"
  return $rc
}
rc=0
case ${1:-all} in
  all) run_one savings-officer || rc=1; run_one youth || rc=1 ;;
  savings-officer|youth) run_one $1 || rc=1 ;;
  *) die "사용: full_pytest.sh [savings-officer|youth|all]" ;;
esac
exit $rc
