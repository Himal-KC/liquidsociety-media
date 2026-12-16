#!/usr/bin/env python3
"""Post queued jobs to Instagram + Facebook Page via the Meta Graph API.
Job file (queue/*.json): {"type":"story"|"reel","url":"https://...mp4","caption":"...","cover":"https://...jpg","ig":true,"fb":true}
Special job {"type":"check"} only verifies the token."""
import json, os, sys, time, glob, urllib.request, urllib.parse, shutil
V = "v27.0"; G = f"https://graph.facebook.com/{V}"
TOK = os.environ["META_PAGE_TOKEN"].strip()
PAGE = os.environ.get("META_PAGE_ID", "1229604473559180")
IG = os.environ.get("META_IG_ID", "17841466273403051")

def req(method, url, data=None, headers=None):
    body = urllib.parse.urlencode(data).encode() if data is not None else None
    r = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(r, timeout=120) as f: return json.loads(f.read() or b"{}")
    except urllib.error.HTTPError as e:
        t = e.read().decode(errors="replace").replace(TOK, "***")
        raise RuntimeError(f"HTTP {e.code}: {t[:600]}")

def get(path, **q): q["access_token"] = TOK; return req("GET", f"{G}/{path}?" + urllib.parse.urlencode(q))
def post(path, **d): d["access_token"] = TOK; return req("POST", f"{G}/{path}", d)

def ig_wait(cid):
    for _ in range(60):
        s = get(cid, fields="status_code,status").get("status_code")
        if s == "FINISHED": return
        if s in ("ERROR", "EXPIRED"): raise RuntimeError(f"IG container {s}: {get(cid, fields='status')}")
        time.sleep(10)
    raise RuntimeError("IG container timeout")

def ig_post(j):
    d = {"video_url": j["url"]}
    if j["type"] == "story": d["media_type"] = "STORIES"
    else:
        d.update(media_type="REELS", caption=j.get("caption", ""), share_to_feed="true")
        if j.get("cover"): d["cover_url"] = j["cover"]
    cid = post(f"{IG}/media", **d)["id"]; ig_wait(cid)
    return post(f"{IG}/media_publish", creation_id=cid)["id"]

def fb_post(j):
    edge = "video_stories" if j["type"] == "story" else "video_reels"
    st = post(f"{PAGE}/{edge}", upload_phase="start")
    vid = st["video_id"]
    req("POST", f"https://rupload.facebook.com/video-upload/{V}/{vid}", None,
        {"Authorization": f"OAuth {TOK}", "file_url": j["url"]})
    for _ in range(30):
        ss = get(vid, fields="status").get("status", {})
        if ss.get("uploading_phase", {}).get("status") == "complete" or ss.get("video_status") in ("ready", "upload_complete", "processing"): break
        time.sleep(5)
    fin = {"upload_phase": "finish", "video_id": vid}
    if j["type"] == "reel": fin.update(video_state="PUBLISHED", description=j.get("caption", ""))
    r = post(f"{PAGE}/{edge}", **fin)
    return r.get("post_id") or vid

def main():
    jobs = sorted(glob.glob("queue/[0-9]*.json"))
    if not jobs: print("nothing queued"); return
    os.makedirs("queue/log", exist_ok=True); os.makedirs("queue/done", exist_ok=True)
    for p in jobs:
        j = json.load(open(p)); name = os.path.basename(p); res = {"job": name, "at": time.strftime("%Y-%m-%d %H:%M:%SZ", time.gmtime())}
        if j["type"] == "list":
            try:
                res["reels"] = get(f"{PAGE}/video_reels", fields="id,description,created_time", limit=5).get("data", [])
                res["stories"] = get(f"{PAGE}/stories").get("data", [])[:5]
            except Exception as e: res["err"] = str(e)
        elif j["type"] == "stats":
            def safe(f):
                try: return f()
                except Exception as e: return f"ERR {e}"[:300]
            res["ig_account"] = safe(lambda: get(IG, fields="username,followers_count,follows_count,media_count"))
            media=[]; url=f"{IG}/media"; after=None
            for _ in range(6):
                q=dict(fields="id,caption,media_type,media_product_type,timestamp,like_count,comments_count,permalink", limit=50)
                if after: q["after"]=after
                r=safe(lambda: get(f"{IG}/media", **q))
                if isinstance(r,str): res["media_err"]=r; break
                media+=r.get("data",[]); after=r.get("paging",{}).get("cursors",{}).get("after")
                if not r.get("paging",{}).get("next"): break
            for m in media:
                m["caption"]=(m.get("caption") or "")[:80]
                mt="views,reach,saved,shares,total_interactions" if m.get("media_product_type")=="REELS" else "reach,saved,shares,total_interactions"
                m["ins"]=safe(lambda: {d["name"]:d["values"][0]["value"] for d in get(f"{m['id']}/insights", metric=mt).get("data",[])})
            res["media"]=media
            res["stories"]=safe(lambda: get(f"{IG}/stories", fields="id,timestamp,media_type").get("data",[]))
            res["ig_insights"]=safe(lambda: get(f"{IG}/insights", metric="reach,follower_count", period="day"))
            res["fb_page"]=safe(lambda: get(PAGE, fields="name,followers_count,fan_count"))
            res["fb_reels"]=safe(lambda: get(f"{PAGE}/video_reels", fields="id,description,created_time,likes.summary(true),comments.summary(true)", limit=50).get("data",[]))
            res["token_scopes"]=safe(lambda: get("debug_token", input_token=TOK).get("data",{}).get("scopes"))
        elif j["type"] == "check":
            for k, f in (("page", lambda: get(PAGE, fields="name,id")), ("ig", lambda: get(IG, fields="username,followers_count")),
                         ("token", lambda: get("debug_token", input_token=TOK).get("data", {}))):
                try:
                    v = f()
                    if k == "token": v = {x: v.get(x) for x in ("type", "is_valid", "expires_at", "data_access_expires_at", "scopes")}
                    res[k] = v
                except Exception as e: res[k] = f"ERR {e}"
        else:
            if j.get("ig", True):
                try: res["ig"] = ig_post(j)
                except Exception as e: res["ig"] = f"ERR {e}"
            if j.get("fb", True):
                try: res["fb"] = fb_post(j)
                except Exception as e: res["fb"] = f"ERR {e}"
        print(json.dumps(res, indent=1))
        json.dump(res, open(f"queue/log/{name}", "w"), indent=1)
        shutil.move(p, f"queue/done/{name}")

if __name__ == "__main__": main()
