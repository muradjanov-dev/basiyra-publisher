"""Bepul, mualliflik huquqisiz fon musiqa va effektlar — hammasi kod bilan sintez qilinadi.

Har bir video uchun ssenariy id'si asosida tasodifiy (lekin takrorlanuvchi) tanlov:
  - musiqa kayfiyati (yoki musiqasiz),
  - effektlar profili (yo'q / yengil / o'rtacha / boy),
  - qaysi sahnaga qaysi effekt mos kelishi.
"""
import random, wave
import numpy as np

SR = 48000


def _env(n, a=0.005, r=0.2):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / max(r, 1e-4))
    return e


def _lp(x, cut):
    """bir qutbli past chastota filtri; cut — Hz (skalyar yoki massiv)"""
    cut = np.broadcast_to(np.asarray(cut, dtype=float), x.shape)
    a = np.exp(-2 * np.pi * cut / SR)
    y = np.empty_like(x); z = 0.0
    for i in range(len(x)):
        z = (1 - a[i]) * x[i] + a[i] * z; y[i] = z
    return y


def _hp(x, cut):
    return x - _lp(x, cut)


def _norm(x, peak):
    m = np.max(np.abs(x)) or 1
    return x / m * peak


# ---------- effektlar ----------
def sfx_whoosh(rng):
    n = int(SR * rng.uniform(.45, .7)); t = np.linspace(0, 1, n)
    x = rng.standard_normal(n)
    cut = 300 + 5000 * np.sin(np.pi * t) ** 2
    y = _lp(x, cut) * np.sin(np.pi * t) ** 1.5
    return _norm(y, .5)


def sfx_paper(rng):
    n = int(SR * rng.uniform(.25, .4)); x = rng.standard_normal(n)
    crinkle = (rng.random(n) < .02).astype(float); crinkle = _lp(crinkle, 400) * 40
    y = _hp(x, 1800) * (0.3 + np.clip(crinkle, 0, 1)) * _env(n, .01, .12)
    return _norm(y, .35)


def sfx_pop(rng):
    n = int(SR * .09); t = np.arange(n) / SR
    f = rng.uniform(520, 760) * np.exp(-t * 28) + 160
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, .002, .03)
    return _norm(y, .45)


def sfx_tick(rng):
    n = int(SR * .03); t = np.arange(n) / SR
    y = np.sin(2 * np.pi * 3200 * t) * np.exp(-t * 300)
    return _norm(y, .2)


def sfx_ding(rng):
    n = int(SR * 1.6); t = np.arange(n) / SR; f = rng.choice([784, 880, 988, 1047])
    y = sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t * d) for a, m, d in [(1, 1, 2.5), (.5, 2.76, 4), (.25, 5.4, 6), (.15, 2, 3)])
    return _norm(y * np.minimum(1, t / .003), .4)


def sfx_boom(rng):
    n = int(SR * .9); t = np.arange(n) / SR
    f = 90 * np.exp(-t * 6) + 42
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4.5) + .3 * _lp(rng.standard_normal(n), 900) * np.exp(-t * 30)
    return _norm(y, .6)


def sfx_riser(rng):
    n = int(SR * 1.0); t = np.linspace(0, 1, n)
    x = _lp(rng.standard_normal(n), 400 + 6000 * t ** 2) * t ** 2
    s = np.sin(2 * np.pi * np.cumsum(200 + 800 * t ** 2) / SR) * t ** 3 * .3
    return _norm(x + s, .35)


def sfx_sparkle(rng):
    n = int(SR * .9); y = np.zeros(n); t = np.arange(n) / SR
    for k in range(7):
        st = int(k * SR * .08); f = rng.uniform(1800, 4200); m = n - st
        y[st:] += np.sin(2 * np.pi * f * t[:m]) * np.exp(-t[:m] * 14) * (1 - k / 9)
    return _norm(y, .22)


