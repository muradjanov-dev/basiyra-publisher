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
EDGE_VOICES = {"male": "uz-UZ-SardorNeural", "female": "uz-UZ-MadinaNeural"}
RATE = os.environ.get("VOICE_RATE", "+12%")
FPS = 30
PAD, LEAD = 0.06, 0.04   # sahnalar orasida pauza bo'lmasin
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


def tts_words(text, mp3, voice=None):
    """edge-tts Python API: audio + har bir so'zning vaqti (WordBoundary)."""
    import edge_tts

    async def go():
        com = edge_tts.Communicate(text, voice or VOICE, rate=RATE, boundary="WordBoundary")
        words = []
        with open(mp3, "wb") as f:
            async for ch in com.stream():
                if ch["type"] == "audio":
                    f.write(ch["data"])
                elif ch["type"] in ("WordBoundary", "SentenceBoundary"):
                    a = ch["offset"] / 1e7; b = a + ch["duration"] / 1e7
                    words.append([a, b, ch["text"], ch["type"]])
        return words
    return asyncio.run(go())


def tts(text, mp3, srt, voice=None):
    """mp3 yozadi va so'zlar ro'yxatini qaytaradi: [[boshi, oxiri, so'z], ...]"""
    last = None
    for attempt in range(4):
        try:
            ws = tts_words(text, mp3, voice)
            if mp3.exists() and mp3.stat().st_size > 1000:
                w = [x[:3] for x in ws if x[3] == "WordBoundary"]
                if w:
                    return w
                # faqat jumla chegaralari kelsa — so'zlarga taqsimlaymiz
                return spread([[a, b, t] for a, b, t, _ in ws] or [[0.1, dur(mp3), text]])
        except Exception as e:  # noqa: BLE001
            last = e
    # zaxira: CLI + SRT
    run("edge-tts", "--voice", voice or VOICE, f"--rate={RATE}", "--text", text,
        "--write-media", str(mp3), "--write-subtitles", str(srt))
    if not (mp3.exists() and mp3.stat().st_size > 1000):
        raise RuntimeError(f"TTS ishlamadi: {text[:40]} ({last})")
    return spread(parse_subs(srt))


def spread(cues):
    """jumla/bo'lak vaqtlarini so'zlarga harf soniga qarab bo'lib beradi"""
    out = []
    for a, b, t in cues:
        ws = t.split(); tot = sum(len(w) + 2 for w in ws) or 1; x = a
        for w in ws:
            d = (b - a) * (len(w) + 2) / tot; out.append([x, x + d, w]); x += d
    return out


def group_words(words, max_words=4, max_chars=26):
    """so'zlarni ekranga chiqadigan qisqa bo'laklarga yig'adi (karaoke uchun)"""
    cues, cur = [], []
    for w in words:
        cur.append(w)
        txt = " ".join(x[2] for x in cur)
        if len(cur) >= max_words or len(txt) >= max_chars or w[2].endswith((".", "!", "?", ",", ":", "—")):
            cues.append([cur[0][0], cur[-1][1], txt, [list(x) for x in cur]]); cur = []
    if cur:
        cues.append([cur[0][0], cur[-1][1], " ".join(x[2] for x in cur), [list(x) for x in cur]])
    for i in range(len(cues) - 1):           # bo'laklar orasida bo'shliq qolmasin
        cues[i][1] = max(cues[i][1], cues[i + 1][0])
    return cues


def fake_tts(text, mp3, srt, voice=None):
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
    return spread(parse_subs(srt))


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
                               "-c:v", "mjpeg", "-i", "-", "-vf", "scale=in_range=pc:out_range=tv,format=yuv420p",
                               "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-profile:v", "high", "-level", "4.1",
                               "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                               str(out_mp4)], stdin=subprocess.PIPE)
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


ACT_RULES = [  # diktor matnidagi fe'llar → ekrandagi harakat
    ("explode", r"portla"), ("beam", r"\bnur|yorug.lik"), ("climb", r"cho.qqiga|tepalikka|tog.ga chiq"),
    ("measure", r"o.lcha"), ("count", r"\bsana|ro.yxat|hisoblab"), ("orbit", r"atrofida aylan"),
    ("travel", r"yo.l oldi|suzib|yetib bor|olib bord|tarqal|safar|sayohat|qochdi|yo.l bos|jo.natdi"),
    ("fly", r"uchadi|uchib|uchar"), ("build", r"qurdi|qurdir|qurilgan|quradi"), ("write", r"yozdi|yozgan|yoza boshla|bitgan|tarjima"),
    ("split", r"bo.lak|bo.linadi|sochil"), ("merge", r"birik|qo.shilib|yig.iladi|jamladi"), ("grow", r"kattalash|o.sadi|o.sgan|barobar"),
    ("fall", r"tushib|qulab|tushdi"), ("think", r"angladi|tushundi"),
]


