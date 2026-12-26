"""Takror karusellarni o'chiradi: «Katta o'zgarish…» karuselining eng birinchisi qoladi, qolgan nusxalar o'chiriladi."""
import json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from publish import http, GRAPH, clean_token, _norm, notify
ROOT = Path(__file__).resolve().parent.parent
acc = json.loads((ROOT / "config" / "accounts.json").read_text())["basiyra_mind"]
tok = clean_token(os.environ.get(acc["token_secret"]))
KEY = _norm("Katta o‘zgarish ko‘pincha bitta kichik")[:30]
items, url, params = [], f"{GRAPH}/{acc['ig_user_id']}/media", {"fields": "id,timestamp,media_type,caption,permalink", "limit": 50, "access_token": tok}
for _ in range(4):
    d = http("GET", url, params); items += d.get("data", [])
    nxt = d.get("paging", {}).get("next")
    if not nxt: break
    url, params = nxt, None
dups = sorted((m for m in items if m.get("media_type") == "CAROUSEL_ALBUM" and _norm(m.get("caption")).startswith(KEY)), key=lambda m: m["timestamp"])
print("jami nusxa:", len(dups), "| qoladi:", dups[0]["timestamp"], dups[0]["permalink"] if dups else "")
ok = bad = 0
for m in dups[1:]:
    try:
        r = http("DELETE", f"{GRAPH}/{m['id']}", {"access_token": tok}); ok += 1; print("o'chirildi", m["timestamp"], r)
    except Exception as e:  # noqa: BLE001
        bad += 1; print("o'chmadi", m["timestamp"], str(e)[:300])
notify(f"[basiyra_mind] Takror karusel: {ok} ta o'chirildi, {bad} ta o'chmadi. Qoldi: {dups[0]['permalink'] if dups else '-'}")
