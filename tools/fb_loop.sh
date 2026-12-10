#!/bin/bash
# Keep checking the Facebook schedule every 5 min for ~5h30m, saving progress after each run.
git config user.name "meta-poster"; git config user.email "meta-poster@users.noreply.github.com"
end=$(( $(date +%s) + 19800 ))
while [ $(date +%s) -lt $end ]; do
  git pull -q --rebase || true
  python3 tools/fb_scheduler.py
  git add queue/fb_done.txt queue/fb_log.txt 2>/dev/null || true
  if ! git diff --cached --quiet; then git commit -qm "FB schedule progress [skip ci]"; git push -q || (git pull -q --rebase && git push -q); fi
  sleep 300
done
