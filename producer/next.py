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
    """ElevenLabs kaliti va krediti bo'lsa — videoni yangi ovoz bilan hozir yasaymiz"""
    try:
        import eleven
        if not eleven.enabled():
            return False
        script = json.loads(sp.read_text(encoding="utf-8"))
        g = produce.pick_gender(script)
        if not eleven.voice_for(g):
            return False
        left, _ = eleven.remaining()
        need = sum(len(x["say"]) for x in script["scenes"]) + 50
        ok = left - need >= int(os.environ.get("ELEVEN_RESERVE", "0"))
        print(f"ElevenLabs: {'ishlatiladi' if ok else 'kredit yetmaydi'} (qoldi {left}, kerak {need})")
        return ok
    except Exception as e:  # noqa: BLE001
        print("ElevenLabs tekshiruvi:", str(e)[:150]); return False


def fetch_prerendered(stem, out):
    """oldindan yasalgan videoni GitHub Release'dan oladi (bo'lmasa False)"""
    repo = os.environ.get("GITHUB_REPOSITORY", "muradjanov-dev/basiyra-publisher")
    base = f"https://github.com/{repo}/releases/download/videos/{stem}"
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
    sp = bank[0]
    out = (ROOT / "preview" / sp.stem) if preview else (q / sp.stem)
    if use_eleven_now(sp) or not fetch_prerendered(sp.stem, out):
        produce.produce(sp, out)
    if not preview:
        done = sp.parent / "done"; done.mkdir(parents=True, exist_ok=True)
        shutil.move(str(sp), done / sp.name)
    left = len(bank) - (0 if preview else 1)
    print(f"bankda qoldi: {left}")
    if left in (10, 5, 2):
        notify(f"Basiyra: bankda {left} ta ssenariy qoldi")


if __name__ == "__main__":
    main()
