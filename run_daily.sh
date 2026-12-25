#!/bin/zsh
# Daily job-finder run (started by launchd at 8:00). Logs to output/run.log.
cd "$(dirname "$0")" || exit 1
mkdir -p output
# One run at a time: the 8:00 launchd run and the dashboard's Refresh button share this lock.
mkdir output/.run.lock 2>/dev/null || { echo "$(date '+%H:%M') a run is already going" >> output/run.log; exit 0; }
date +%s > output/.run.lock/started
trap 'rm -rf output/.run.lock' EXIT
{
  echo "=== $(date '+%Y-%m-%d %H:%M') ==="
  /Library/Frameworks/Python.framework/Versions/3.11/bin/python3 finder.py
  /Library/Frameworks/Python.framework/Versions/3.11/bin/python3 intern_finder.py
} >> output/run.log 2>&1
rc=$?
# Health report every day; posting-survival model once a week (needs 30+ days of history, skips itself until then).
/Library/Frameworks/Python.framework/Versions/3.11/bin/python3 monitor.py >> output/run.log 2>&1
[ "$(date +%u)" = 7 ] && /Library/Frameworks/Python.framework/Versions/3.11/bin/python3 survival.py >> output/run.log 2>&1

# Keep the log short.
tail -n 400 output/run.log > output/run.log.tmp && mv output/run.log.tmp output/run.log

if [ $rc -eq 0 ]; then
  python3 demo_export.py >> output/run.log 2>&1 || echo "demo export failed" >> output/run.log
  msg=$(grep -E "with drafts" output/run.log | tail -1 | sed 's/^ *//')
  osascript -e "display notification \"$msg\" with title \"Job Finder\" subtitle \"New jobs are ready\""
else
  osascript -e 'display notification "The run failed. See ~/job-finder/output/run.log" with title "Job Finder"'
fi
