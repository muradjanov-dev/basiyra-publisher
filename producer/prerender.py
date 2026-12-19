"""Videolarni oldindan yasab, GitHub Release "videos" ga yuklaydi.

  python producer/prerender.py --shard 0 --of 10     # 10 ta parallel ishning 0-chisi
Har bir ssenariy uchun: <id>.mp4 va <id>.json (post matni, DM sozlamasi).
Allaqachon yuklangan videolar qayta yasalmaydi.
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "producer"))
import produce  # noqa: E402

TAG = "videos"


def existing():
    out = subprocess.run(["gh", "release", "view", TAG, "--json", "assets", "-q", ".assets[].name"],
                         capture_output=True, text=True)
    return set(out.stdout.split())


def main():
    a = sys.argv
    shard = int(a[a.index("--shard") + 1]) if "--shard" in a else 0
    of = int(a[a.index("--of") + 1]) if "--of" in a else 1
    limit = int(a[a.index("--limit") + 1]) if "--limit" in a else 10**6
    have = existing()
    files = sorted((ROOT / "scripts").glob("*.json")) + sorted((ROOT / "scripts" / "story").glob("*.json"))
    if shard == 0:   # chiqib bo'lgan postlarning videolarini o'chiramiz
        live = {f.stem for f in files}
        for name in sorted(have):
            if Path(name).stem not in live:
                subprocess.run(["gh", "release", "delete-asset", TAG, name, "-y"])
    todo = [f for i, f in enumerate(files) if i % of == shard and f"{f.stem}.mp4" not in have][:limit]
    print(f"shard {shard}/{of}: {len(todo)} ta video yasaladi")
    for f in todo:
        out = Path(tempfile.mkdtemp())
        try:
            produce.produce(f, out)
        except Exception as e:  # noqa: BLE001
            print(f"XATO {f.name}: {e}"); continue
        mp4, meta = out / f"{f.stem}.mp4", out / f"{f.stem}.json"
        (out / "video.mp4").rename(mp4); (out / "post.json").rename(meta)
        subprocess.run(["gh", "release", "upload", TAG, str(mp4), str(meta), "--clobber"], check=True)
        print("yuklandi:", f.stem)


if __name__ == "__main__":
    main()