SFX = dict(whoosh=sfx_whoosh, paper=sfx_paper, pop=sfx_pop, tick=sfx_tick, ding=sfx_ding,
           boom=sfx_boom, riser=sfx_riser, sparkle=sfx_sparkle)

# ---------- haqiqiy yozib olingan effektlar (CC0, producer/sfx) ----------
import json as _json
from pathlib import Path as _P
_SFXDIR = _P(__file__).resolve().parent / "sfx"
LIB = _json.loads((_SFXDIR / "index.json").read_text()) if (_SFXDIR / "index.json").exists() else {}
_cache = {}


def read_wav(path):
    if path in _cache:
        return _cache[path]
    with wave.open(str(path), "rb") as w:
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    _cache[path] = x
    return x


def sample(cat, rng):
    """(audio, sync_soniya) — kategoriyadan tasodifiy yozuv; bo'lmasa sintez"""
    opts = LIB.get(cat)
    if opts:
        o = opts[int(rng.integers(len(opts)))]
        return read_wav(_SFXDIR / o["file"]), o["sync"]
    base = {"whoosh_slow": "whoosh", "stamp": "boom", "explode": "boom", "land": "boom", "fall": "riser",
            "write": "paper", "build": "paper", "appear": "pop", "clock": "tick"}.get(cat, cat)
    return SFX.get(base, sfx_pop)(rng), 0.0


# ---------- fon musiqa ----------
NOTE = lambda m: 440 * 2 ** ((m - 69) / 12)
MOODS = {
    # (akkordlar MIDI, tezlik bpm, arpejjio, puls)
    "wonder": ([[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]], 80, True, False),
    "mystery": ([[50, 53, 57], [50, 53, 58], [46, 50, 53], [48, 52, 55]], 70, False, True),
    "calm": ([[48, 52, 55, 59], [53, 57, 60, 64], [45, 48, 52, 55], [50, 53, 57, 60]], 76, True, False),
    "epic": ([[45, 52, 57], [41, 48, 53], [48, 55, 60], [43, 50, 55]], 88, False, True),
}


_MUSDIR = _P(__file__).resolve().parent / "music"
MUSIC = _json.loads((_MUSDIR / "index.json").read_text()) if (_MUSDIR / "index.json").exists() else {}
LAST_TRACK = {}


def real_music(mood, dur, rng):
    """haqiqiy ijro etilgan trekdan tasodifiy joydan bo'lak (CC BY 4.0)"""
    import subprocess
    el = (MUSIC.get("eleven") or {})
    pool = el.get(mood) or [x for v in el.values() for x in v]
    if mood in ("mystery", "hikoya") or rng.random() < .25:   # "Nevermore" — tomoshabinni ushlab turadigan ritm, boshqa kayfiyatlarda ham ba'zan
        pool = pool + [t for t in (MUSIC.get("tracks") or {}).get("mystery", []) if t.get("title") == "Nevermore"]
    if pool:   # jonli ElevenLabs musiqasi ustuvor; eski sekin treklardan faqat tanlab olinganlari
        tracks = pool + [t for t in (MUSIC.get("tracks") or {}).get(mood, []) if t.get("keep")]
    else:
        tracks = (MUSIC.get("tracks") or {}).get(mood)
    if not tracks:
        return None
    w = np.array([float(x.get("weight", 1)) for x in tracks]); w /= w.sum()   # yoqqan ritmik treklar ko'proq
    t = tracks[int(rng.choice(len(tracks), p=w))]
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(_MUSDIR / t["file"]), "-ac", "1", "-ar", str(SR),
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    n = int(SR * dur)
    if len(x) < n + SR:
        x = np.tile(x, int(np.ceil((n + SR) / max(1, len(x)))) + 1)
    lo = int(SR * min(6, max(0, len(x) / SR - dur - 1)))          # kirishni o'tkazib yuboramiz
    hi = max(lo + 1, len(x) - n - SR)
    st = int(rng.integers(lo, hi)); y = x[st:st + n].copy()
    rms = np.sqrt((y ** 2).mean()) + 1e-6; y *= 0.12 / rms        # bir xil balandlik
    fi, fo = int(SR * 1.5), int(SR * 2.5)
    y[:fi] *= np.linspace(0, 1, fi); y[-fo:] *= np.linspace(1, 0, fo)
    LAST_TRACK.update(title=t["title"], credit=t.get("credit", MUSIC.get("credit")))
    return np.clip(y, -1, 1)


