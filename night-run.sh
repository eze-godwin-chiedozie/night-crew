#!/bin/sh
# Night Crew 6-hour unattended run: Omega agent pass + crew triage pass
# every 15 minutes, timestamped log. Resume-safe: checkpoint on disk,
# finished issues are never redone. Free offline echo model, no API key.
set -u
cd "$(dirname "$0")"
mkdir -p runs
LOG="runs/night-shift-6h.log"
OMEGA="${OMEGA_BIN:-omega}"
HOURS="${HOURS:-6}"
END=$(( $(date +%s) + HOURS * 3600 ))
pass=0
echo "$(date -u +%FT%TZ) night-run start: ${HOURS}h unattended, omega=$OMEGA" >> "$LOG"
while [ "$(date +%s)" -lt "$END" ]; do
  pass=$((pass + 1))
  echo "$(date -u +%FT%TZ) pass $pass start" >> "$LOG"
  "$OMEGA" run --spec omega.agent.json \
    --input "Triage pass $pass: label new issues, checker verifies, flag high priority for human approval" \
    >> "$LOG" 2>&1 || echo "$(date -u +%FT%TZ) omega pass $pass exit=$?" >> "$LOG"
  python3 run_night_shift.py >> "$LOG" 2>&1 \
    || echo "$(date -u +%FT%TZ) crew pass $pass exit=$?" >> "$LOG"
  echo "$(date -u +%FT%TZ) pass $pass done; sleeping 900s" >> "$LOG"
  # sleep until next pass or end, whichever is sooner
  NOW=$(date +%s); LEFT=$((END - NOW))
  [ "$LEFT" -le 0 ] && break
  [ "$LEFT" -gt 900 ] && LEFT=900
  sleep "$LEFT"
done
echo "$(date -u +%FT%TZ) night-run finish: $pass passes, morning report in runs/morning-report.md" >> "$LOG"
