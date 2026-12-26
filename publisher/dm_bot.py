"""Izohga kalit so'z yozganlarga DM (private reply) yuboradi.

Har bir chiqqan post: done/<akkaunt>/<papka>/post.json ichida
  "dm": {"keyword": "SIR", "reply": "DM matni", "public_reply": "DM'ga yubordim 📩"}
bo'lsa, oxirgi 7 kun ichidagi izohlarni tekshiradi va kalit so'z bor izoh egasiga
bir marta shaxsiy xabar yuboradi (Instagram "Private Replies" API).

Kerakli ruxsatlar (token): instagram_basic, instagram_manage_comments, instagram_manage_messages
(+ Page token bo'lsa pages_messaging). Ruxsat bo'lmasa — hech narsa buzilmaydi, faqat ogohlantiradi.

  python publisher/dm_bot.py            # barcha akkauntlar
  python publisher/dm_bot.py --dry-run  # faqat kimga yuborilishini ko'rsatadi
"""
import datetime as dt, json, os, re, sys, unicodedata, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "publisher"))
from publish import GRAPH, clean_token  # noqa: E402

STATE = ROOT / "state" / "dm_sent.json"
MAX_PER_RUN = int(os.environ.get("DM_MAX_PER_RUN", "120"))

# Izoh tagidagi ochiq javoblar — har safar boshqacha (bir xil matn spamga o'xshamasligi uchun)
PUBLIC_REPLIES = [
    "DM’ga yubordik 📩", "Yubordik, DM’ni tekshiring ✨", "Sirni shaxsiy xabarga yubordik 🤫📩",
    "Yetib bordi, DM’ga qarang 👀", "Yubordik! Agar ko‘rinmasa, «So‘rovlar» bo‘limini oching 📬",
    "Shaxsiy xabaringizni tekshiring 💌", "Tayyor — DM’da kutib turibdi 📩", "Yubordik, yoqsa do‘stlaringizga ham ulashing 🙌",
    "DM’da 😉", "Sizga ham yubordik ✅", "Javob DM’ingizda 📨", "Yubordik! Qiziqib qolganingiz uchun rahmat 🌙",
]
# DM boshidagi salomlashuv — ham har xil
DM_GREETINGS = [
    "Assalomu alaykum! 👋 Va’da qilganimizdek, mana o‘sha sir:", "Salom! 😊 Qiziqqaningiz uchun rahmat. Mana bonus:",
    "Assalomu alaykum! 🌙 Videoda aytilmagan sir:", "Salom! ✨ So‘ragan narsangizni yubordik:",
    "Assalomu alaykum! 🤫 Faqat izoh yozganlar uchun:", "Salom! 📩 Mana siz kutgan javob:",
]


def req(method, url, params=None, body=None):
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    data, headers = None, {}
    if body is not None:
        data = json.dumps(body).encode(); headers["Content-Type"] = "application/json"
    r = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(r, timeout=60) as f:
            return json.loads(f.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read().decode()).get("error", {})
        except Exception:  # noqa: BLE001
            err = {"message": str(e)}
        raise RuntimeError(f"{err.get('code')}/{err.get('error_subcode')}: {err.get('message')}") from None


def norm(s):
    s = unicodedata.normalize("NFKC", s or "").lower()
    s = s.replace("‘", "'").replace("’", "'").replace("ʻ", "'").replace("`", "'")
    return s


def matches(text, keyword):
    t, k = norm(text), norm(keyword).strip()
    if not k:
        return False
    if re.fullmatch(r"\w+", k):                    # so'z: alohida so'z sifatida
        return re.search(rf"(?<!\w){re.escape(k)}(?!\w)", t) is not None
    return k in t                                   # belgi/emoji: shunchaki ichida bo'lsa


def comments(media_id, token):
    url = f"{GRAPH}/{media_id}/comments"
    params = {"fields": "id,text,timestamp,username,from", "limit": 50, "access_token": token}
    out = []
    while url and len(out) < 2000:
        d = req("GET", url, params)
        out += d.get("data", [])
        url = d.get("paging", {}).get("next"); params = None
    return out


def send_private(acc, token, comment_id, text):
    page_id, page_tok = acc.get("page_id"), clean_token(os.environ.get(acc.get("page_token_secret", ""), ""))
    if page_id and page_tok:   # Facebook Page orqali (Messenger Platform)
        return req("POST", f"{GRAPH}/{page_id}/messages", {"access_token": page_tok},
                   {"recipient": {"comment_id": comment_id}, "message": {"text": text}})
    return req("POST", f"{GRAPH}/{acc['ig_user_id']}/messages", {"access_token": token},
               {"recipient": {"comment_id": comment_id}, "message": {"text": text}})


