#!/bin/bash
# Keep checking the schedule every 5 min for ~55 min (then restart, which also reloads the key), saving progress after each run.
git config user.name "meta-poster"; git config user.email "meta-poster@users.noreply.github.com"
end=$(( $(date +%s) + 3300 ))
while [ $(date +%s) -lt $end ]; do
  git pull -q --rebase || true
  python3 tools/fb_scheduler.py
  python3 tools/cleanup_media.py
  python3 tools/daily_stats.py || true
  git add queue/fb_done.txt queue/fb_log.txt queue/daily 2>/dev/null || true
  if ! git diff --cached --quiet; then git add -A reels stories; git commit -qm "FB schedule progress"; git push -q || (git pull -q --rebase && git push -q); fi
  sleep 300
done