def auto_acts(script):
    """ssenariyda "act" berilmagan sahnalar uchun fe'llardan harakat tanlaydi"""
    used, seen, prev = 0, set(), None
    if any(sc.get("act") for sc in script["scenes"]):
        return 0                       # ssenariy muallifi o'zi belgilagan bo'lsa — tegmaymiz
    for i, sc in enumerate(script["scenes"]):
        if sc.get("noact") or sc.get("type") not in ("hook", "icons", "big") or used >= 2:
            continue
        say = sc.get("say", "").lower()
        for name, rx in ACT_RULES:
            if name not in seen and name != prev and re.search(rx, say):
                sc["act"] = {"type": name}; used += 1; seen.add(name); prev = name; break
    return used


def pick_gender(script):
    if script.get("voice") in ("male", "female"):
        return script["voice"]
    import hashlib
    key = script.get("story") or script.get("id") or str(script.get("title"))
    return "male" if int(hashlib.md5(key.encode()).hexdigest(), 16) % 2 else "female"


TAG = re.compile(r"\[[^\]]{1,40}\]")

# o‘/g‘ talaffuzi: ssenariydagi ‘ (U+2018) ovoz modellari uchun tinish belgisi bo'lib ko'rinadi va
# "o‘n" -> "on", "g‘oz" -> "goz" deb o'qiladi. Sinovda eng to'g'ri o'qilgan yozuvlar (2026-12-21):
# ElevenLabs — o' g' (ASCII), edge-tts — oʻ gʻ (U+02BB).
OG = re.compile(r"(?<=[oOgG])[‘ʻ`']")


def speakable(text, provider):
    return OG.sub("'" if provider == "eleven" else "ʻ", text)


def display_words(words):
    """ovozdan qaytgan so'zlarni ekranda yana ‘ bilan ko'rsatamiz"""
    return [[a, b, OG.sub("‘", w)] for a, b, w in words]


def strip_tags(text):
    return re.sub(r"\s{2,}", " ", TAG.sub("", text)).strip()


def drop_tag_words(words):
    out, inside = [], False
    for w in words:
        t = w[2]
        if t.startswith("["):
            inside = True
        if not inside:
            out.append(w)
        if t.endswith("]") or "]" in t:
            inside = False
    return out


def tighten(mp3, words, speed=None):
    """ElevenLabs ovozining boshidagi/oxiridagi jimlikni kesadi va biroz tezlashtiradi; so'z vaqtlarini moslaydi"""
    speed = float(speed or os.environ.get("VOICE_SPEED", "1.1"))
    if not words:
        return words
    a = max(0.0, words[0][0] - 0.04); b = words[-1][1] + 0.10
    tmp = str(mp3) + ".t.mp3"
    run("ffmpeg", "-y", "-loglevel", "error", "-ss", f"{a:.3f}", "-to", f"{b:.3f}", "-i", str(mp3),
        "-af", f"atempo={speed:.3f}", "-ar", "44100", "-b:a", "160k", tmp)
    os.replace(tmp, mp3)
    return [[round((w[0] - a) / speed, 3), round((w[1] - a) / speed, 3), *w[2:]] for w in words]