def music(mood, dur, rng):
    y = real_music(mood, dur, rng)
    if y is not None:
        return y
    return synth_music(mood, dur, rng)


def synth_music(mood, dur, rng):
    chords, bpm, arp, pulse = MOODS[mood]
    n = int(SR * (dur + 1)); t = np.arange(n) / SR; out = np.zeros(n)
    bar = 4 * 60 / bpm
    for b in range(int(dur / bar) + 2):
        ch = chords[b % len(chords)]; s = int(b * bar * SR); e = min(n, int((b + 1) * bar * SR + SR * .8))
        if s >= n: break
        tt = t[: e - s]; env = np.minimum(1, tt / 1.2) * np.minimum(1, (tt[::-1]) / .8)
        for m in ch:  # yumshoq pad (biroz detunelangan)
            for dt in (-.0025, .0025):
                out[s:e] += .05 * env * np.sin(2 * np.pi * NOTE(m) * (1 + dt) * tt + rng.uniform(0, 6))
        out[s:e] += .06 * env * np.sin(2 * np.pi * NOTE(ch[0] - 12) * tt)
        if arp:
            step = 60 / bpm / 2
            for k in range(8):
                ps = s + int(k * step * SR)
                if ps >= n: break
                m = ch[[0, 1, 2, 1, -1, 1, 2, 0][k] % len(ch)] + 12
                L = min(int(SR * .9), n - ps); tk = np.arange(L) / SR
                out[ps:ps + L] += .045 * np.sin(2 * np.pi * NOTE(m) * tk) * np.exp(-tk * 4) * np.minimum(1, tk / .004)
        if pulse:
            for k in range(4):
                ps = s + int(k * 60 / bpm * SR)
                if ps >= n: break
                L = min(int(SR * .5), n - ps); tk = np.arange(L) / SR
                out[ps:ps + L] += .12 * np.sin(2 * np.pi * np.cumsum(70 * np.exp(-tk * 10) + 45) / SR) * np.exp(-tk * 7)
    out = _lp(out, 3500)
    fade = int(SR * 2); out[:fade] *= np.linspace(0, 1, fade); out[-fade:] *= np.linspace(1, 0, fade)
    return _norm(out, .5)[: int(SR * dur)]


def write_wav(path, x):
    x = np.clip(x, -1, 1); d = (x * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes())


# ---------- tanlov ----------
SERIES_MOODS = {
    "bizning olimlar": ["wonder", "epic", "mystery"],
    "bolaga tushuntirgandek": ["calm", "wonder"],
    "tafakkur": ["mystery", "wonder", "calm"],
    "hikoya": ["mystery", "epic"],
}


