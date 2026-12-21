"""Muzey kolleksiyalaridan erkin (CC0 / public domain) rasmlar: The Met Open Access API (kalitsiz).
Har iqtibosning "art" maydoni: {"met_id": 451725} yoki {"q": "Gulistan of Sa'di", "dept": 14}.
Natija: images/quotes/<id>.jpg + <id>.json (muallif, nom, sana — kredit uchun).
"""
import json, urllib.parse, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
API = "https://collectionapi.metmuseum.org/public/collection/v1"
USED = ROOT / "state" / "art_used.json"
# payg'ambar tasviri, yalang'ochlik, zo'ravonlik — ishlatilmaydi
BAD = ("prophet", "muhammad", "mi'raj", "miraj", "ascension", "nude", "venus", "bath", "battle", "execution", "death", "slay", "kill",
       "crucifix", "madonna", "christ", "saint", "virgin", "wine", "drinking", "bacchus", "jesus")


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
    return o.get("isPublicDomain") and (o.get("primaryImage") or o.get("primaryImageSmall")) and not any(b in t for b in BAD)


def fetch(q):
    out = ROOT / "images" / "quotes" / f"{q['id']}.jpg"
    if out.exists():
        return out
    art = q.get("art") or {}
    ids = [art["met_id"]] if art.get("met_id") else []
    if art.get("q"):
        params = {"hasImages": "true", "q": art["q"]}
        if art.get("dept"):
            params["departmentId"] = art["dept"]
        ids += json.loads(get(f"{API}/search?{urllib.parse.urlencode(params)}")).get("objectIDs") or []
    print("muzey qidiruvi:", art, "natija:", len(ids))
    seen = used()
    for oid in ids[:40]:
        if oid in seen and not art.get("met_id"):
            continue
        try:
            o = json.loads(get(f"{API}/objects/{oid}", 2))
        except Exception:  # noqa: BLE001
            continue
        if not ok(o):
            print("  mos emas:", oid, (o.get("title") or "")[:60], o.get("isPublicDomain"))
            continue
        img = o.get("primaryImage") or o.get("primaryImageSmall")
        try:
            data = get(img)
        except Exception:  # noqa: BLE001
            data = get(o["primaryImageSmall"])
        out.parent.mkdir(parents=True, exist_ok=True); out.write_bytes(data)
        meta = {"met_id": oid, "title": o.get("title"), "artist": o.get("artistDisplayName"), "date": o.get("objectDate"),
                "url": o.get("objectURL"), "license": "The Met Open Access (CC0)"}
        out.with_suffix(".json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        seen.add(oid); USED.parent.mkdir(parents=True, exist_ok=True); USED.write_text(json.dumps(sorted(seen)))
        print("rasm:", oid, o.get("title"))
        return out
    return None
