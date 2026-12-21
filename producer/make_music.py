"""ElevenLabs Music bilan jonli, zerikarli bo'lmagan instrumental fon musiqalar kutubxonasi (bir marta yasaladi).
  python producer/make_music.py   → producer/music/eleven/*.mp3 + index.json yangilanadi
"""
import json, os, sys, urllib.request, urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "music" / "eleven"
TRACKS = [
    ("wonder", "curious-pizzicato", "Upbeat curious documentary underscore, playful pizzicato strings, marimba, light claps and shaker, 112 bpm, bright and modern, constant forward motion, instrumental, no vocals"),
    ("wonder", "discovery-pulse", "Modern science explainer background, pulsing synth arpeggio, plucked guitar, tight electronic drums, 118 bpm, optimistic and energetic, instrumental, no vocals"),
    ("wonder", "dutar-groove", "Uplifting Central Asian groove, dutar and rubab melody over doira frame drum and soft modern beat, 104 bpm, warm and lively, instrumental, no vocals"),
    ("wonder", "bright-steps", "Light hip-hop inspired documentary beat, piano stabs, pizzicato, snaps, 96 bpm, smart and confident, instrumental, no vocals"),
    ("mystery", "riddle-pulse", "Mysterious but driving underscore, ticking percussion, low staccato strings, plucked oud motif, rising tension, 100 bpm, suspenseful thriller documentary, instrumental, no vocals"),
    ("mystery", "desert-secret", "Suspenseful Middle Eastern mystery, oud and kanun motif, deep taiko pulses, shimmering risers, 92 bpm, cinematic investigation, instrumental, no vocals"),
    ("mystery", "night-chase", "Dark investigative documentary beat, muted electric guitar ostinato, heartbeat kick, synth bass, 108 bpm, gripping and tense, instrumental, no vocals"),
    ("epic", "rise-of-scholars", "Epic inspiring cinematic build, Central Asian ney flute lead, big frame drums and taikos, soaring strings, 100 bpm, heroic and proud, instrumental, no vocals"),
    ("epic", "golden-age", "Triumphant orchestral hybrid, driving ostinato strings, brass swells, oriental percussion, 110 bpm, grand historical discovery, instrumental, no vocals"),
    ("calm", "sufi-heart", "Warm Sufi inspired groove, ney flute melody, daf frame drum steady rhythm, soft tanbur, 90 bpm, spiritual yet moving, not sleepy, instrumental, no vocals"),
    ("calm", "reflective-beat", "Reflective lo-fi documentary beat, soft piano chords, warm bass, gentle but steady drums, 88 bpm, thoughtful and engaging, instrumental, no vocals"),
    ("calm", "garden-morning", "Hopeful acoustic morning, fingerpicked guitar, rubab accents, light percussion and handclaps, 100 bpm, gentle energy, instrumental, no vocals"),
]


