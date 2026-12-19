"""Navbat bo'sh bo'lsa, banklagi keyingi ssenariydan video tayyorlaydi.

  python producer/next.py basiyra_mind            # queue/<acc>/ ga qo'yadi, ssenariyni scripts/done/ ga o'tkazadi
  python producer/next.py basiyra_mind --preview  # preview/ ga qo'yadi, ssenariyga tegmaydi
"""
import json, os, shutil, sys, urllib.parse, urllib.request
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


def main():
    acc = sys.argv[1]
    preview = "--preview" in sys.argv
    q = ROOT / "queue" / acc
    q.mkdir(parents=True, exist_ok=True)
    if not preview and any(p.is_dir() and (p / "video.mp4").exists() for p in q.iterdir()):
        print("navbatda tayyor video bor — yangisi kerak emas")
        return
    bank = sorted((ROOT / "scripts").glob("*.json"))
    if not bank:
        print("OGOHLANTIRISH: ssenariylar banki bo'sh")
        notify("⚠️ Basiyra: ssenariylar banki bo'sh — yangi ssenariylar kerak")
        return
    sp = bank[0]
    out = (ROOT / "preview" / sp.stem) if preview else (q / sp.stem)
    produce.produce(sp, out)
    if not preview:
        done = ROOT / "scripts" / "done"; done.mkdir(parents=True, exist_ok=True)
        shutil.move(str(sp), done / sp.name)
    left = len(bank) - (0 if preview else 1)
    print(f"bankda qoldi: {left}")
    if left in (10, 5, 2):
        notify(f"Basiyra: bankda {left} ta ssenariy qoldi")


if __name__ == "__main__":
    main()
