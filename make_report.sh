#!/usr/bin/env bash
# Parse the migration log and generate an HTML sign-off report.
#
# Usage: bash make_report.sh [migration.log] [report.html] [validation.log]
#
# validation.log is optional: create it with  pytest -q | tee validation.log
set -euo pipefail

LOG="${1:-migration.log}"
OUT="${2:-report.html}"
VALIDATION_LOG="${3:-validation.log}"

if [ ! -f "$LOG" ]; then
  echo "Log file not found: $LOG" >&2
  exit 1
fi

escape_html() {
  sed 's/&/\&amp;/g; s/</\&lt;/g; s/>/\&gt;/g'
}

ok=$(grep -c "INFO OK " "$LOG" || true)
failed=$(grep -c "ERROR FAIL " "$LOG" || true)
total=$((ok + failed))

elapsed=$(grep "INFO SUMMARY" "$LOG" | tail -1 | sed -n 's/.*elapsed=\([0-9.]*\)s.*/\1/p' || true)
elapsed="${elapsed:-n/a}"

if [ "$failed" -eq 0 ] && [ "$total" -gt 0 ]; then
  status="PASS"
  color="#1a7f37"
else
  status="REVIEW NEEDED"
  color="#cf222e"
fi

# One table row per failure (or a single "none" row)
failure_rows=""
while IFS= read -r line; do
  [ -z "$line" ] && continue
  safe=$(printf '%s' "$line" | escape_html)
  failure_rows="${failure_rows}<tr><td>${safe}</td></tr>"
done < <(grep "ERROR FAIL " "$LOG" || true)
[ -z "$failure_rows" ] && failure_rows="<tr><td>None</td></tr>"

# Optional pytest summary line
validation_line="Not provided"
if [ -f "$VALIDATION_LOG" ]; then
  validation_line=$(tail -n 1 "$VALIDATION_LOG" | escape_html)
fi

generated=$(date "+%Y-%m-%d %H:%M:%S")

cat > "$OUT" <<EOF
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Migration Sign-off Report</title>
<style>
  body { font-family: Arial, sans-serif; max-width: 720px; margin: 2rem auto; color: #222; }
  h1 { margin-bottom: 0; }
  .status { font-size: 1.4rem; font-weight: bold; color: ${color}; }
  table { border-collapse: collapse; width: 100%; margin: 1rem 0; }
  th, td { border: 1px solid #ccc; padding: 8px; text-align: left; }
  th { background: #f3f3f3; }
</style>
</head>
<body>
<h1>Migration Sign-off Report</h1>
<p>Generated: ${generated}</p>
<p class="status">Status: ${status}</p>

<h2>Summary</h2>
<table>
  <tr><th>Total records</th><td>${total}</td></tr>
  <tr><th>Migrated OK</th><td>${ok}</td></tr>
  <tr><th>Failed</th><td>${failed}</td></tr>
  <tr><th>Elapsed time</th><td>${elapsed}s</td></tr>
  <tr><th>Validation result</th><td>${validation_line}</td></tr>
</table>

<h2>Failures</h2>
<table>
  <tr><th>Log entry</th></tr>
  ${failure_rows}
</table>
</body>
</html>
EOF

echo "Report written to ${OUT}"
