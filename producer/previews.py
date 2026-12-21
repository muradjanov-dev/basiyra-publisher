"""Keyingi N ta postni oldindan yasab, ko'rib chiqish uchun 'previews' release'ga qo'yadi.
state/upcoming.json — shu tartibda chiqadi (qayta yasalmaydi).
  python producer/previews.py 3
"""
import json, shutil, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "producer"))
import next as nx, produce  # noqa: E402


def quotes(n):
    import quote
    out = ROOT / "previews_out"; out.mkdir(exist_ok=True); files = []
    for f in sorted((ROOT / "scripts" / "quotes").glob("*.json"))[:n]:
        d = out / f.stem
        quote.produce_quote(f, d)
        shutil.copy(d / "video.mp4", out / f"quote-{f.stem}.mp4"); shutil.copy(d / "post.json", out / f"quote-{f.stem}.json")
        files += [str(out / f"quote-{f.stem}.mp4"), str(out / f"quote-{f.stem}.json")]
    if subprocess.run(["gh", "release", "view", "previews"], capture_output=True).returncode:
        subprocess.run(["gh", "release", "create", "previews", "--title", "Previews", "--notes", "Ko'rib chiqish uchun"], check=True)
    subprocess.run(["gh", "release", "upload", "previews", *files, "--clobber"], check=True)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "quotes":
        return quotes(int(sys.argv[2]) if len(sys.argv) > 2 else 3)
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    redo = sys.argv[2].split(",") if len(sys.argv) > 2 and sys.argv[2] else []
    have = [u for u in nx.upcoming() if (ROOT / "scripts" / f"{u}.json").exists()]
    bank = sorted((ROOT / "scripts").glob("*.json"))
    chosen = list(have)
    while len(chosen) < n:
        rest = [b for b in bank if b.stem not in chosen]
        if not rest:
            break
        chosen.append(nx.pick(rest).stem)
    out = ROOT / "previews_out"; out.mkdir(exist_ok=True)
    files = []
    for stem in [c for c in chosen if c not in have or c in redo]:
        d = out / stem
        produce.produce(ROOT / "scripts" / f"{stem}.json", d)
        shutil.copy(d / "video.mp4", out / f"{stem}.mp4"); shutil.copy(d / "post.json", out / f"{stem}.json")
        files += [str(out / f"{stem}.mp4"), str(out / f"{stem}.json")]
    if files:
        subprocess.run(["gh", "release", "view", "previews"], capture_output=True).returncode or None
        if subprocess.run(["gh", "release", "view", "previews"], capture_output=True).returncode:
            subprocess.run(["gh", "release", "create", "previews", "--title", "Previews", "--notes", "Ko'rib chiqish uchun navbatdagi videolar"], check=True)
        subprocess.run(["gh", "release", "upload", "previews", *files, "--clobber"], check=True)
    nx.UPCOMING.write_text(json.dumps(chosen, ensure_ascii=False), encoding="utf-8")
    print("navbat:", chosen)


if __name__ == "__main__":
    main()
