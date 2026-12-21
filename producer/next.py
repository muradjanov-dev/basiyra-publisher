"""Navbat bo'sh bo'lsa, banklagi keyingi ssenariydan video tayyorlaydi.

  python producer/next.py basiyra_mind            # queue/<acc>/ ga qo'yadi, ssenariyni scripts/done/ ga o'tkazadi
  python producer/next.py basiyra_mind --preview  # preview/ ga qo'yadi, ssenariyga tegmaydi
"""
import datetime as dt, json, os, shutil, sys, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "producer"))
import produce  # noqa: E402


def notify(text):
    tok, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if tok and chat:
        try:
            urllib.request.urlopen(f"https://api.telegram.org/bot{tok}/sendMessage",
                                   data=urllib.parse.urlencode({"chat_id": chat, "text": text}).encode(), timeout=20)
        except Exception:
            pass


def use_eleven_now(sp):
    """ElevenLabs kaliti bo'lsa va bugungi ulush yetsa — videoni yangi ovoz bilan hozir yasaymiz"""
    try:
        import eleven
        if not eleven.enabled():
            return False
        script = json.loads(sp.read_text(encoding="utf-8"))
        need = sum(len(x["say"]) for x in script["scenes"]) + 20
        ok, left, today_left = eleven.allowed(need, priority=bool(script.get("story")))
        print(f"ElevenLabs: {'ishlatiladi' if ok else 'bugungi ulush tugadi, tayyor video'} (qoldi {left}, bugun {today_left}, kerak {need})")
        return ok
    except Exception as e:  # noqa: BLE001
        print("ElevenLabs tekshiruvi:", str(e)[:150]); return False


UPCOMING = ROOT / "state" / "upcoming.json"


