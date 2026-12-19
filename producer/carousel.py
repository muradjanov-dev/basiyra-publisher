"""Bir necha sahifali post (karusel): ssenariydan 1080x1350 sahifalar, har biri keyingisiga "davomi" bilan ulanadi.
Rasmlar repoga (carousel/<id>/) qo'yiladi va raw.githubusercontent.com orqali Instagram'ga beriladi.
  python producer/carousel.py scripts/010-bir-foiz.json OUT_DIR   # faqat rasmlarni yasash (sinov)
"""
import asyncio, base64, hashlib, json, os, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "producer"))
import produce  # noqa: E402
PAGE = ROOT / "producer" / "carousel.html"
PALETTES = ["paper", "gilded", "chalk", "riso", "poster", "blueprint", "papercut", "night"]
TAG = re.compile(r"\[[^\]]{1,40}\]")


def clean(t):
    return re.sub(r"\s{2,}", " ", TAG.sub("", t or "")).strip()


def spec_from_script(s):
    cov = s.get("cover") or {}
    lines = cov.get("text") or (s.get("title") if isinstance(s.get("title"), list) else [s.get("title", "")])
    slides = [{"kind": "cover", "lines": lines, "icons": cov.get("icons") or (s["scenes"][0].get("icons") or [])[:2], "hi": cov.get("highlight", 1)}]
    for sc in s["scenes"]:
        if sc.get("type") in ("cta", "brand"):
            continue
        t = sc.get("text") or sc.get("label") or ""
        if sc.get("type") == "number":
            t = f"{sc.get('value', '')} {sc.get('unit', '')}".strip() or t
        if sc.get("type") == "quote":
            t = ""
        text = clean(sc.get("say"))
        if sc.get("type") == "quote" and sc.get("text"):
            text = f"«{sc['text']}»\n— {sc.get('who', '')}"
        ic = sc.get("icons") or ([sc["icon"]] if sc.get("icon") else [])
        slides.append({"kind": "page", "title": str(t).replace("\\n", "\n"), "text": text.replace("\n", " "), "icons": ic[:2]})
    slides = slides[:9] + [{"kind": "brand"}]
    key = s.get("id") or str(s.get("title"))
    pal = PALETTES[int(hashlib.md5(("car" + key).encode()).hexdigest()[:8], 16) % len(PALETTES)]
    return {"slides": slides, "series": s.get("series"), "palette": s.get("palette") or pal}


async def _render(spec, out):
    from playwright.async_api import async_playwright
    out.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=produce.CHROME, args=["--allow-file-access-from-files"])
        pg = await b.new_page(viewport={"width": 1080, "height": 1350})
        await pg.goto(PAGE.as_uri()); await pg.wait_for_function("window.READY===true", timeout=60000)
        await pg.evaluate("s=>window.setup(s)", spec)
        files = []
        for i in range(len(spec["slides"])):
            d = await pg.evaluate(f"window.slide({i})")
            f = out / f"{i + 1:02d}.jpg"; f.write_bytes(base64.b64decode(d.split(",", 1)[1])); files.append(f)
        await b.close()
    return files


def render(script, out):
    spec = spec_from_script(script)
    return spec, asyncio.run(_render(spec, Path(out)))


def caption(s):
    cap = s.get("caption", "")
    cap = re.sub(r"👇[^\n]*", "👉 Varaqlang — davomi keyingi sahifalarda. Qaysi sahifa sizni hayratlantirdi? Izohda yozing.", cap, count=1)
    for a, b in (("«", '"'), ("»", '"'), ("“", '"'), ("”", '"')):
        cap = cap.replace(a, b)
    return cap


def build_queue_item(sp, qdir):
    """karusel rasmlarini yasaydi, repoga push qiladi va navbatga post.json qo'yadi"""
    s = json.loads(Path(sp).read_text(encoding="utf-8"))
    stem = Path(sp).stem
    img_dir = ROOT / "carousel" / stem
    spec, files = render(s, img_dir)
    repo = os.environ.get("GITHUB_REPOSITORY", "muradjanov-dev/basiyra-publisher")
    git = ["git", "-C", str(ROOT), "-c", "user.name=publisher-bot", "-c", "user.email=publisher-bot@users.noreply.github.com"]
    subprocess.run(git + ["add", str(img_dir)], check=True)
    subprocess.run(git + ["commit", "-m", f"Auto: carousel {stem}"], check=True)
    sha = subprocess.run(git + ["rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    for _ in range(3):
        if subprocess.run(git + ["pull", "--rebase", "--autostash", "-q"]).returncode == 0 and subprocess.run(git + ["push", "-q"]).returncode == 0:
            break
    sha = subprocess.run(git + ["rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    urls = [f"https://raw.githubusercontent.com/{repo}/{sha}/carousel/{stem}/{f.name}" for f in files]
    d = Path(qdir) / stem; d.mkdir(parents=True, exist_ok=True)
    post = {"type": "carousel", "images": urls, "caption": caption(s), "source": Path(sp).name, "palette": spec["palette"]}
    (d / "post.json").write_text(json.dumps(post, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"karusel tayyor: {stem} — {len(urls)} sahifa, palitra {spec['palette']}")
    return d


if __name__ == "__main__":
    s = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    if len(sys.argv) > 3:
        s["palette"] = sys.argv[3]
    spec, files = render(s, Path(sys.argv[2]))
    print(spec["palette"], [str(f) for f in files])