def silence(mp3, d=1.6):
    run("ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"anullsrc=r=24000:cl=mono:d={d}", str(mp3))


def narrate(script, work, fake):
    """har sahna uchun mp3 + so'z vaqtlari. ElevenLabs (kredit yetsa) yoki bepul edge-tts."""
    import eleven
    gender = pick_gender(script)
    says = [sc["say"] for sc in script["scenes"]]
    provider = "edge"
    if not fake and eleven.enabled():
        try:
            need = sum(len(x) for x in says) + 20
            ok, left, today_left = eleven.allowed(need, priority=bool(script.get("story")))
            vid = eleven.voice_for(gender, script.get("story") or script.get("id") or "") if ok else None
            print(f"ElevenLabs: qoldi {left}, bugungi limit {today_left}, kerak {need}, ovoz {gender} {vid}")
            if vid:
                out = []
                for i, t in enumerate(says):
                    mp3 = work / f"s{i}.mp3"
                    if not strip_tags(t):
                        silence(mp3, 0.3); out.append((mp3, [])); continue
                    if not t.lstrip().startswith("["):   # hissiyotli, quvnoq o'qish
                        t = "[excited] " + t
                    out.append((mp3, drop_tag_words(display_words(tighten(mp3, eleven.tts(speakable(t, "eleven"), vid, mp3))))))
                eleven.record(need)
                return out, {"provider": "elevenlabs", "gender": gender, "voice": vid}
            print("ElevenLabs: bugungi ulush tugadi yoki ovoz yo'q — bepul ovoz")
        except Exception as e:  # noqa: BLE001
            print("ElevenLabs xatosi, bepul ovozga o'tildi:", str(e)[:200])
    voice = EDGE_VOICES[gender]
    out = []
    for i, t in enumerate(says):
        mp3, srt = work / f"s{i}.mp3", work / f"s{i}.srt"
        if not strip_tags(t):
            silence(mp3, 0.3); out.append((mp3, [])); continue
        out.append((mp3, display_words((fake_tts if fake else tts)(speakable(strip_tags(t), "edge"), mp3, srt, voice))))
    return out, {"provider": provider, "gender": gender, "voice": voice}


def produce(script_path, out_dir, fake=False):
    script = json.loads(Path(script_path).read_text(encoding="utf-8"))
    feats = json.loads((ROOT / "config" / "features.json").read_text(encoding="utf-8")) if (ROOT / "config" / "features.json").exists() else {}
    dm = script.get("dm")
    if dm and feats.get("dm"):            # "izohga so'z yozing — DM'ga yuboraman" CTA
        if dm.get("cta"):
            script["scenes"][-1] = dm["cta"]
        if dm.get("caption_cta"):
            script["caption"] = re.sub(r"👇[^\n]*", dm["caption_cta"], script["caption"], count=1)
        script["dm_on"] = True
    else:
        dm = None
    print("harakatlar:", auto_acts(script))
    if "style" not in script and not script.get("story"):
        import random   # ~40% postlar — kinetik tipografiya uslubida
        script["style"] = "collage"   # birinchi post uslubi (personaj + manzara); kinetik faqat aniq so'ralganda
    if "look" not in script:   # uslub terisi navbatma-navbat: lenta bir xil ko'rinmasin (hikoya qismlari bir xil teri)
        import hashlib
        try:
            looks = json.loads((ROOT / "config" / "features.json").read_text(encoding="utf-8")).get("looks")
        except Exception:  # noqa: BLE001
            looks = None
        looks = looks or ["collage", "gilded", "riso", "ink", "chalk", "poster", "silent", "blueprint", "neon", "papercut", "ukiyoe", "watercolor"]
        key = script.get("story") or script.get("id") or str(script.get("title"))
        script["look"] = looks[int(hashlib.md5(("look" + key).encode()).hexdigest()[:8], 16) % len(looks)]
    print("uslub terisi:", script["look"])
    if feats.get("brand_card", True) and not any(sc.get("type") == "brand" for sc in script["scenes"]):
        script["scenes"].append({"type": "brand", "say": "" if script.get("story") else feats.get("tagline_say", "Basiyra mind. Qalb ko‘zi bilan ko‘ring.")})
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp())
    mp3s, durs, caps = [], [], []
    narr, vinfo = narrate(script, work, fake)
    for (mp3, words) in narr:
        mp3s.append(mp3)
        durs.append(round(dur(mp3) + PAD + LEAD, 3))
        caps.append(group_words(words))
    silent = work / "silent.mp4"
    asyncio.run(render(script, durs, caps, silent))
    info = mix(silent, mp3s, durs, out_dir / "video.mp4", script, work)
    if info.get("credit"):
        script["caption"] = script["caption"].rstrip() + f"\n\n🎵 {info['credit']}"
    for a, b in (("«", '"'), ("»", '"'), ("“", '"'), ("”", '"')):   # Instagram yuklashda muammo bermasligi uchun
        script["caption"] = script["caption"].replace(a, b)
    post = {"caption": script["caption"], "share_to_feed": True, "source": Path(script_path).name, "sound": info, "voice": vinfo, "look": script.get("look")}
    if dm:
        post["dm"] = {k: dm[k] for k in ("keyword", "reply", "public_reply") if k in dm}
    (out_dir / "post.json").write_text(json.dumps(post, ensure_ascii=False, indent=2), encoding="utf-8")
    shutil.rmtree(work, ignore_errors=True)
    print(f"tayyor: {out_dir/'video.mp4'} ({sum(durs):.1f} s)")


if __name__ == "__main__":
    a = sys.argv[1:]
    fake = "--fake" in a
    a = [x for x in a if x != "--fake"]
    produce(a[0], a[1], fake)
