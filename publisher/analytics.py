"""Postlar natijasini yig'adi: ko'rishlar, ulashishlar, saqlashlar, izohlar, o'rtacha tomosha vaqti.
Seriya bo'yicha reyting tuzadi (state/analytics.json, state/analytics.md) — keyingi ssenariy tanlovi va
yangi ssenariylar yozilishi shunga qaraydi. Dushanba kunlari Telegram'ga haftalik hisobot yuboradi.
  python publisher/analytics.py [--report]
"""
import datetime as dt, json, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from publish import http, GRAPH, clean_token, notify  # noqa: E402

METRICS = ["views", "reach", "saved", "shares", "likes", "comments", "total_interactions", "ig_reels_avg_watch_time"]


def insights(mid, token):
    out = {}
    try:
        d = http("GET", f"{GRAPH}/{mid}/insights", {"metric": ",".join(METRICS), "access_token": token}).get("data", [])
        for m in d:
            out[m["name"]] = (m.get("values") or [{}])[0].get("value", m.get("total_value", {}).get("value"))
        return out
    except RuntimeError:
        pass
    for m in METRICS:   # ba'zi metrikalar eski postlarda bo'lmasligi mumkin
        try:
            d = http("GET", f"{GRAPH}/{mid}/insights", {"metric": m, "access_token": token}).get("data", [])
            if d:
                out[m] = (d[0].get("values") or [{}])[0].get("value")
        except RuntimeError:
            pass
    return out


def script_info(source):
    for p in [ROOT / "scripts" / "done" / source, ROOT / "scripts" / "story" / "done" / source, ROOT / "scripts" / source, ROOT / "scripts" / "story" / source]:
        if p.exists():
            s = json.loads(p.read_text(encoding="utf-8"))
            return {"series": s.get("series") or ("Hikoya" if s.get("story") else "?"), "title": " ".join(s["title"]) if isinstance(s.get("title"), list) else s.get("title", ""),
                    "words": sum(len(x["say"].split()) for x in s.get("scenes", []))}
    return {"series": "?", "title": source, "words": 0}


def score(m):
    v = m.get("views") or 0
    return v + 25 * (m.get("shares") or 0) + 15 * (m.get("saved") or 0) + 8 * (m.get("comments") or 0) + 3 * (m.get("likes") or 0)


def collect():
    accounts = json.loads((ROOT / "config" / "accounts.json").read_text(encoding="utf-8"))
    st_path = ROOT / "state" / "analytics.json"
    try:
        st = json.loads(st_path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        st = {"posts": {}}
    for name, acc in accounts.items():
        token = clean_token(os.environ.get(acc["token_secret"]))
        for d in sorted((ROOT / "done" / name).glob("*/result.json")):
            r = json.loads(d.read_text(encoding="utf-8")); post = json.loads((d.parent / "post.json").read_text(encoding="utf-8"))
            mid = r.get("media_id")
            if not mid:
                continue
            m = insights(mid, token)
            info = script_info(post.get("source", d.parent.name + ".json"))
            st["posts"][d.parent.name] = {**info, "published_at": r.get("published_at"), "permalink": r.get("permalink"),
                                         "voice": (post.get("voice") or {}).get("provider"), "metrics": m, "score": score(m)}
            print(d.parent.name, m)
    # seriya reytingi (har post o'z yoshiga qarab: 1 kunlikdan yosh postlar hisobga kam kiradi)
    now = dt.datetime.now(dt.timezone.utc); ser = {}
    for k, p in st["posts"].items():
        age = (now - dt.datetime.fromisoformat(p["published_at"])).total_seconds() / 86400 if p.get("published_at") else 3
        w = min(1.0, max(.25, age))
        s = ser.setdefault(p["series"], {"n": 0, "score": 0.0, "views": 0, "shares": 0, "saved": 0})
        s["n"] += 1; s["score"] += p["score"] * w; s["views"] += p["metrics"].get("views") or 0
        s["shares"] += p["metrics"].get("shares") or 0; s["saved"] += p["metrics"].get("saved") or 0
    for s in ser.values():
        s["avg"] = round(s["score"] / max(1, s["n"]), 1)
    st["series"] = dict(sorted(ser.items(), key=lambda kv: -kv[1]["avg"]))
    st["updated"] = now.isoformat()
    st_path.parent.mkdir(parents=True, exist_ok=True)
    st_path.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    write_md(st)
    return st


def write_md(st):
    posts = sorted(st["posts"].items(), key=lambda kv: -kv[1]["score"])
    L = ["# Natijalar (avtomatik)", f"Yangilangan: {st['updated'][:16]} UTC", "", "## Seriyalar reytingi (o'rtacha ball: ko'rish + 25×ulashish + 15×saqlash + 8×izoh + 3×layk)"]
    for k, s in st["series"].items():
        L.append(f"- {k}: {s['avg']} (postlar {s['n']}, ko'rish {s['views']}, ulashish {s['shares']}, saqlash {s['saved']})")
    L += ["", "## Eng yaxshi postlar"]
    for k, p in posts[:10]:
        m = p["metrics"]; L.append(f"- {p['title']} [{p['series']}] — ko'rish {m.get('views')}, ulashish {m.get('shares')}, saqlash {m.get('saved')}, izoh {m.get('comments')}, o'rtacha tomosha {m.get('ig_reels_avg_watch_time')} ms")
    L += ["", "## Eng zaif postlar"]
    for k, p in posts[-5:]:
        m = p["metrics"]; L.append(f"- {p['title']} [{p['series']}] — ko'rish {m.get('views')}, o'rtacha tomosha {m.get('ig_reels_avg_watch_time')} ms, so'zlar {p.get('words')}")
    (ROOT / "state" / "analytics.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def report(st):
    week = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=7)
    ps = [p for p in st["posts"].values() if p.get("published_at") and dt.datetime.fromisoformat(p["published_at"]) > week]
    if not ps:
        return
    tot = lambda k: sum((p["metrics"].get(k) or 0) for p in ps)
    best = max(ps, key=lambda p: p["score"])
    top = list(st["series"].items())[:3]
    notify("📊 Basiyra mind — haftalik hisobot\n"
           f"Postlar: {len(ps)}\nKo'rishlar: {tot('views')}\nUlashishlar: {tot('shares')}\nSaqlashlar: {tot('saved')}\nIzohlar: {tot('comments')}\n\n"
           f"🏆 Eng yaxshisi: {best['title']} — {best['metrics'].get('views')} ko'rish\n{best.get('permalink') or ''}\n\n"
           "Eng kuchli seriyalar: " + ", ".join(f"{k} ({v['avg']})" for k, v in top))


if __name__ == "__main__":
    st = collect()
    if "--report" in sys.argv or dt.datetime.now(dt.timezone(dt.timedelta(hours=5))).weekday() == 0:
        report(st)
