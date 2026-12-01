2026-12-01 ON:IT reading certainty verification

REPORT.txt and RESULTS.json describe final gates. PLAN.txt and TOOLING-NOTES.txt
explain scope and preserved first failures. Original prior14/prior24 evidence is
under policy-final-20261201; derived freezes here are reused regression, not new
independent samples. new-controls is an authored, pre-inference frozen cohort.

Single-clone actual HTTP + browser reproduction (fresh synthetic DBs required):
  scripts/setup.sh
  scripts/fetch-models.sh                 # or --from <offline-model-directory>
  npm install --prefix .run/browser-tools --no-save --ignore-scripts playwright-core@1.65.1
  # Requires installed matching Chromium cache; no real documents or credentials.
  ONIT_AUDIT_OUTPUT="$PWD/.run/certainty-e2e" apps/savings-officer/.venv/bin/python handoff/verification/certainty-final-20261201/api_browser.py

Use an empty output directory. Existing published outputs are never overwritten.
Savings API8000 and UI8151, youth API8160/UI8161 must be free; the script stops
only its own servers. Four savings support rows are explicit fixture data;
the resident original and HTTP uploads use actual readers. Do not count fixture
support rows as OCR performance. This is not deployment or production DB work.

For full pytest use scripts/full_pytest.sh all after pinned models and synthetic
fonts (handoff06), and keep its resource guard. For CI/parity/frontends/real ONNX:
  scripts/test-all.sh --onnx