def compose(prompt, ms, out):
    key = os.environ["ELEVENLABS_API_KEY"].strip()
    body = {"prompt": prompt, "music_length_ms": ms, "force_instrumental": True}
    r = urllib.request.Request("https://api.elevenlabs.io/v1/music?output_format=mp3_44100_128", data=json.dumps(body).encode(), method="POST",
                               headers={"xi-api-key": key, "Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=600) as f:
        out.write_bytes(f.read())


REFLECT = [
    ("reflect-ney-dusk", "Slow contemplative ambient: solo ney flute over soft sustained strings and a warm drone, 60 bpm, no drums, melancholic yet hopeful, spacious, meditative, instrumental, no vocals"),
    ("reflect-piano-rain", "Sparse reflective solo piano with soft rain ambience and gentle cello, 62 bpm, no drums, introspective, quiet and tender, instrumental, no vocals"),
    ("reflect-oud-night", "Calm oud improvisation with soft frame drum heartbeat far in the background and warm pad, 66 bpm, nostalgic, thoughtful, instrumental, no vocals"),
    ("reflect-strings-light", "Slow cinematic strings swelling gently with a celesta melody, 58 bpm, no drums, wistful and uplifting, like a quiet realization, instrumental, no vocals"),
    ("reflect-dutar-soft", "Soft fingerpicked dutar melody with a low drone and airy pad, 64 bpm, no percussion, peaceful Central Asian evening mood, instrumental, no vocals"),
]


def reflect():
    OUT.mkdir(parents=True, exist_ok=True)
    idx_p = ROOT / "music" / "index.json"; idx = json.loads(idx_p.read_text())
    el = idx.setdefault("eleven", {}); lst = el.setdefault("reflect", [])
    for slug, prompt in REFLECT:
        f = OUT / f"{slug}.mp3"
        if not f.exists():
            try:
                compose(prompt, 45000, f); print("yasaldi:", slug)
            except urllib.error.HTTPError as e:
                print("xato:", slug, e.code, e.read().decode()[:300]); continue
        if not any(t["file"] == f"eleven/{slug}.mp3" for t in lst):
            lst.append({"file": f"eleven/{slug}.mp3", "title": slug, "credit": ""})
    idx_p.write_text(json.dumps(idx, ensure_ascii=False, indent=1))


STINGS = [
    ("brand-sting-1", "Warm magical brand logo sting: a soft ney flute note rising into a bright chime sparkle, gentle and memorable, 2 seconds"),
    ("brand-sting-2", "Short uplifting sonic logo: plucked dutar arpeggio ending on a shimmering bell, friendly and warm, 2 seconds"),
    ("brand-sting-3", "Elegant sonic logo: soft whoosh into a glowing crystal chime with a tiny smile-like rising note, 2 seconds"),
]


def stings():
    import subprocess
    key = os.environ["ELEVENLABS_API_KEY"].strip(); sfx = ROOT / "sfx"; idx_p = sfx / "index.json"; idx = json.loads(idx_p.read_text())
    lst = idx.setdefault("brand", [])
    for slug, prompt in STINGS:
        wav = sfx / f"{slug}.wav"
        if not wav.exists():
            body = {"text": prompt, "duration_seconds": 2.4, "prompt_influence": 0.6}
            r = urllib.request.Request("https://api.elevenlabs.io/v1/sound-generation", data=json.dumps(body).encode(), method="POST",
                                       headers={"xi-api-key": key, "Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(r, timeout=300) as f:
                    (sfx / f"{slug}.mp3").write_bytes(f.read())
            except urllib.error.HTTPError as e:
                print("sting xatosi:", e.code, e.read().decode()[:200]); continue
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(sfx / f"{slug}.mp3"), "-ac", "1", "-ar", "48000", str(wav)], check=True)
            (sfx / f"{slug}.mp3").unlink()
            print("sting:", slug)
        if not any(x["file"] == wav.name for x in lst):
            lst.append({"file": wav.name, "sync": 0, "dur": 2.4})
    idx_p.write_text(json.dumps(idx, ensure_ascii=False, indent=1))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    idx_p = ROOT / "music" / "index.json"; idx = json.loads(idx_p.read_text())
    ms = int(os.environ.get("MUSIC_MS", "60000"))
    made = []
    for mood, slug, prompt in TRACKS:
        f = OUT / f"{slug}.mp3"
        if not f.exists():
            try:
                compose(prompt, ms, f); print("yasaldi:", slug)
            except urllib.error.HTTPError as e:
                print("xato:", slug, e.code, e.read().decode()[:300]); continue
        made.append((mood, slug))
    el = idx.setdefault("eleven", {})
    for mood, slug in made:
        el.setdefault(mood, [])
        if not any(t["file"] == f"eleven/{slug}.mp3" for t in el[mood]):
            el[mood].append({"file": f"eleven/{slug}.mp3", "title": slug, "credit": ""})
    idx_p.write_text(json.dumps(idx, ensure_ascii=False, indent=1))
    print("kutubxona:", {k: len(v) for k, v in el.items()})


if __name__ == "__main__":
    if "--stings" in sys.argv:
        stings()
    elif "--reflect" in sys.argv:
        reflect()
    else:
        main()