def plan(script, starts, durs):
    """qaysi musiqa va qaysi effekt qayerda — tasodifiy, lekin sahnaga mos."""
    rng = random.Random(script.get("id") or script.get("title", [""])[0])
    ser = "hikoya" if script.get("story") else (script.get("series") or "").lower()
    mood = script.get("music")
    if mood is None:
        mood = rng.choice(SERIES_MOODS["hikoya"]) if script.get("story") else None if rng.random() < .3 else rng.choice(SERIES_MOODS.get(ser, list(MOODS)))
    if mood == "none":
        mood = None
    prof = script.get("sfx")
    if prof is None:
        prof = rng.choices(["none", "light", "medium", "rich"], [.15, .35, .3, .2])[0]
    p = {"none": 0, "light": .35, "medium": .6, "rich": .85}[prof]
    trans = rng.choice(["whoosh", "paper"])          # bitta videoda bitta o'tish uslubi
    pops = rng.random() < p
    ev = []
    for i, (sc, st, d) in enumerate(zip(script["scenes"], starts, durs)):
        ty = sc.get("type", "big")
        if i and rng.random() < p:
            ev.append((st - .12, trans, .8))
        if ty == "hook" and rng.random() < p:
            ev.append((st + .05, rng.choice(["boom", "riser"]) if i else "boom", .7))
        if ty in ("hook", "icons", "cta") and pops:
            for k, _ in enumerate((sc.get("icons") or [])[:3]):
                ev.append((st + .12 + k * .18, "pop", .55))
        if ty == "number" and rng.random() < p:
            for k in range(10):
                ev.append((st + .3 + k * .16, "tick", .45))
            ev.append((st + 1.9, "ding", .6))
        if ty == "compare" and rng.random() < p:
            ev.append((st + 1.6, rng.choice(["ding", "boom"]), .7))
        if ty in ("big", "quote", "steps") and rng.random() < p * .8:
            ev.append((st + .25, "paper", .7))
        if ty == "brand":   # tovush logotipi — brend esda qolsin
            ev.append((st + .05, "brand" if LIB.get("brand") else "sparkle", .9))
        if ty == "cliff":
            ev.append((st + .2, "riser", .5))
            ev.append((st + max(.8, d - 1.5), "stamp", .85))
        a = sc.get("act"); at = (a.get("type") if isinstance(a, dict) else a) if a else None
        T = max(1, d * .85)
        if at in ("travel", "orbit", "fly", "climb"):
            ev.append((st + .5, "whoosh_slow", .6))
            if at == "travel": ev.append((st + T, "land", .5))
        elif at == "write":
            ev.append((st + .4, "write", .55)); ev.append((st + T * .55, "write", .45))
        elif at == "count":
            for k in range(6): ev.append((st + .3 + k * T / 6, "pop", .35))
        elif at == "build":
            for k in range(6): ev.append((st + (k + .7) * T / 6, "build", .45))
        elif at == "explode":
            ev.append((st + .1, "riser", .45)); ev.append((st + T * .45, "explode", .75))
        elif at == "grow":
            ev.append((st + .2, "riser", .45)); ev.append((st + T, "sparkle", .5))
        elif at == "fall":
            ev.append((st + .1, "fall", .5)); ev.append((st + T * .6, "land", .6))
        elif at == "beam":
            ev.append((st + .3, "sparkle", .5))
        elif at in ("split", "merge", "think"):
            ev.append((st + .3, "appear", .5))
        elif at == "measure":
            ev.append((st + .2, "whoosh", .4)); ev.append((st + T, "tick", .5))
        if ty == "recap" and i == 0:
            ev.append((st + .05, "whoosh", .6))
        if ty == "cta" and rng.random() < p:
            ev.append((st + .9, "sparkle", .7))
    return mood, prof, ev


def build(script, starts, durs, out_music, out_sfx):
    total = sum(durs)
    mood, prof, ev = plan(script, starts, durs)
    rng = np.random.default_rng(abs(hash(str(script.get("title")))) % 2**32)
    sfx = np.zeros(int(SR * (total + 2)))
    cache = {}
    pick = {}
    for t0, name, vol in ev:
        if name not in pick or name in ("pop", "build", "whoosh"):   # ba'zilari har safar boshqa variant
            pick[name] = sample(name, rng)
        x, sync = pick[name]
        s = max(0, int((t0 - sync) * SR)); e = min(len(sfx), s + len(x))
        if e > s:
            sfx[s:e] += x[: e - s] * vol
    write_wav(out_sfx, sfx[: int(SR * total)])
    has_music = mood is not None
    LAST_TRACK.clear()
    if has_music:
        write_wav(out_music, music(mood, total, rng))
    info = {"music": mood or "none", "sfx": prof, "events": len(ev)}
    if LAST_TRACK:
        info.update(track=LAST_TRACK["title"], credit=LAST_TRACK["credit"])
    return info, has_music
