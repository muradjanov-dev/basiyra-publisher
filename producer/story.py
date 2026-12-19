"""Kuniga 1 ta story: so'nggi 24 soatdagi eng qiziq reel (ko'rishlar + izohlar + layklar bo'yicha).

  python producer/story.py           # tanlaydi, 8 soniyalik story yasaydi va joylaydi
  python producer/story.py --dry    # faqat yasaydi (out/story.mp4), joylamaydi
"""
import asyncio, base64, datetime as dt, json, os, random, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "producer")); sys.path.insert(0, str(ROOT / "publisher"))
import audio  # noqa: E402
from produce import CHROME, KIT, run  # noqa: E402
from publish import GRAPH, clean_token, http, publish_reel  # noqa: E402

STATE = ROOT / "state" / "stories.json"
DUR, FPS = 8.0, 30


def find_script(name):
    for d in ("scripts/done", "scripts/story/done", "scripts", "scripts/story"):
        p = ROOT / d / name
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8"))
    return None


def score(mid, token):
    f = http("GET", f"{GRAPH}/{mid}", {"fields": "like_count,comments_count", "access_token": token})
    views = 0
    try:
        ins = http("GET", f"{GRAPH}/{mid}/insights", {"metric": "views", "access_token": token})
        views = int(ins["data"][0]["values"][0]["value"])
    except Exception:  # noqa: BLE001
        pass
    likes, com = int(f.get("like_count") or 0), int(f.get("comments_count") or 0)
    return views + 25 * com + 5 * likes, views, likes, com


def pick(acc_name, token):
    now = dt.datetime.now(dt.timezone.utc); cands = []
    for d in sorted((ROOT / "done" / acc_name).glob("*")):
        rj, pj = d / "result.json", d / "post.json"
        if not (rj.exists() and pj.exists()):
            continue
        r = json.loads(rj.read_text()); p = json.loads(pj.read_text(encoding="utf-8"))
        if not r.get("media_id"):
            continue
        age = now - dt.datetime.fromisoformat(r["published_at"])
        cands.append((age, d, r, p))
    if not cands:
        return None
    recent = [c for c in cands if c[0] < dt.timedelta(hours=26)] or sorted(cands, key=lambda c: c[0])[:6]
    best = None
    for age, d, r, p in recent:
        try:
            sc = score(r["media_id"], token)
        except Exception as e:  # noqa: BLE001
            print("statistika olinmadi:", d.name, e); sc = (0, 0, 0, 0)
        print(f"  {d.name}: ball={sc[0]} ko'rish={sc[1]} layk={sc[2]} izoh={sc[3]}")
        if best is None or sc[0] > best[0][0]:
            best = (sc, d, r, p)
    return best


async def render(script, cfg, out):
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(executable_path=CHROME, args=["--allow-file-access-from-files"])
        pg = await b.new_page(viewport={"width": 1080, "height": 1920})
        await pg.goto(KIT.as_uri()); await pg.wait_for_function("window.READY===true", timeout=60000)
        await pg.evaluate("([s,c])=>window.storySetup(s,c)", [script, cfg])
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg",
                               "-i", "-", "-vf", "scale=in_range=pc:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast",
                               "-crf", "20", "-profile:v", "high", "-level", "4.1", "-color_range", "tv", str(out)],
                              stdin=subprocess.PIPE)
        for f in range(int(DUR * FPS)):
            d = await pg.evaluate(f"window.storyFrame({f / FPS})")
            ff.stdin.write(base64.b64decode(d.split(",", 1)[1]))
        ff.stdin.close(); ff.wait(); await b.close()


def make(script, cfg, out):
    work = Path(tempfile.mkdtemp()); silent = work / "s.mp4"
    asyncio.run(render(script, cfg, silent))
    rng = audio.np.random.default_rng(random.randint(0, 10**6))
    mus = audio.music(random.choice(["wonder", "epic", "mystery"]), DUR, rng) * 1.6
    fx = audio.np.zeros(int(audio.SR * DUR))
    for t0, cat, v in [(.25, "whoosh", .6), (1.2, "sparkle", .5)]:
        x, sync = audio.sample(cat, rng); s = max(0, int((t0 - sync) * audio.SR)); e = min(len(fx), s + len(x)); fx[s:e] += x[: e - s] * v
    audio.write_wav(work / "a.wav", mus + fx)
    run("ffmpeg", "-y", "-loglevel", "error", "-i", str(silent), "-i", str(work / "a.wav"), "-c:v", "copy", "-c:a", "aac",
        "-b:a", "160k", "-ar", "48000", "-af", "loudnorm=I=-16:TP=-1.5", "-shortest", "-movflags", "+faststart", str(out))


def main():
    dry = "--dry" in sys.argv
    accounts = json.loads((ROOT / "config" / "accounts.json").read_text(encoding="utf-8"))
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    today = (dt.datetime.utcnow() + dt.timedelta(hours=5)).date().isoformat()
    for name, acc in accounts.items():
        key = f"{name}:{today}"
        if key in state and not dry:
            print(f"[{name}] bugungi story allaqachon joylangan"); continue
        token = clean_token(os.environ.get(acc["token_secret"], ""))
        best = pick(name, token)
        if not best:
            print(f"[{name}] story uchun post topilmadi"); continue
        (sc, views, likes, com), d, r, p = best
        script = find_script(p.get("source", "")) or {"title": ["BASIYRA", "MIND"], "scenes": [{}], "cover": {"text": ["", "BASIYRA MIND", ""]}}
        if not script.get("cover"):
            script["cover"] = {"text": script.get("title", ["", ""]) + [""]}
        if "style" not in script and not script.get("story"):
            script["style"] = "kinetic" if random.Random(script.get("id") or str(script.get("title"))).random() < .4 else "collage"
        stat = f"👁 {views} marta ko‘rildi · 💬 {com} izoh" if views else (f"💬 {com} ta izoh" if com else "")
        cfg = {"tag": "🔥 BUGUNNING ENG QIZIQ VIDEOSI", "stat": stat, "cta": "To‘liq videoni profilda ko‘ring",
               "dm": (p.get("dm") or {}).get("keyword")}
        out = ROOT / "out" / "story.mp4"; out.parent.mkdir(exist_ok=True)
        print(f"[{name}] tanlandi: {d.name} ({r.get('permalink')})")
        make(script, cfg, out)
        if dry:
            print("tayyor (joylanmadi):", out); continue
        mid, _ = publish_reel(acc, token, out, "", story=True)
        state[key] = {"story_id": mid, "for": d.name, "reel": r.get("permalink")}
        STATE.parent.mkdir(exist_ok=True); STATE.write_text(json.dumps(state, indent=1, ensure_ascii=False))
        print(f"[{name}] story joylandi: {mid}")


if __name__ == "__main__":
    main()
