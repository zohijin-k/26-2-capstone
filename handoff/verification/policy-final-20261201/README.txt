최종 정책 감사 검증 증거 (2026-12-01 Asia/Seoul)

공식 진입점: handoff/19-final-policy-audit.md. RESULTS.json과 REPORT.txt가 이번 실행의 최종 요약이다.
기존 v3 회귀23PDF/24사업사례와 새 독립12PDF/14사업사례를 합산하지 않는다.
문서 audit 전후는 documentation-before/after.txt; 실행 판정 결함 red/green이 아니라 문서 오류 정정이다.

단일 clone 루트에서 scripts/setup.sh, scripts/fetch-models.sh, scripts/verify-models.sh 후:
- scripts/test-all.sh --onnx
- scripts/run-savings.sh / scripts/run-youth.sh / apps/savings-officer/.venv/bin/python scripts/e2e_smoke.py / scripts/stop.sh
- 기본 전체 pytest: scripts/full_pytest.sh all (20GB 시작 여유 필요)
- 성공 tmp즉시정리 전체 재실행: apps/youth/.venv/bin/python handoff/verification/policy-final-20261201/run_full_recheck.py --output .run/policy-full-repeat-1
  출력 디렉터리가 이미 있으면 거부하며 실패/중단 tmp를 새 디렉터리에 보존한다. 기존 run_full.py는 이번 고정 실행의 원본이라 기존 로그 위에 실행하지 않는다.
- 기존 v3 회귀 재실행: apps/youth/.venv/bin/python handoff/verification/policy-final-20261201/regression-v3/rerun_equivalent.py --root . --app youth --output .run/v3-repeat-youth.json
  savings도 해당 venv와 --app savings-officer로 실행. evaluate.py는 이번 최초 실행의 정확 HEAD 동결 원본이다. rerun_equivalent.py는 원본 평가기 hash와 frozen source hash를 확인하여 이후 같은 소스의 Git head에서도 실행한다. 새 독립 평가로 세지 않는다.
- 새 독립셋: apps/youth/.venv/bin/python handoff/verification/policy-final-20261201/new-independent/evaluate.py --app youth --output .run/new-repeat-youth.json
  savings도 해당 venv와 --app savings-officer로 실행. 원래 gold/생성기/평가기/input/source/model freeze와 최초 결과를 보존한다.

single-clone-*는62e6b70 별도 clone에서 fresh setup(실제 디렉터리 venv/node_modules)·오프라인 모델복사·동일 해시 검증·시험·E2E·독립셋 결과 재현이다. 같은 호스트/캐시이며 새 호스트 검증은 아니다.
기존5173의 타 프로젝트를 보존해 기본 전체 서버 실행은 거부됐고, API-only 동등 E2E를 별도로 수행했다. 전체 UI 동작은 첫 격리 clone의 browser/results와 browser-workflow/results에 있다.

정책 원문 PDF는 다운로드 주소와 해시만 policy-sources.json에 보존, 원본은 로컬 .run/policy-sources에만 있다.
새 독립 PDF의 내장 글꼴 exact upstream hash/NOTICE는 font-license-verification.json·FONT-RIGHTS-ADDENDUM.txt·DROID-NOTICE.txt에 있다. broader project/PyMuPDF/model/R6/R9 권리는 미결이다.
SHA256SUMS.txt는 자신을 제외한 이 폴더의 최종 파일 바이트에 적용한다. 기관 실제 수령 상태는 바꾸지 않는다: DELIVERY_PENDING.
