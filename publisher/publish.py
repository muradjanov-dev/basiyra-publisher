import re
"""Navbatdagi Reels videoni Instagram'ga joylaydi (Meta Graph API, resumable upload).

Har bir akkauntning navbati: queue/<akkaunt>/<NNN-nom>/video.mp4 + post.json
post.json: {"caption": "...", "not_before": "2026-12-20T09:00:00+05:00" (ixtiyoriy)}
Chiqqan post done/<akkaunt>/<papka>/ ga ko'chadi (video o'chiriladi, natija saqlanadi).

Ishlatish:
  python publisher/publish.py            # har akkauntdan 1 tadan post
  python publisher/publish.py --check    # faqat tokenni tekshiradi
  python publisher/publish.py --account basiyra_mind
"""
import argparse, datetime as dt, json, os, shutil, sys, time
from pathlib import Path
import urllib.request, urllib.parse, urllib.error

ROOT = Path(__file__).resolve().parent.parent
API = os.environ.get("GRAPH_API_VERSION", "v25.0")
GRAPH = f"https://graph.facebook.com/{API}"


def http(method, url, params=None, data=None, headers=None, timeout=120):
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        raise RuntimeError(f"{method} {url.split('?')[0]} -> {e.code}: {body}") from None


def notify(text):
    tok, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    print(text)
    if tok and chat:
        try:
            http("POST", f"https://api.telegram.org/bot{tok}/sendMessage",
                 data=urllib.parse.urlencode({"chat_id": chat, "text": text}).encode())
        except Exception as e:  # xabar ketmasa ham post to'xtamasin
            print("Telegram xabari yuborilmadi:", e)


def clean_token(raw):
    t = (raw or "").strip().strip('"').strip("'").strip()
    if t.lower().startswith("bearer "):
        t = t[7:].strip()
    return "".join(t.split())  # ichidagi bo'sh joy va qator ko'chishlarini olib tashlaydi


def describe_token(t):
    """Tokenni oshkor qilmasdan tashxis: uzunligi va formati."""
    ok_prefix = t.startswith("EAA")
    return (f"uzunligi {len(t)} belgi, 'EAA' bilan boshlanadi: {'ha' if ok_prefix else 'YO‘Q'}"
            + ("" if ok_prefix and len(t) > 100 else
               " — bu Meta tokeniga o'xshamaydi, qayta nusxalab qo'ying"))


def check_account(name, acc, token):
    info = http("GET", f"{GRAPH}/{acc['ig_user_id']}",
                {"fields": "username", "access_token": token})
    if info.get("username", "").lower() != acc["username"].lower():
        raise RuntimeError(f"[{name}] XAVF: token '{info.get('username')}' akkauntiga tegishli, "
                           f"kutilgan '{acc['username']}'. Post to'xtatildi.")
    return info


def next_item(name):
    qdir = ROOT / "queue" / name
    now = dt.datetime.now(dt.timezone.utc)
    for d in sorted(p for p in qdir.iterdir() if p.is_dir()) if qdir.exists() else []:
        meta_f, video = d / "post.json", d / "video.mp4"
        if not meta_f.exists():
            continue
        if (ROOT / "done" / name / d.name).exists() or (ROOT / "failed" / name / d.name).exists():
            print(f"  {d.name} allaqachon chiqqan — navbatdan olib tashlandi"); shutil.rmtree(d); continue
        meta = json.loads(meta_f.read_text(encoding="utf-8"))
        if meta.get("type") != "carousel" and not video.exists():
            continue
        nb = meta.get("not_before")
        if nb and dt.datetime.fromisoformat(nb) > now:
            continue
        return d, meta, video
    return None


def _norm(t):
    return re.sub(r"\W+", "", (t or "").lower())[:80]


def already_posted(acc, token, caption):
    """Instagram'da shu matnli post bormi (takrorlanmaslik uchun) — oxirgi 50 ta post"""
    try:
        d = http("GET", f"{GRAPH}/{acc['ig_user_id']}/media", {"fields": "id,caption,permalink", "limit": 50, "access_token": token}).get("data", [])
    except Exception as e:  # noqa: BLE001
        print("  tekshirib bo'lmadi:", str(e)[:120]); return None
    k = _norm(caption)
    for m in d:
        if k and _norm(m.get("caption")) == k:
            return m["id"], m.get("permalink", "")
    return None


