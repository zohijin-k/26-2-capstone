#!/bin/zsh
# usage: run_corpus.sh LABEL CLONE_ROOT CORPUS_DIR [CORPUS_DIR...] — real-ONNX read + business verdict, both repos, sequential.
# CLONE_ROOT holds 26-2-savings-officer and 26-2-youth, each with .venv and hash-checked models (handoff/06 §1-2).
# Uses run_common_ocr.py in this folder. Writes ./results/<LABEL>-<repo>.jsonl and ./logs/ under the current directory.
set -u
V="$PWD"; L="$1"; W="${2:A}"; shift 2
RUN="${0:A:h}/run_common_ocr.py"
mkdir -p "$V/results" "$V/logs"
manifests=(); for c in "$@"; do manifests+=("${c:A}/manifest.json"); done
for r in 26-2-savings-officer:double_savings 26-2-youth:job_package; do
  repo=${r%%:*}; prog=${r##*:}
  out="$V/results/$L-$repo.jsonl"
  (cd "$W/$repo" && env -u OCR_READ_ISOLATION .venv/bin/python -W ignore -I "$RUN" . $prog "$out" "${manifests[@]}" > "$V/logs/$L-$repo.log" 2>&1)
  echo "$repo $(git -C $W/$repo rev-parse --short HEAD) dirty=$(git -C $W/$repo status --porcelain -uno | wc -l | tr -d ' ') rows=$(grep -c '"doc"' $out)"
done
echo "run_corpus done $L"
