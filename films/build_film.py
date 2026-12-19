"""Gilded Illumination filmi: ovoz (ElevenLabs yoki bepul) → kadrlar (headless Chrome) → musiqa + effektlar → mp4.
  python films/build_film.py SCRIPT.json OUT_DIR [--voice VOICE_ID] [--stills 2,9,20] [--fake]
"""
import asyncio, base64, json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "producer"))
import produce, audio  # noqa: E402
FILM = ROOT / "films" / "gilded"
FPS = 30
GAP = .45


def narrate(script, out, voice, fake):
    lines, t = [], .5
    for i, sc in enumerate(script["scenes"]):
        mp3 = out / f"v{i}.mp3"
        words = None
        if not fake and voice:
            try:
                import eleven
                words = eleven.tts(sc["say"], voice, mp3)
            except Exception as e:  # noqa: BLE001
                print("ElevenLabs xatosi, bepul ovoz:", str(e)[:150])
        if words is None:
            if fake:
                produce.fake_tts(sc["say"], mp3, out / f"v{i}.srt"); words = []
            else:
                words = produce.tts_words(sc["say"], mp3, "uz-UZ-SardorNeural")
        d = produce.dur(mp3)
        words = [[w[0], w[1], w[2]] for w in words]
        lines.append({"start": round(t, 3), "dur": round(d, 3), "text": sc["say"], "words": words, "mp3": str(mp3)})
        t += d + GAP + (.35 if i in (0, 3) else 0)
    return {"lines": lines, "total": round(t + 1.4, 3)}


async def frames(timing, out_mp4, stills=None):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=produce.CHROME, args=["--allow-file-access-from-files"])
        pg = await b.new_page(viewport={"width": 1080, "height": 1920})
        await pg.add_init_script(f"window.TIMING={json.dumps(timing)}")
        await pg.goto((FILM / "index.html").as_uri())
        await pg.wait_for_function("window.READY===true", timeout=120000)
        ev = await pg.evaluate("window.EV")
        if stills:
            for s in stills:
                d = await pg.evaluate(f"(()=>{{render({s});return document.getElementById('c').toDataURL('image/jpeg',.9)}})()")
                Path(out_mp4).with_name(f"still_{s}.jpg").write_bytes(base64.b64decode(d.split(",", 1)[1]))
            await b.close(); return ev
        n = int(timing["total"] * FPS)
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-",
                               "-vf", "scale=in_range=pc:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                               "-profile:v", "high", "-level", "4.1", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709",
                               "-color_trc", "bt709", str(out_mp4)], stdin=subprocess.PIPE)
        for f in range(n):
            d = await pg.evaluate(f"(()=>{{render({f / FPS});return document.getElementById('c').toDataURL('image/jpeg',.92)}})()")
            ff.stdin.write(base64.b64decode(d.split(",", 1)[1]))
            if f % 150 == 0:
                print(f"kadr {f}/{n}", flush=True)
        ff.stdin.close(); ff.wait(); await b.close()
        return ev


def mix(timing, ev, silent, out, work):
    import numpy as np, random
    sr = audio.SR; total = timing["total"]; n = int(total * sr); rng = np.random.default_rng(7)
    def load(path):
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, dtype=np.float32).copy()
    voice = np.zeros(n, np.float32)
    for L in timing["lines"]:
        a = load(L["mp3"]); i = int(L["start"] * sr); voice[i:i + len(a)] += a[:max(0, n - i)]
    sfx = np.zeros(n, np.float32)
    for e in ev:
        try:
            s, sync = audio.sample(e["type"], rng)
        except Exception:  # noqa: BLE001
            continue
        s = np.asarray(s, np.float32); i = int(e["t"] * sr) - int(sync * sr)
        if i < 0: s = s[-i:]; i = 0
        sfx[i:i + len(s)] += .55 * s[:max(0, n - i)]
    try:
        m = audio.real_music("mystery", total, rng)
        mus = np.asarray(m if m is not None else np.zeros(n), np.float32)
    except Exception as e:  # noqa: BLE001
        print("musiqa:", e); mus = np.zeros(n, np.float32)
    mus = np.resize(mus, n) if len(mus) < n else mus[:n]
    env = np.convolve(np.abs(voice), np.ones(int(.25 * sr)) / int(.25 * sr), mode="same")
    duck = 1 - .72 * np.clip(env / (env.max() + 1e-6) * 4, 0, 1)
    mixd = voice + .55 * sfx + .5 * mus * duck
    fade = np.ones(n, np.float32); k = int(1.2 * sr); fade[-k:] = np.linspace(1, 0, k)
    mixd *= fade
    wav = Path(work) / "mix.f32"; wav.write_bytes(mixd.astype(np.float32).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(silent), "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", str(wav),
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                    "-movflags", "+faststart", "-shortest", str(out)], check=True)


def main():
    sp, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    script = json.loads(sp.read_text(encoding="utf-8"))
    voice = sys.argv[sys.argv.index("--voice") + 1] if "--voice" in sys.argv else None
    fake = "--fake" in sys.argv
    stills = [float(x) for x in sys.argv[sys.argv.index("--stills") + 1].split(",")] if "--stills" in sys.argv else None
    timing = narrate(script, out, voice, fake)
    (out / "timing.json").write_text(json.dumps(timing, ensure_ascii=False, indent=1), encoding="utf-8")
    print("davomiylik:", timing["total"])
    ev = asyncio.run(frames(timing, out / "silent.mp4", stills))
    if stills:
        return
    mix(timing, ev, out / "silent.mp4", out / "video.mp4", out)
    print("tayyor:", out / "video.mp4")


if __name__ == "__main__":
    main()
