#!/usr/bin/env bash
# AC-09 返场复跑：T20 全部 8 个原生结构/冒烟案（contract 钉名脚本）
set -u
cd "$(dirname "$0")/../contract"
export SIGNET_BASE_URL='http://127.0.0.1:8124'
export SIGNET_STATE_REPO='C:/myFolder/dsh/ai-registry/辅助开发平台/iteration-1/workspaces/t20-impl/verify/state'
export SIGNET_PLATFORM_REPO='C:/myFolder/dsh/ai-registry/辅助开发平台/iteration-1'
export PYTHONUTF8=1
EV='../evidence'
pass=0; total=0
run_case() {
  cid="$1"; script="$2"; shift 2
  start=$(date +%s)
  python "$script" "$@" > "$EV/ac09-$cid.log" 2>&1
  rc=$?
  end=$(date +%s)
  if [ $rc -eq 0 ]; then status=PASS; else status="FAIL(rc=$rc)"; fi
  printf '%-32s %-12s %ss\n' "$cid" "$status" "$((end-start))"
  [ $rc -eq 0 ]
}
for spec in \
  "case-structure-routes|case-structure-routes.py|" \
  "case-structure-imports|case-structure-imports.py|" \
  "case-structure-createapp|case-structure-createapp.py|" \
  "case-structure-boundary|case-structure-boundary.py|" \
  "case-diff-scope|case-diff-scope.py|" \
  "case-step-commits|case-step-commits.py|" \
  "case-baseline-count|case-baseline-count.py|" \
  "case-behavior-smoke|case-behavior-smoke.py|" \
; do
  cid="${spec%%|*}"; rest="${spec#*|}"; script="${rest%%|*}"; args="${rest#*|}"
  total=$((total+1))
  if run_case "$cid" "$script" $args; then pass=$((pass+1)); fi
done
echo "RESULT total=$total pass=$pass fail=$((total-pass))"
