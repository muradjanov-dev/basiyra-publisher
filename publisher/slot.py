"""Joriy 6 soatlik oraliqda post chiqqan-chiqmaganini tekshiradi.

Oraliqlar UTC 03:17, 09:17, 15:17, 21:17 da boshlanadi (Toshkent 08:17, 14:17, 20:17, 02:17).
Chiqish kodi: 0 — post joylash mumkin, 1 — shu oraliqda post chiqqan (takror kerak emas).
GitHub zaxira jadvali kechikib ishga tushganda bir vaqtda ikkita post chiqib ketmasligi uchun.
"""
import datetime as dt, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOURS, FIRST, MINUTE = 6, 3, 17


def slot_start(now):
    base = now.replace(hour=FIRST, minute=MINUTE, second=0, microsecond=0) - dt.timedelta(days=1)
    n = int((now - base) // dt.timedelta(hours=HOURS))
    return base + dt.timedelta(hours=HOURS * n)


def last_published():
    out = []
    for f in (ROOT / "done").glob("*/*/result.json"):
        try:
            out.append(dt.datetime.fromisoformat(json.loads(f.read_text(encoding="utf-8"))["published_at"]))
        except Exception:  # noqa: BLE001
            pass
    return max(out, default=None)


if __name__ == "__main__":
    now = dt.datetime.now(dt.timezone.utc)
    start, last = slot_start(now), last_published()
    busy = last is not None and last >= start
    print(f"oraliq boshi {start:%m-%d %H:%M} UTC, oxirgi post {last}: {'chiqqan — o`tkazib yuboriladi' if busy else 'joylash mumkin'}")
    sys.exit(1 if busy else 0)
