"""Instagram'dan keyin: caption'ni sayqallash, Facebook Reels va YouTube Shorts'ga ham chiqarish.

Facebook: Instagram bilan bog'langan sahifa topiladi (system user token'i bilan), sahifa token'i olinadi, Reel yuklanadi.
YouTube: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN secret'lari bo'lsa ishlaydi (kuniga ko'pi bilan 6 ta — API kvotasi).
Har biri ixtiyoriy: xato bo'lsa Instagram posti baribir hisoblanadi.
  python publisher/crosspost.py --check     # sahifa va ruxsatlarni ko'rsatadi
"""
import datetime as dt, json, os, random, re, sys, time, urllib.parse, urllib.request, urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from publish import http, GRAPH, clean_token  # noqa: E402

STATE = ROOT / "state" / "crosspost.json"
SHARE = [
    "📤 Buni bilmaydigan bir do‘stingizga yuboring.",
    "🔖 Saqlab qo‘ying — keyinroq yana kerak bo‘ladi.",
    "📤 Kimga yuborgan bo‘lardingiz? Ulashing.",
    "🔖 Saqlab qo‘ying va do‘stlaringizga ham ko‘rsating.",
    "📤 Bu haqda bilishi kerak bo‘lgan odamga yuboring.",
    "🔖 Foydali bo‘ldimi? Saqlab qo‘ying.",
]


