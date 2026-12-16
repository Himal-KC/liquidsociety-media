#!/usr/bin/env python3
"""Once a day (after 7am Sydney) save followers + recent post numbers to queue/daily/<date>.json."""
import json, os, sys
from datetime import datetime, timezone, timedelta
sys.path.insert(0, os.path.dirname(__file__))
import meta_post as M
syd = datetime.now(timezone.utc) + timedelta(hours=11)
if syd.hour < 7: sys.exit()
f = f"queue/daily/{syd:%Y-%m-%d}.json"
if os.path.exists(f): sys.exit()
os.makedirs("queue/daily", exist_ok=True)
def safe(fn):
    try: return fn()
    except Exception as e: return f"ERR {e}"[:300]
out = {"date": f"{syd:%Y-%m-%d}", "at": f"{syd:%H:%M}"}
out["ig"] = safe(lambda: M.get(M.IG, fields="followers_count,media_count"))
out["fb"] = safe(lambda: M.get(M.PAGE, fields="followers_count,fan_count"))
r = safe(lambda: M.get(f"{M.IG}/media", fields="id,caption,media_product_type,timestamp,like_count,comments_count,permalink", limit=50))
posts = []
if isinstance(r, dict):
    for m in r.get("data", []):
        m["caption"] = (m.get("caption") or "").split("\n")[0][:70]
        m["ins"] = safe(lambda: {d["name"]: d["values"][0]["value"] for d in M.get(f"{m['id']}/insights", metric="views,reach,saved,shares,total_interactions").get("data", [])})
        posts.append(m)
out["posts"] = posts
json.dump(out, open(f, "w"), indent=1, ensure_ascii=False)
print("saved", f)
