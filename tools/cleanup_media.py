#!/usr/bin/env python3
"""Delete reel/story files whose scheduled posts are all more than 2 days old, so the Pages site stays small."""
import json, os, subprocess
from datetime import datetime, timezone, timedelta
S = json.load(open("queue/fb_schedule.json"))
cut = (datetime.now(timezone.utc) - timedelta(days=2)).strftime("%Y-%m-%dT%H:%MZ")
need = {}
for x in S:
    f = x["url"].split("liquidsociety-media/")[1]
    need[f] = max(need.get(f, ""), x["at"])
gone = [f for f, last in need.items() if last < cut and os.path.exists(f)]
for f in gone: subprocess.run(["git", "rm", "-q", f])
print("removed", len(gone))