def features():
    try:
        return json.loads((ROOT / "config" / "features.json").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


def polish_caption(caption, seed=""):
    """ulashish/saqlash chaqiruvi; heshteglar ko'pi bilan 5 ta; musiqa krediti oxirida"""
    lines = caption.rstrip().split("\n")
    credit = [l for l in lines if l.strip().startswith("🎵")]
    lines = [l for l in lines if not l.strip().startswith("🎵")]
    tags_i = [i for i, l in enumerate(lines) if l.strip().startswith("#")]
    tags = []
    for i in tags_i:
        tags += re.findall(r"#\S+", lines[i])
    body = [l for i, l in enumerate(lines) if i not in tags_i]
    while body and not body[-1].strip():
        body.pop()
    text = "\n".join(body)
    if not any(s.split(" ", 1)[1][:12] in text for s in SHARE):
        rnd = random.Random(seed or text)
        text += "\n\n" + rnd.choice(SHARE)
    seen, keep = set(), []
    for t in tags:
        k = t.lower()
        if k not in seen:
            seen.add(k); keep.append(t)
    if keep:
        text += "\n\n" + " ".join(keep[:5])
    if credit:
        text += "\n\n" + credit[0].strip()
    return text[:2200]


def load_state():
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


def save_state(st):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


# ---------------------------------------------------------------- Facebook Reels
def page_for(acc, token):
    if acc.get("fb_page_id") and acc.get("_page_token"):
        return acc["fb_page_id"], acc["_page_token"]
    pages = http("GET", f"{GRAPH}/me/accounts", {"fields": "id,name,access_token,instagram_business_account", "limit": 100, "access_token": token}).get("data", [])
    want = acc.get("fb_page_id")
    for p in pages:
        if (want and p["id"] == want) or (not want and (p.get("instagram_business_account") or {}).get("id") == acc["ig_user_id"]):
            return p["id"], p.get("access_token")
    raise RuntimeError(f"Instagram bilan bog'langan Facebook sahifa topilmadi (ko'rinadigan sahifalar: {[p.get('name') for p in pages]})")


def facebook_reel(acc, token, video, caption):
    pid, ptok = page_for(acc, token)
    if not ptok:
        raise RuntimeError("sahifa token'i olinmadi (pages_manage_posts ruxsati kerak)")
    st = http("POST", f"{GRAPH}/{pid}/video_reels", {"upload_phase": "start", "access_token": ptok})
    vid, up = st["video_id"], st.get("upload_url") or f"https://rupload.facebook.com/video-upload/v25.0/{st['video_id']}"
    data = Path(video).read_bytes()
    http("POST", up, data=data, timeout=600, headers={"Authorization": f"OAuth {ptok}", "offset": "0", "file_size": str(len(data))})
    http("POST", f"{GRAPH}/{pid}/video_reels", {"upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED",
                                                  "description": caption[:2000], "access_token": ptok})
    return vid


# ---------------------------------------------------------------- YouTube Shorts
def yt_token():
    cid, sec, ref = (os.environ.get(k, "").strip() for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"))
    if not (cid and sec and ref):
        return None
    body = urllib.parse.urlencode({"client_id": cid, "client_secret": sec, "refresh_token": ref, "grant_type": "refresh_token"}).encode()
    with urllib.request.urlopen(urllib.request.Request("https://oauth2.googleapis.com/token", data=body), timeout=60) as f:
        return json.loads(f.read())["access_token"]


def youtube_short(video, title, caption, tags):
    at = yt_token()
    if not at:
        return None
    desc = re.sub(r"👇[^\n]*\n?", "", caption)   # DM chaqiruvi YouTube'da ishlamaydi
    meta = {"snippet": {"title": (title[:90] + " #shorts").strip(), "description": desc[:4900], "tags": [t.lstrip("#") for t in tags][:15],
                        "categoryId": "27", "defaultLanguage": "uz", "defaultAudioLanguage": "uz"},
            "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False}}
    data = Path(video).read_bytes()
    r = urllib.request.Request("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                               data=json.dumps(meta).encode(), method="POST",
                               headers={"Authorization": f"Bearer {at}", "Content-Type": "application/json; charset=UTF-8",
                                        "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(len(data))})
    with urllib.request.urlopen(r, timeout=120) as f:
        loc = f.headers["Location"]
    r2 = urllib.request.Request(loc, data=data, method="PUT", headers={"Content-Type": "video/mp4"})
    with urllib.request.urlopen(r2, timeout=900) as f:
        return json.loads(f.read())["id"]


def after_instagram(name, acc, token, video, caption, meta):
    """Instagram muvaffaqiyatli bo'lgach chaqiriladi; natijalar ro'yxatini qaytaradi"""
    feat, st, out = features(), load_state(), {}
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=5))).strftime("%Y-%m-%d")
    if feat.get("facebook", True):
        try:
            out["facebook"] = facebook_reel(acc, token, video, caption); print("  Facebook Reel:", out["facebook"])
        except Exception as e:  # noqa: BLE001
            out["facebook_error"] = str(e)[:300]; print("  Facebook o'tkazib yuborildi:", str(e)[:300])
    if feat.get("youtube", True) and os.environ.get("YT_REFRESH_TOKEN"):
        n = st.get("yt", {}).get(today, 0)
        if n < int(feat.get("youtube_per_day", 6)):
            try:
                title = re.sub(r"[^\w\s‘’'\-,.?!:—]", "", caption.split("\n")[0]).strip()
                if len(title) > 90:
                    title = title[:title.rfind(" ", 0, 88)] + "…"
                tags = re.findall(r"#\S+", caption)
                vid = youtube_short(video, title, caption, tags)
                if vid:
                    out["youtube"] = vid; st.setdefault("yt", {})[today] = n + 1; print("  YouTube Short:", vid)
            except urllib.error.HTTPError as e:
                out["youtube_error"] = f"{e.code} {e.read().decode()[:300]}"; print("  YouTube xatosi:", out["youtube_error"])
            except Exception as e:  # noqa: BLE001
                out["youtube_error"] = str(e)[:300]; print("  YouTube xatosi:", str(e)[:300])
    save_state(st)
    return out


def check():
    accounts = json.loads((ROOT / "config" / "accounts.json").read_text(encoding="utf-8"))
    for name, acc in accounts.items():
        token = clean_token(os.environ.get(acc["token_secret"]))
        try:
            perms = http("GET", f"{GRAPH}/me/permissions", {"access_token": token}).get("data", [])
            print(name, "ruxsatlar:", sorted(p["permission"] for p in perms if p.get("status") == "granted"))
        except Exception as e:  # noqa: BLE001
            print("ruxsatlarni o'qib bo'lmadi:", str(e)[:200])
        try:
            pid, ptok = page_for(acc, token); print(name, "Facebook sahifa:", pid, "sahifa token'i:", "bor" if ptok else "YO'Q")
        except Exception as e:  # noqa: BLE001
            print(name, "Facebook:", str(e)[:300])
    print("YouTube:", "sozlangan" if os.environ.get("YT_REFRESH_TOKEN") else "secret'lar yo'q")
    if os.environ.get("YT_REFRESH_TOKEN"):
        try:
            print("YouTube token:", "ishlayapti" if yt_token() else "yo'q")
        except Exception as e:  # noqa: BLE001
            print("YouTube token xatosi:", str(e)[:300])


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
