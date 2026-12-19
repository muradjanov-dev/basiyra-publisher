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


STATE = ROOT / "state" / "eleven.json"


def state():
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


def save_state(st):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


def auto_pick(gender):
    """config bo'sh bo'lsa — kutubxonadagi eng ko'p ishlatilgan o'zbekcha ovozni olib, saqlaydi"""
    st = state()
    if st.get("voices", {}).get(gender):
        return st["voices"][gender]
    for params in ({"language": "uz", "gender": gender, "page_size": 30, "sort": "usage_character_count_1y"},
                   {"language": "uz", "gender": gender, "page_size": 30}):
        vs = call("GET", "/v1/shared-voices", params).get("voices", [])
        vs = [v for v in vs if (v.get("gender") or "").lower() == gender] or vs
        for v in vs:
            try:
                r = add_shared(v["public_owner_id"], v["voice_id"], f"Basiyra {gender} - {v.get('name','')}"[:60])
                vid = r.get("voice_id") or v["voice_id"]
            except RuntimeError as e:
                print("ovoz qo'shilmadi:", str(e)[:120]); continue
            st.setdefault("voices", {})[gender] = vid
            st.setdefault("voice_names", {})[gender] = v.get("name")
            save_state(st)
            print(f"ElevenLabs {gender} ovoz tanlandi: {v.get('name')} ({vid})")
            return vid
    return None


def voice_for(gender, key=""):
    c = cfg().get("eleven", {})
    ids = c.get(gender) or []
    if ids:
        import hashlib
        ws = [max(0, (c.get("weights") or {}).get(i, 1)) for i in ids]
        h = int(hashlib.md5((key or "x").encode()).hexdigest()[8:16], 16) % max(1, sum(ws))
        for i, w in zip(ids, ws):
            if h < w:
                return i
            h -= w
        return ids[0]
    try:
        return auto_pick(gender)
    except Exception as e:  # noqa: BLE001
        print("ovoz tanlashda xato:", str(e)[:150]); return None


def allowed(need, priority=False):
    """oylik kreditni oy oxirigacha teng taqsimlaydi; hikoya (story) qismlari ustuvor"""
    import time
    if cfg().get("eleven", {}).get("only_story") and not priority:
        return False, -1, 0
    left, s = remaining()
    if left - need < 200:
        return False, left, 0
    reset = int(s.get("next_character_count_reset_unix") or 0)
    days = max(1.0, (reset - time.time()) / 86400) if reset else 30.0
    per_day = left / days
    today = time.strftime("%Y-%m-%d", time.gmtime(time.time() + 5 * 3600))
    used = state().get("used", {}).get(today, 0)
    ok = priority or used + need <= per_day * 1.05
    return ok, left, int(per_day - used)


def record(chars):
    import time
    st = state()
    today = time.strftime("%Y-%m-%d", time.gmtime(time.time() + 5 * 3600))
    u = st.setdefault("used", {})
    u[today] = u.get(today, 0) + chars
    for k in sorted(u)[:-14]:
        u.pop(k)
    save_state(st)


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


def samples(out_dir, n=3):
    """eng ko'p ishlatilgan o'zbekcha erkak va ayol ovozlaridan namunalar (har biri ~120 belgi)"""
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    text = "Assalomu alaykum! Bugun sizga ming yil oldin yashagan bir olimning hayratlanarli siri haqida hikoya qilib beraman."
    rows = []
    for gender in ("male", "female"):
        vs = call("GET", "/v1/shared-voices", {"language": "uz", "gender": gender, "page_size": 20, "sort": "usage_character_count_1y"}).get("voices", [])
        for k, v in enumerate(vs[:n]):
            try:
                r = add_shared(v["public_owner_id"], v["voice_id"], f"Basiyra {gender} {k+1} - {v.get('name','')}"[:60])
                vid = r.get("voice_id") or v["voice_id"]
                name = f"{gender}-{k+1}-{''.join(c for c in v.get('name','') if c.isalnum())[:20]}"
                tts(text, vid, out / f"{name}.mp3")
                rows.append(f"{name}\t{vid}\t{v.get('name')}\t{v.get('age')}\t{v.get('accent')}\t{(v.get('description') or '')[:80]}")
                print("namuna:", name, vid)
            except Exception as e:  # noqa: BLE001
                print("namuna xatosi:", v.get("name"), str(e)[:150])
    (out / "voices.tsv").write_text("\n".join(rows), encoding="utf-8")


if __name__ == "__main__" and "--samples" in sys.argv:
    samples(sys.argv[sys.argv.index("--samples") + 1])


def samples_ids(out_dir, spec):
    """spec: 'voice_id:name,...' — o'z kutubxonangizdagi yoki ulashilgan ovozlar (owner bo'lsa 'owner/voice_id:name')"""
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    text = "Assalomu alaykum! Bugun sizga ming yil oldin yashagan bir olimning hayratlanarli siri haqida hikoya qilib beraman."
    for item in spec.split(","):
        vid, name = item.split(":", 1)
        if "/" in vid:
            owner, vid0 = vid.split("/")
            try:
                vid = add_shared(owner, vid0, f"Basiyra - {name}")["voice_id"]
            except Exception as e:  # noqa: BLE001
                print("qo'shilmadi", name, str(e)[:120]); vid = vid0
        try:
            tts(text, vid, out / f"{name}.mp3"); print("namuna:", name, vid)
        except Exception as e:  # noqa: BLE001
            print("namuna xatosi:", name, str(e)[:150])


if __name__ == "__main__" and "--ids" in sys.argv:
    samples_ids(sys.argv[sys.argv.index("--ids") + 1], sys.argv[sys.argv.index("--ids") + 2])
