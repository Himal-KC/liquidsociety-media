#!/usr/bin/env python3
"""Post due items from queue/fb_schedule.json to the Facebook Page only.
Runs every ~10 min from GitHub Actions. Skips items more than 3h late. Done ids go to queue/fb_done.txt."""
import json, os, sys, time
from datetime import datetime, timezone, timedelta
sys.path.insert(0, os.path.dirname(__file__))
import meta_post as M
S = json.load(open("queue/fb_schedule.json"))
done_f = "queue/fb_done.txt"
done = set(open(done_f).read().split()) if os.path.exists(done_f) else set()
now = datetime.now(timezone.utc)
log = []
for x in S:
    if x["id"] in done: continue
    at = datetime.strptime(x["at"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)
    if at > now: continue
    if now - at > timedelta(hours=3):
        res = "SKIP too late"
    else:
        try: res = M.fb_post({"type": x["type"], "url": x["url"], "caption": x.get("caption", "")})
        except Exception as e: res = f"ERR {e}"
    if str(res).startswith("ERR") and now - at < timedelta(hours=1):
        print(x["id"], res, "(will retry next run)"); continue
    done.add(x["id"]); log.append(f"{now:%Y-%m-%d %H:%M}Z {x['id']} -> {res}")
    print(log[-1])
if log:
    open(done_f, "w").write("\n".join(sorted(done)) + "\n")
    with open("queue/fb_log.txt", "a") as f: f.write("\n".join(log) + "\n")
else:
    print("nothing due")
