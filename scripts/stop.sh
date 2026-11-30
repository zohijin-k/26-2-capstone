#!/bin/zsh
# 이 스크립트들이 띄운 서버만 끈다(.run/*.pid). 사용: scripts/stop.sh [savings|youth|all]
set -u
source "${0:A:h}/lib.sh"
which=${1:-all}
for f in "$RUN_DIR"/*.pid(N); do
  name=${f:t:r}
  [[ $which = all || $name = $which-* ]] || continue
  pid=$(<"$f"); if kill -0 $pid 2>/dev/null; then pkill -TERM -P $pid 2>/dev/null; kill -TERM $pid 2>/dev/null; print "stopped $name ($pid)"; fi
  rm -f "$f"
done
