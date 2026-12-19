"""ElevenLabs ovozi (o'zbekcha, erkak va ayol) — so'zma-so'z vaqtlar bilan.

Kalit: GitHub secret ELEVENLABS_API_KEY. Kredit tugasa produce.py bepul edge-tts ga o'tadi.
  python producer/eleven.py --check     # obuna holati va o'zbekcha ovozlar ro'yxati
"""
import base64, json, os, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = "https://api.elevenlabs.io"
CFG = ROOT / "config" / "voices.json"


def key():
    return (os.environ.get("ELEVENLABS_API_KEY") or "").strip()


def enabled():
    return bool(key()) and not os.environ.get("NO_ELEVEN")


def call(method, path, params=None, body=None, timeout=120):
    url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(url, data=data, method=method,
                               headers={"xi-api-key": key(), "Content-Type": "application/json", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=timeout) as f:
            return json.loads(f.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"ElevenLabs {e.code}: {e.read().decode()[:300]}") from None


def remaining():
    s = call("GET", "/v1/user/subscription")
    return int(s.get("character_limit", 0)) - int(s.get("character_count", 0)), s


def cfg():
    return json.loads(CFG.read_text(encoding="utf-8")) if CFG.exists() else {}


def voice_for(gender):
    c = cfg().get("eleven", {})
    ids = c.get(gender) or []
    return ids[0] if ids else None


def tts(text, voice_id, mp3):
    """mp3 yozadi va [[boshi, oxiri, so'z], ...] qaytaradi"""
    c = cfg().get("eleven", {})
    body = {"text": text, "model_id": c.get("model", "eleven_v3"),
            "voice_settings": c.get("settings", {"stability": 0.5, "similarity_boost": 0.8, "style": 0.2, "use_speaker_boost": True})}
    if c.get("language_code", "uz"):
        body["language_code"] = c.get("language_code", "uz")
    try:
        d = call("POST", f"/v1/text-to-speech/{voice_id}/with-timestamps", {"output_format": "mp3_44100_128"}, body, timeout=300)
    except RuntimeError as e:
        if "language" in str(e).lower() and "language_code" in body:      # ba'zi modellar language_code qabul qilmaydi
            body.pop("language_code")
            d = call("POST", f"/v1/text-to-speech/{voice_id}/with-timestamps", {"output_format": "mp3_44100_128"}, body, timeout=300)
        else:
            raise
    Path(mp3).write_bytes(base64.b64decode(d["audio_base64"]))
    al = d.get("normalized_alignment") or d.get("alignment") or {}
    ch, st, en = al.get("characters", []), al.get("character_start_times_seconds", []), al.get("character_end_times_seconds", [])
    words, cur, a, b = [], "", None, None
    for x, s0, e0 in zip(ch, st, en):
        if x.isspace():
            if cur:
                words.append([a, b, cur]); cur = ""
            continue
        if not cur:
            a = s0
        cur += x; b = e0
    if cur:
        words.append([a, b, cur])
    return words


def check():
    left, s = remaining()
    print(f"obuna: {s.get('tier')} | ishlatilgan {s.get('character_count')} / {s.get('character_limit')} | qoldi {left} | yangilanish {s.get('next_character_count_reset_unix')}")
    mine = call("GET", "/v2/voices", {"page_size": 100}).get("voices", [])
    print("Mening ovozlarim:")
    for v in mine:
        lab = v.get("labels") or {}
        print(f"  {v['voice_id']}  {v.get('name')}  {lab.get('gender','')} {lab.get('accent','')} {lab.get('language','')}")
    shared = call("GET", "/v1/shared-voices", {"language": "uz", "page_size": 40, "sort": "usage_character_count_1y"}).get("voices", [])
    print("Kutubxonadagi o'zbekcha ovozlar:")
    for v in shared:
        print(f"  {v.get('voice_id')}  owner={v.get('public_owner_id')}  {v.get('name')} | {v.get('gender')} | {v.get('age')} | {v.get('accent')} | {v.get('use_case')} | {(v.get('description') or '')[:60]}")


def add_shared(public_owner_id, voice_id, name):
    return call("POST", f"/v1/voices/add/{public_owner_id}/{voice_id}", body={"new_name": name})


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    elif "--add" in sys.argv:
        i = sys.argv.index("--add"); print(add_shared(sys.argv[i + 1], sys.argv[i + 2], sys.argv[i + 3]))
