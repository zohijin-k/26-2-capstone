#!/bin/zsh
# usage: run_corpus.sh LABEL CORPUS_DIR [CORPUS_DIR...] — real-ONNX read + business verdict, both backends, sequential.
# Runs apps/savings-officer (두배적금) and apps/youth (취업지원패키지) of this repository, each with its .venv and hash-checked
# models (scripts/setup.sh, scripts/fetch-models.sh). Uses run_common_ocr.py in this folder.
# Writes ./results/<LABEL>-<app>.jsonl and ./logs/ under the current directory.
set -eu
V="$PWD"; L="$1"; shift
APPS="${0:A:h:h:h}/apps"
RUN="${0:A:h}/run_common_ocr.py"
mkdir -p "$V/results" "$V/logs"
manifests=(); for c in "$@"; do manifests+=("${c:A}/manifest.json"); done
for r in savings-officer:double_savings youth:job_package; do
  app=${r%%:*}; prog=${r##*:}
  out="$V/results/$L-$app.jsonl"
  (cd "$APPS/$app" && env -u OCR_READ_ISOLATION .venv/bin/python -W ignore -I "$RUN" . $prog "$out" "${manifests[@]}" > "$V/logs/$L-$app.log" 2>&1)
  echo "$app $(git -C "$APPS/$app" rev-parse --short HEAD) dirty=$(git -C "$APPS/$app" status --porcelain -uno -- . | wc -l | tr -d ' ') rows=$(grep -c '"doc"' $out)"
done