def check():
    """Token ruxsatlarini tekshiradi (tokenning o'zini chiqarmaydi)."""
    accounts = json.loads((ROOT / "config" / "accounts.json").read_text(encoding="utf-8"))
    for name, acc in accounts.items():
        token = clean_token(os.environ.get(acc["token_secret"], ""))
        print(f"=== {name} ===")
        def t(label, fn):
            try:
                r = fn(); print(f"OK   {label}: {r}")
            except RuntimeError as e:
                print(f"XATO {label}: {e}")
        t("ruxsatlar (/me/permissions)", lambda: ", ".join(f"{p['permission']}={p['status']}" for p in req("GET", f"{GRAPH}/me/permissions", {"access_token": token}).get("data", [])))
        t("Instagram akkaunt", lambda: req("GET", f"{GRAPH}/{acc['ig_user_id']}", {"fields": "username,followers_count,media_count", "access_token": token}))
        t("ulangan Facebook sahifalar (/me/accounts)", lambda: [(p.get("name"), p.get("id"), (p.get("instagram_business_account") or {}).get("id")) for p in req("GET", f"{GRAPH}/me/accounts", {"fields": "name,id,instagram_business_account", "access_token": token}).get("data", [])])
        media = []
        t("oxirgi postlar", lambda: media.extend(req("GET", f"{GRAPH}/{acc['ig_user_id']}/media", {"fields": "id,permalink,comments_count", "limit": 3, "access_token": token}).get("data", [])) or media)
        if media:
            t("izohlarni o'qish (instagram_manage_comments)", lambda: [(c.get("username"), c.get("text")) for c in req("GET", f"{GRAPH}/{media[0]['id']}/comments", {"fields": "id,text,username", "access_token": token}).get("data", [])][:5])
        t("DM suhbatlar (instagram_manage_messages)", lambda: len(req("GET", f"{GRAPH}/{acc['ig_user_id']}/conversations", {"platform": "instagram", "access_token": token}).get("data", [])))


def main():
    import json as _j, pathlib as _pl
    _f = _j.loads((_pl.Path(__file__).resolve().parent.parent / "config" / "features.json").read_text(encoding="utf-8"))
    if _f.get("paused") and "--check" not in __import__("sys").argv and "--recent" not in __import__("sys").argv:
        print("TO'XTATILGAN:", _f.get("paused_reason")); return
    if "--check" in sys.argv:
        return check()
    dry = "--dry-run" in sys.argv
    accounts = json.loads((ROOT / "config" / "accounts.json").read_text(encoding="utf-8"))
    state = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}
    now = dt.datetime.now(dt.timezone.utc)
    sent = 0
    for name, acc in accounts.items():
        token = clean_token(os.environ.get(acc["token_secret"], ""))
        if not token:
            print(f"[{name}] token yo'q — o'tkazildi"); continue
        for d in sorted((ROOT / "done" / name).glob("*")):
            pj, rj = d / "post.json", d / "result.json"
            if not (pj.exists() and rj.exists()):
                continue
            dm = json.loads(pj.read_text(encoding="utf-8")).get("dm")
            res = json.loads(rj.read_text(encoding="utf-8"))
            if not dm or not dm.get("keyword") or not dm.get("reply"):
                continue
            pub = dt.datetime.fromisoformat(res["published_at"])
            if now - pub > dt.timedelta(days=7):       # API faqat 7 kun ichida ruxsat beradi
                continue
            mid = res["media_id"]; done_ids = set(state.get(mid, []))
            try:
                cs = comments(mid, token)
            except RuntimeError as e:
                print(f"[{name}] {d.name}: izohlarni o'qib bo'lmadi — {e}"); break
            print(f"[{name}] {d.name}: {len(cs)} ta izoh, kalit so'z «{dm['keyword']}»: " + "; ".join(f"{(c.get('username') or '?')}: {c.get('text','')[:30]}" for c in cs[:10]))
            for cm in cs:
                if cm["id"] in done_ids or not matches(cm.get("text", ""), dm["keyword"]):
                    continue
                if (cm.get("from") or {}).get("id") == acc["ig_user_id"]:
                    continue                                  # o'zimizning izoh
                who = cm.get("username") or (cm.get("from") or {}).get("username") or "?"
                if dry:
                    print(f"[dry] {d.name}: @{who} → DM"); continue
                if sent >= MAX_PER_RUN:
                    break
                try:
                    import random
                    greet = random.choice(dm.get("greetings") or DM_GREETINGS)
                    send_private(acc, token, cm["id"], f"{greet}\n\n{dm['reply']}")
                    done_ids.add(cm["id"]); sent += 1
                    print(f"[{name}] {d.name}: @{who} ga DM yuborildi")
                    pr = dm.get("public_replies") or PUBLIC_REPLIES
                    if pr:
                        try:
                            req("POST", f"{GRAPH}/{cm['id']}/replies", {"message": random.choice(pr), "access_token": token})
                        except RuntimeError as e:
                            print(f"   ochiq javob yozilmadi: {e}")
                except RuntimeError as e:
                    msg = str(e)
                    print(f"[{name}] {d.name}: @{who} ga DM yuborilmadi — {msg}")
                    if "(#10)" in msg or "/2534022" in msg or "permission" in msg.lower():
                        print("   → token/ilovada instagram_manage_messages ruxsati yoki Advanced Access yo'q")
                        state[mid] = sorted(done_ids); STATE.parent.mkdir(exist_ok=True)
                        STATE.write_text(json.dumps(state, indent=1), encoding="utf-8")
                        return
                    if "outside of allowed window" in msg.lower():
                        done_ids.add(cm["id"])
            state[mid] = sorted(done_ids)
    if not dry:
        STATE.parent.mkdir(exist_ok=True)
        STATE.write_text(json.dumps(state, indent=1), encoding="utf-8")
    print(f"jami DM: {sent}")


if __name__ == "__main__":
    main()
