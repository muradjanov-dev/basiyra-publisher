"""Ssenariy JSON -> ovoz (edge-tts) -> video (kit.html + headless Chrome) -> MP4.

Ishlatish:
  python producer/produce.py scripts/002-ulugbek.json out_dir/
  python producer/produce.py --next queue_dir        # navbatdagi birinchi ssenariyni tayyorlaydi
Chiqadi: out_dir/video.mp4 va out_dir/post.json
"""
import asyncio, base64, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "producer"))
KIT = ROOT / "producer" / "kit.html"
VOICE = os.environ.get("VOICE", "uz-UZ-SardorNeural")
RATE = os.environ.get("VOICE_RATE", "+4%")
FPS = 30
PAD, LEAD = 0.45, 0.25
CHROME = os.environ.get("CHROME", shutil.which("google-chrome") or shutil.which("chromium") or "/usr/bin/google-chrome")


def run(*a, **k):
    return subprocess.run(a, check=True, **k)


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", str(p)]))


def ts(x):
    h, m, s = x.strip().replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def parse_subs(path):
    cues = []
    for blk in Path(path).read_text(encoding="utf-8").strip().split("\n\n"):
        lines = [l for l in blk.splitlines() if l.strip()]
        tl = [l for l in lines if "-->" in l]
        if not tl:
            continue
        a, b = [ts(x) for x in tl[0].split("-->")]
        cues.append([a, b, " ".join(lines[lines.index(tl[0]) + 1:])])
    return cues


def tts(text, mp3, srt):
    for attempt in range(4):
        try:
            run("edge-tts", "--voice", VOICE, f"--rate={RATE}", "--text", text,
                "--write-media", str(mp3), "--write-subtitles", str(srt))
            if mp3.exists() and mp3.stat().st_size > 1000:
                return
        except subprocess.CalledProcessError:
            pass
    raise RuntimeError(f"TTS ishlamadi: {text[:40]}")


def fake_tts(text, mp3, srt):
    """Internet bo'lmaganda sinov uchun: jim audio + taxminiy subtitrlar."""
    words = text.split()
    d = max(2.5, len(words) * 0.42)
    run("ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"anullsrc=r=24000:cl=mono:d={d}", str(mp3))
    parts, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= 7 or w.endswith((".", "!", "?")):
            parts.append(cur); cur = []
    if cur:
        parts.append(cur)
    t, out = 0.1, []
    def f(x):
        return f"00:00:{int(x):02d},{int((x % 1) * 1000):03d}"
    for i, p in enumerate(parts, 1):
        e = t + len(p) * 0.42
        out.append(f"{i}\n{f(t)} --> {f(e)}\n{' '.join(p)}\n")
        t = e
    Path(srt).write_text("\n".join(out), encoding="utf-8")


async def render(script, durs, caps, out_mp4):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME, args=["--allow-file-access-from-files"])
        pg = await b.new_page(viewport={"width": 1080, "height": 1920})
        await pg.goto(KIT.as_uri())
        await pg.wait_for_function("window.READY===true", timeout=60000)
        await pg.evaluate("([s,d,c])=>window.setup(s,d,c)", [script, durs, caps])
        n = int(sum(durs) * FPS)
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS),
                               "-c:v", "mjpeg", "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                               "-pix_fmt", "yuv420p", str(out_mp4)], stdin=subprocess.PIPE)
        for f in range(n):
            d = await pg.evaluate(f"window.frame({f / FPS})")
            ff.stdin.write(base64.b64decode(d.split(",", 1)[1]))
        ff.stdin.close(); ff.wait()
        await b.close()


def mix(silent, mp3s, durs, out, script, work):
    import audio
    tot = sum(durs)
    starts = [sum(durs[:i]) for i in range(len(durs))]
    info, has_music = audio.build(script, starts, durs, work / "music.wav", work / "sfx.wav")
    print("ovoz dizayni:", info)
    ins, flt = ["-i", str(silent)], []
    for i, (m, st) in enumerate(zip(mp3s, starts)):
        ins += ["-i", str(m)]
        ms = int((st + LEAD) * 1000)
        flt.append(f"[{i+1}:a]adelay={ms}|{ms},aresample=48000,aformat=channel_layouts=stereo[a{i}]")
    n = len(mp3s)
    flt.append("".join(f"[a{i}]" for i in range(n)) + f"amix=inputs={n}:normalize=0[vo]")
    ins += ["-i", str(work / "sfx.wav")]
    flt.append(f"[{n+1}:a]aformat=channel_layouts=stereo,volume=0.7[fx]")
    if has_music:
        ins += ["-i", str(work / "music.wav")]
        flt.append("[vo]asplit=2[vo1][key]")
        flt.append(f"[{n+2}:a]aformat=channel_layouts=stereo,volume=0.32[mu]")
        flt.append("[mu][key]sidechaincompress=threshold=0.02:ratio=6:attack=30:release=450[duck]")
        flt.append("[vo1][fx][duck]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1.5[aout]")
    else:
        flt.append("[vo][fx]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5[aout]")
    run("ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", ";".join(flt), "-map", "0:v", "-map", "[aout]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-t", f"{tot:.3f}", str(out))
    return info


def produce(script_path, out_dir, fake=False):
    script = json.loads(Path(script_path).read_text(encoding="utf-8"))
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp())
    mp3s, durs, caps = [], [], []
    for i, sc in enumerate(script["scenes"]):
        mp3, srt = work / f"s{i}.mp3", work / f"s{i}.srt"
        (fake_tts if fake else tts)(sc["say"], mp3, srt)
        mp3s.append(mp3)
        durs.append(round(dur(mp3) + PAD + LEAD, 3))
        caps.append(parse_subs(srt))
    silent = work / "silent.mp4"
    asyncio.run(render(script, durs, caps, silent))
    info = mix(silent, mp3s, durs, out_dir / "video.mp4", script, work)
    post = {"caption": script["caption"], "share_to_feed": True, "source": Path(script_path).name, "sound": info}
    (out_dir / "post.json").write_text(json.dumps(post, ensure_ascii=False, indent=2), encoding="utf-8")
    shutil.rmtree(work, ignore_errors=True)
    print(f"tayyor: {out_dir/'video.mp4'} ({sum(durs):.1f} s)")


if __name__ == "__main__":
    a = sys.argv[1:]
    fake = "--fake" in a
    a = [x for x in a if x != "--fake"]
    produce(a[0], a[1], fake)