def publish_carousel(acc, token, urls, caption):
    """bir necha sahifali post: har rasm alohida konteyner, keyin CAROUSEL konteyner"""
    kids = []
    for u in urls[:10]:
        for attempt in range(3):
            try:
                kids.append(http("POST", f"{GRAPH}/{acc['ig_user_id']}/media", {"image_url": u, "is_carousel_item": "true", "access_token": token})["id"]); break
            except RuntimeError as e:
                print("  sahifa xatosi:", str(e)[:160]); time.sleep(10 * (attempt + 1))
        else:
            raise RuntimeError(f"sahifa yuklanmadi: {u}")
    c = http("POST", f"{GRAPH}/{acc['ig_user_id']}/media", {"media_type": "CAROUSEL", "children": ",".join(kids), "caption": caption, "access_token": token})
    cid = c["id"]
    for _ in range(30):
        st = http("GET", f"{GRAPH}/{cid}", {"fields": "status_code,status", "access_token": token})
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"karusel tayyorlanmadi: {st}")
        time.sleep(5)
    res = http("POST", f"{GRAPH}/{acc['ig_user_id']}/media_publish", {"creation_id": cid, "access_token": token})
    link = http("GET", f"{GRAPH}/{res['id']}", {"fields": "permalink", "access_token": token})
    return res["id"], link.get("permalink", "")


def safe_copy(video):
    """Instagram qabul qilmasa — eng xavfsiz formatga qayta kodlaymiz (H.264 High 4.1, 30fps, AAC 44.1k, faststart)"""
    import subprocess
    out = str(video).rsplit(".", 1)[0] + "_safe.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video),
                    "-vf", "scale=1080:1920:flags=lanczos,fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "medium",
                    "-profile:v", "high", "-level", "4.1", "-b:v", "5M", "-maxrate", "6M", "-bufsize", "10M", "-g", "60",
                    "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                    "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2", "-movflags", "+faststart", out], check=True)
    return Path(out)


def hosted_url(video):
    """videoni ommaviy GitHub release'ga qo'yib, Instagram o'zi yuklab olishi uchun havola qaytaradi"""
    import subprocess, os
    repo = os.environ.get("GITHUB_REPOSITORY", "muradjanov-dev/basiyra-publisher")
    name = f"pub-{int(time.time())}.mp4"
    tmp = Path(video).with_name(name); tmp.write_bytes(Path(video).read_bytes())
    subprocess.run(["gh", "release", "upload", "videos", str(tmp), "--clobber", "-R", repo], check=True)
    return f"https://github.com/{repo}/releases/download/videos/{name}"


def publish_reel(acc, token, video, caption, story=False):
    video = Path(video)
    """yuklash ba'zan Instagram tomonida "ProcessingFailedError" bilan tushadi — yangi konteyner bilan qayta urinamiz,
    ikkinchi muvaffaqiyatsizlikdan keyin videoni xavfsiz formatga qayta kodlab yuboramiz"""
    last = None
    for attempt in range(5):
        try:
            if attempt >= 3:
                return _publish_once(acc, token, video, caption, story, url=hosted_url(video))
            return _publish_once(acc, token, video, caption, story)
        except RuntimeError as e:
            last = e
            print(f"  urinish {attempt + 1} muvaffaqiyatsiz: {str(e)[:160]}")
            if attempt == 1:
                try:
                    video = safe_copy(video); print("  video xavfsiz formatga qayta kodlandi:", video)
                except Exception as ee:  # noqa: BLE001
                    print("  qayta kodlash xatosi:", ee)
            time.sleep(20 * (attempt + 1))
    raise last


def _publish_once(acc, token, video, caption, story=False, url=None):
    video = Path(video); size = video.stat().st_size
    params = {"media_type": "STORIES", "upload_type": "resumable", "access_token": token} if story else {
        "media_type": "REELS", "upload_type": "resumable", "caption": caption,
        "share_to_feed": "true", "thumb_offset": "300", "access_token": token}
    if url:
        params.pop("upload_type"); params["video_url"] = url
        print("  video havola orqali yuborilmoqda:", url)
    c = http("POST", f"{GRAPH}/{acc['ig_user_id']}/media", params)
    cid = c["id"]
    up = c.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{API}/{cid}"
    try:
      if not url:
        http("POST", up, data=video.read_bytes(), timeout=600, headers={
            "Authorization": f"OAuth {token}", "offset": "0", "file_size": str(size),
            "Content-Type": "application/octet-stream"})
    except RuntimeError as e:
        try:
            st = http("GET", f"{GRAPH}/{cid}", {"fields": "status_code,status", "access_token": token})
        except RuntimeError as e2:
            st = str(e2)[:200]
        raise RuntimeError(f"{e} | konteyner holati: {st}") from None
    for _ in range(60):  # 10 daqiqagacha kutadi
        st = http("GET", f"{GRAPH}/{cid}", {"fields": "status_code,status", "access_token": token})
        code = st.get("status_code")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Video qayta ishlanmadi: {st}")
        time.sleep(10)
    else:
        raise RuntimeError("Video 10 daqiqada tayyor bo'lmadi")
    res = http("POST", f"{GRAPH}/{acc['ig_user_id']}/media_publish",
               {"creation_id": cid, "access_token": token})
    link = http("GET", f"{GRAPH}/{res['id']}", {"fields": "permalink", "access_token": token})
    return res["id"], link.get("permalink", "")


