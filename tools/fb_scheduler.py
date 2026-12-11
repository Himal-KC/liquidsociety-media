#!/usr/bin/env python3
"""Post due items from queue/fb_schedule.json to the Facebook Page and (from IG_FROM on) Instagram.
Runs in a loop from GitHub Actions. Skips items more than 3h late. Done keys go to queue/fb_done.txt
(Facebook: <id>, Instagram: <id>@ig)."""
import json, os, sys
from datetime import datetime, timezone, timedelta
sys.path.insert(0, os.path.dirname(__file__))
import meta_post as M
IG_FROM = "2026-12-11T05:40Z"   # Windsor stopped working here; own app posts Instagram from now on
BASE = "https://himal-kc.github.io/liquidsociety-media/"
S = json.load(open("queue/fb_schedule.json"))
done_f = "queue/fb_done.txt"
done = set(open(done_f).read().split()) if os.path.exists(done_f) else set()
now = datetime.now(timezone.utc)
log = []
for x in S:
    at = datetime.strptime(x["at"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)
    if at > now: continue
    jobs = [("fb", x["id"])]
    if x["at"] >= IG_FROM and x.get("ig", True): jobs.append(("ig", x["id"] + "@ig"))
    for plat, key in jobs:
        if key in done: continue
        if now - at > timedelta(hours=7):
            res = "SKIP too late"
        else:
            j = {"type": x["type"], "url": x["url"], "caption": x.get("caption", "")}
            if x["type"] == "reel": j["cover"] = BASE + f"covers/{x['slug']}.jpg"
            try: res = M.fb_post(j) if plat == "fb" else M.ig_post(j)
            except Exception as e: res = f"ERR {e}"
        if str(res).startswith("ERR") and now - at < timedelta(hours=6):
            print(key, res, "(will retry next run)"); continue
        done.add(key); log.append(f"{now:%Y-%m-%d %H:%M}Z {plat.upper()} {x['id']} -> {res}")
        print(log[-1])
if log:
    open(done_f, "w").write("\n".join(sorted(done)) + "\n")
    with open("queue/fb_log.txt", "a") as f: f.write("\n".join(log) + "\n")
else:
    print("nothing due")
