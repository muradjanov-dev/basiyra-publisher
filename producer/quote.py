"""Hikmat reeli: qog'oz fon, dumaloq rasm (real tasvir: images/quotes/<id>.jpg), iqtibos so'zma-so'z, musiqa — ovozsiz.
  python producer/quote.py scripts/quotes/q001.json OUT_DIR
"""
import asyncio, base64, json, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "producer"))
import produce, audio  # noqa: E402
import numpy as np  # noqa: E402
PAGE = ROOT / "producer" / "quote.html"
FPS, DUR = 30, 12.0


def image_for(q, fetch=False):
    f = ROOT / "images" / "quotes" / f"{q['id']}.jpg"
    if not f.exists() and fetch and q.get("art"):
        try:
            import art
            art.fetch(q)
        except Exception as e:  # noqa: BLE001
            print("muzey rasmi olinmadi:", str(e)[:150])
    return f if f.exists() else None


def credit_for(q):
    m = ROOT / "images" / "quotes" / f"{q['id']}.json"
    if not m.exists():
        return ""
    d = json.loads(m.read_text(encoding="utf-8"))
    who = d.get("artist") or "noma'lum rassom"
    return f"Rasm: {who}, {d.get('date') or ''} — Cleveland Museum of Art (CC0)".replace(", —", " —")


async def _frames(q, mp4):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=produce.CHROME, args=["--allow-file-access-from-files"])
        pg = await b.new_page(viewport={"width": 1080, "height": 1920})
        await pg.goto(PAGE.as_uri()); await pg.wait_for_function("window.READY===true", timeout=60000)
        s = dict(q); s["dur"] = DUR; s["reveal"] = min(4.5, 1.2 + len(q["quote"].split()) * .22)
        img = image_for(q, fetch=True)
        s["credit"] = credit_for(q)
        if (ROOT / "images" / "quotes" / f"{q['id']}.json").exists():
            s["art_rect"] = True
        if img:
            s["img"] = "data:image/jpeg;base64," + base64.b64encode(img.read_bytes()).decode()
        await pg.evaluate("([s,r])=>window.setup(s,r)", [s, True])
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-",
                               "-vf", "scale=in_range=pc:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                               "-profile:v", "high", "-level", "4.1", "-color_range", "tv", str(mp4)], stdin=subprocess.PIPE)
        for f in range(int(DUR * FPS)):
            d = await pg.evaluate(f"window.frame({f / FPS})")
            ff.stdin.write(base64.b64decode(d.split(",", 1)[1]))
        ff.stdin.close(); ff.wait(); await b.close()


def reflect_music(dur, rng):
    """iqtiboslarga faqat sokin, o'ylantiruvchi musiqa (quvnoq treklar yo'q)"""
    pool = (audio.MUSIC.get("eleven") or {}).get("reflect") or []
    if not pool:
        return None
    t = pool[int(rng.integers(len(pool)))]
    f = ROOT / "producer" / "music" / t["file"]
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(f), "-f", "f32le", "-ac", "1", "-ar", str(audio.SR), "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).copy()
    n = int(dur * audio.SR); off = int(rng.integers(0, max(1, len(x) - n))) if len(x) > n else 0
    x = x[off:off + n]; x = x / (np.sqrt((x ** 2).mean()) + 1e-6) * .12
    audio.LAST_TRACK.update(title=t["title"], credit=t.get("credit", ""))
    return x


def produce_quote(qpath, out):
    q = json.loads(Path(qpath).read_text(encoding="utf-8")); out = Path(out); out.mkdir(parents=True, exist_ok=True)
    silent = out / "silent.mp4"; asyncio.run(_frames(q, silent))
    rng = np.random.default_rng(abs(hash(q["id"])) % 2**32)
    mus = reflect_music(DUR, rng)
    sr = audio.SR; n = int(DUR * sr)
    mus = np.zeros(n, np.float32) if mus is None else np.resize(np.asarray(mus, np.float32), n)
    fade = np.ones(n, np.float32); k = int(1.5 * sr); fade[:int(.6 * sr)] = np.linspace(0, 1, int(.6 * sr)); fade[-k:] = np.linspace(1, 0, k)
    raw = out / "m.f32"; raw.write_bytes((mus * fade * .9).astype(np.float32).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(silent), "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", str(raw),
                    "-af", "loudnorm=I=-16:TP=-1.5", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
                    "-movflags", "+faststart", "-shortest", str(out / "video.mp4")], check=True)
    silent.unlink(); raw.unlink()
    cap = q["caption"]
    for a, b in (("«", '"'), ("»", '"'), ("“", '"'), ("”", '"')):
        cap = cap.replace(a, b)
    if credit_for(q):
        cap += "\n\n🖼 " + credit_for(q)
    credit = (audio.LAST_TRACK or {}).get("credit")
    if credit:
        cap += "\n\n" + (credit if credit.startswith("🎵") else ("🎵 " + credit if credit.startswith("Musiqa") else f"🎵 Musiqa: {credit}"))
    (out / "post.json").write_text(json.dumps({"caption": cap, "share_to_feed": True, "source": Path(qpath).name, "type": "quote"}, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    produce_quote(sys.argv[1], sys.argv[2])
