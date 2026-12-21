"""Muzey kolleksiyalaridan erkin (CC0) rasmlar: Cleveland Museum of Art Open Access API (kalitsiz). (The Met API endi 410 qaytaradi.)
Har iqtibosning "art" maydoni: {"met_id": 451725} yoki {"q": "Gulistan of Sa'di", "dept": 14}.
Natija: images/quotes/<id>.jpg + <id>.json (muallif, nom, sana — kredit uchun).
"""
import json, urllib.parse, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
API = "https://openaccess-api.clevelandart.org/api/artworks/"
USED = ROOT / "state" / "art_used.json"
# payg'ambar tasviri, yalang'ochlik, zo'ravonlik — ishlatilmaydi
BAD = ("prophet", "muhammad", "mi'raj", "miraj", "ascension", "nude", "venus", "bath", "battle", "execution", "death", "slay", "kill",
       "crucifix", "madonna", "christ", "saint", "virgin", "wine", "drinking", "bacchus", "jesus", "kills", "div", "demon", "slays", "dead", "blood", "torture", "execut", "witch", "devil", "skull")


def get(url, tries=3):
    import time
    last = None
    for i in range(tries):
        try:
            r = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) basiyra-publisher/1.0", "Accept": "*/*"})
            with urllib.request.urlopen(r, timeout=60) as f:
                return f.read()
        except Exception as e:  # noqa: BLE001
            last = e; print("  muzey so'rovi xatosi:", url[-70:], str(e)[:120]); time.sleep(2 + 3 * i)
    raise last


def used():
    try:
        return set(json.loads(USED.read_text()))
    except Exception:  # noqa: BLE001
        return set()


def ok(o):
    t = (o.get("title") or "").lower()
    img = ((o.get("images") or {}).get("print") or (o.get("images") or {}).get("web") or {}).get("url")
    return (o.get("share_license_status") == "CC0") and img and not any(w in t for w in BAD)


def fetch(q):
    out = ROOT / "images" / "quotes" / f"{q['id']}.jpg"
    if out.exists():
        return out
    art = q.get("art") or {}
    if art.get("cma_id"):
        o = json.loads(get(f"{API}{art['cma_id']}")).get("data") or {}
        data = [o] if o else []
        art = dict(art, q=f"id {art['cma_id']}")
        return _save(q, out, data, exact=True)
    params = {"q": art.get("q") or "landscape", "cc0": 1, "has_image": 1, "limit": 40}
    if art.get("type"):
        params["type"] = art["type"]
    data = json.loads(get(API + "?" + urllib.parse.urlencode(params))).get("data") or []
    print("muzey qidiruvi:", params["q"], "natija:", len(data))
    return _save(q, out, data)


def _save(q, out, data, exact=False):
    seen = used()
    for o in data:
        if (o.get("id") in seen and not exact) or not ok(o):
            continue
        ims = o["images"]; url = (ims.get("print") or ims.get("web"))["url"]
        try:
            blob = get(url)
        except Exception:  # noqa: BLE001
            continue
        out.parent.mkdir(parents=True, exist_ok=True); out.write_bytes(blob)
        who = "; ".join((c.get("description") or "").split(" (")[0] for c in (o.get("creators") or [])[:2]) or None
        meta = {"cma_id": o.get("id"), "title": o.get("title"), "artist": who, "date": o.get("creation_date"), "url": o.get("url"),
                "license": "Cleveland Museum of Art, Open Access (CC0)"}
        out.with_suffix(".json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        seen.add(o.get("id")); USED.parent.mkdir(parents=True, exist_ok=True); USED.write_text(json.dumps(sorted(seen)))
        print("rasm:", o.get("id"), o.get("title"))
        return out
    return None
