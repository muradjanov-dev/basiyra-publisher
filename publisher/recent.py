"""Oxirgi Instagram postlarini ko'rsatadi (takrorlarni topish uchun)."""
import json, os, sys, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from publish import http, GRAPH, clean_token
ROOT = Path(__file__).resolve().parent.parent
acc = json.loads((ROOT / "config" / "accounts.json").read_text())["basiyra_mind"]
tok = clean_token(os.environ.get(acc["token_secret"]))
d = http("GET", f"{GRAPH}/{acc['ig_user_id']}/media", {"fields": "id,timestamp,media_type,caption,permalink", "limit": 40, "access_token": tok}).get("data", [])
cnt = collections.Counter((m.get("caption") or "")[:60] for m in d)
for m in d:
    c = (m.get("caption") or "").replace("\n", " ")[:60]
    print(m["timestamp"], m["media_type"], m["permalink"], "x%d" % cnt[c[:60]] if cnt[c[:60]] > 1 else "", "|", c)
try:
    lim = http("GET", f"{GRAPH}/{acc['ig_user_id']}/content_publishing_limit", {"fields": "config,quota_usage", "access_token": tok})
    print("limit:", lim)
except Exception as e:
    print("limit err", e)