def upcoming():
    try:
        return json.loads(UPCOMING.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return []


def fetch_prerendered(stem, out, tag="videos"):
    """oldindan yasalgan videoni GitHub Release'dan oladi (bo'lmasa False)"""
    repo = os.environ.get("GITHUB_REPOSITORY", "muradjanov-dev/basiyra-publisher")
    base = f"https://github.com/{repo}/releases/download/{tag}/{stem}"
    try:
        out.mkdir(parents=True, exist_ok=True)
        meta = urllib.request.urlopen(base + ".json", timeout=60).read()
        data = urllib.request.urlopen(base + ".mp4", timeout=300).read()
        if len(data) < 100_000:
            return False
        (out / "post.json").write_bytes(meta); (out / "video.mp4").write_bytes(data)
        print(f"oldindan yasalgan video olindi: {stem} ({len(data)//1024} KB)")
        return True
    except Exception as e:  # noqa: BLE001
        print(f"oldindan yasalgan video yo'q ({stem}): {e} — hozir yasaladi")
        return False


def pick(bank):
    """natijalarga qarab: kuchli seriyalar ko'proq, lekin har 4-postda yangi/sinov mavzu va ketma-ket bir xil seriya yo'q"""
    import random
    try:
        st = json.loads((ROOT / "state" / "analytics.json").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return bank[0]
    ser = {k: v.get("avg", 0) for k, v in st.get("series", {}).items() if v.get("n", 0) >= 2}
    if not ser:
        return bank[0]
    last = max(st.get("posts", {}).values(), key=lambda p: p.get("published_at") or "", default={}).get("series")
    cands = []
    for sp in bank[:14]:
        try:
            se = json.loads(sp.read_text(encoding="utf-8")).get("series", "?")
        except Exception:  # noqa: BLE001
            continue
        cands.append((sp, se))
    n_done = len(st.get("posts", {}))
    if n_done % 4 == 3:   # sinov: hali o'lchanmagan seriyalar
        new = [c for c in cands if c[1] not in ser and c[1] != last]
        if new:
            print("tanlov: sinov seriyasi", new[0][1]); return new[0][0]
    top = max(ser.values()) or 1
    ranked = sorted([c for c in cands if c[1] != last] or cands, key=lambda c: -(ser.get(c[1], top * .6) + random.random() * top * .15))
    print("tanlov:", ranked[0][1], "| reyting:", {k: round(v) for k, v in ser.items()})
    return ranked[0][0]


def main():
    acc = sys.argv[1]
    preview = "--preview" in sys.argv
    q = ROOT / "queue" / acc
    q.mkdir(parents=True, exist_ok=True)
    if not preview and any(p.is_dir() and (p / "video.mp4").exists() for p in q.iterdir()):
        print("navbatda tayyor video bor — yangisi kerak emas")
        return
    # Davomli hikoya: har kuni STORY_HOUR (Toshkent vaqti) da navbatdagi qism chiqadi
    story = sorted((ROOT / "scripts" / "story").glob("*.json"))
    hour = (dt.datetime.utcnow() + dt.timedelta(hours=5)).hour
    use_story = bool(story) and ("--story" in sys.argv or hour == int(os.environ.get("STORY_HOUR", "20")))
    bank = story if use_story else sorted((ROOT / "scripts").glob("*.json"))
    if use_story:
        print("hikoya qismi:", bank[0].name)
    if not bank:
        print("OGOHLANTIRISH: ssenariylar banki bo'sh")
        notify("⚠️ Basiyra: ssenariylar banki bo'sh — yangi ssenariylar kerak")
        return
    try:
        feats = json.loads((ROOT / "config" / "features.json").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        feats = {}
    if not use_story and not preview and hour in feats.get("quote_hours", [2, 14, 18, 23]):
        import quote   # hikmat reeli (ovozsiz) — faqat real rasmi tayyor bo'lgan iqtiboslar
        qs = [f for f in sorted((ROOT / "scripts" / "quotes").glob("*.json")) if quote.image_for(json.loads(f.read_text(encoding="utf-8")), fetch=True) or not feats.get("quote_require_image", True)][:1]
        if qs:
            quote.produce_quote(qs[0], q / qs[0].stem)
            done = qs[0].parent / "done"; done.mkdir(parents=True, exist_ok=True); shutil.move(str(qs[0]), done / qs[0].name)
            return
        print("real rasmli hikmat yo'q — oddiy video chiqadi")
    if not use_story and not preview and ("--carousel" in sys.argv or hour in feats.get("carousel_hours", [14])):
        import carousel   # bir necha sahifali post (ovozsiz — ElevenLabs krediti tejaladi)
        if any((d / "post.json").exists() and json.loads((d / "post.json").read_text(encoding="utf-8")).get("type") == "carousel" for d in q.iterdir() if d.is_dir()):
            print("navbatda karusel bor (siz ko'rib chiqqan) — yangisi yasalmaydi"); return
        cands = [b for b in bank if b.stem not in upcoming()] or bank
        sp = pick(cands)
        carousel.build_queue_item(sp, q)
        done = sp.parent / "done"; done.mkdir(parents=True, exist_ok=True); shutil.move(str(sp), done / sp.name)
        return
    up = [u for u in upcoming() if (ROOT / "scripts" / f"{u}.json").exists()]
    if not use_story and up and not preview:   # siz ko'rib chiqqan navbatdagi video — qayta yasalmaydi
        sp = ROOT / "scripts" / f"{up[0]}.json"; out = q / sp.stem
        if fetch_prerendered(sp.stem, out, "previews"):
            UPCOMING.write_text(json.dumps(up[1:], ensure_ascii=False), encoding="utf-8")
            done = sp.parent / "done"; done.mkdir(parents=True, exist_ok=True); shutil.move(str(sp), done / sp.name)
            print("ko'rib chiqilgan video navbatga qo'yildi:", sp.stem); return
    sp = bank[0] if use_story else pick([b for b in bank if b.stem not in up] or bank)
    out = (ROOT / "preview" / sp.stem) if preview else (q / sp.stem)
    use_eleven_now(sp)   # hisobot uchun
    try:   # har doim yangi yasaymiz: yangi ovozlar va jonli musiqa bilan; tayyor video faqat zaxira
        produce.produce(sp, out)
    except Exception as e:  # noqa: BLE001
        print("yasashda xato, tayyor zaxira video olinadi:", str(e)[:200])
        if not fetch_prerendered(sp.stem, out):
            raise
    if not preview:
        done = sp.parent / "done"; done.mkdir(parents=True, exist_ok=True)
        shutil.move(str(sp), done / sp.name)
    left = len(bank) - (0 if preview else 1)
    print(f"bankda qoldi: {left}")
    if left in (10, 5, 2):
        notify(f"Basiyra: bankda {left} ta ssenariy qoldi")


if __name__ == "__main__":
    main()