def main():
    import json as _j, pathlib as _pl
    _f = _j.loads((_pl.Path(__file__).resolve().parent.parent / "config" / "features.json").read_text(encoding="utf-8"))
    if _f.get("paused") and "--check" not in __import__("sys").argv and "--recent" not in __import__("sys").argv:
        print("TO'XTATILGAN:", _f.get("paused_reason")); return
    _times = _f.get("post_times_tashkent")
    if _times and "--check" not in sys.argv and os.environ.get("GITHUB_EVENT_NAME") != "push":
        _now = dt.datetime.utcnow() + dt.timedelta(hours=5)
        _ok = any(0 <= (_now - _now.replace(hour=int(t[:2]), minute=int(t[3:]), second=0)).total_seconds() < 50 * 60 for t in _times)
        if not _ok:
            print("Hozir post vaqti emas (", ", ".join(_times), "Toshkent) — o'tkazildi"); return
        _last = max((json.loads(r.read_text()).get("published_at", "") for r in (ROOT / "done").glob("*/*/result.json")), default="")
        if _last and dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(_last) < dt.timedelta(hours=3):
            print("Bu slotda post allaqachon chiqqan — 1 slot = 1 post"); return
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--account")
    a = ap.parse_args()
    accounts = json.loads((ROOT / "config" / "accounts.json").read_text(encoding="utf-8"))
    failed = False
    for name, acc in accounts.items():
        if a.account and a.account != name:
            continue
        token = clean_token(os.environ.get(acc["token_secret"]))
        if not token:
            notify(f"[{name}] {acc['token_secret']} secret topilmadi — o'tkazib yuborildi.")
            failed = True
            continue
        try:
            info = check_account(name, acc, token)
            if a.check:
                notify(f"[{name}] Token ishlayapti: @{info['username']}")
                continue
            item = next_item(name)
            if not item:
                print(f"[{name}] Navbat bo'sh.")
                continue
            d, meta, video = item
            import crosspost
            caption = crosspost.polish_caption(meta.get("caption", ""), d.name)
            extra = {}
            hit = already_posted(acc, token, caption)
            if hit:
                print(f"[{name}] {d.name} Instagram'da allaqachon bor — qayta joylanmaydi"); media_id, link = hit
            else:
                try:
                    if meta.get("type") == "carousel":
                        media_id, link = publish_carousel(acc, token, meta["images"], caption)
                    else:
                        media_id, link = publish_reel(acc, token, video, caption)
                except Exception:
                    time.sleep(40)   # Instagram ba'zan xato qaytaradi, lekin post chiqib ketgan bo'ladi
                    hit = already_posted(acc, token, caption)
                    if not hit:
                        meta["attempts"] = meta.get("attempts", 0) + 1
                        if meta["attempts"] >= 2:   # 2 marta chiqmasa — chetga, boshqa postlarni to'smasin
                            f = ROOT / "failed" / name / d.name; f.parent.mkdir(parents=True, exist_ok=True); shutil.move(str(d), str(f))
                        else:
                            (d / "post.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
                        raise
                    print(f"[{name}] xato qaytdi, lekin post chiqqan ekan — qayd qilindi"); media_id, link = hit
            if meta.get("type") != "carousel" and not hit:
                try:
                    extra = crosspost.after_instagram(name, acc, token, video, caption, meta)
                except Exception as e:  # noqa: BLE001
                    extra = {"error": str(e)[:300]}
            dest = ROOT / "done" / name / d.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(d), str(dest))
            (dest / "video.mp4").unlink(missing_ok=True)
            (dest / "result.json").write_text(json.dumps({
                "media_id": media_id, "permalink": link, "crosspost": extra, "caption": caption,
                "published_at": dt.datetime.now(dt.timezone.utc).isoformat()}, indent=2))
            left = len([p for p in (ROOT / "queue" / name).iterdir() if p.is_dir()])
            notify(f"[{name}] Joylandi: {d.name}\n{link}\nNavbatda qoldi: {left}")
        except Exception as e:
            failed = True
            hint = f"\nToken: {describe_token(token)}" if "access token" in str(e).lower() else ""
            notify(f"[{name}] XATO: {e}{hint}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
