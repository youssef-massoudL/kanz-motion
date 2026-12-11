"""Reel cover in the paper style, one look per series (Youssef, 11 Dec 2026). The old style A cover stays in engine/cover.py.

    python engine/paper_cover.py <slug>                                  make the cover from what is saved (or from the video's title)
    python engine/paper_cover.py <slug> --title "line|*strong line*" --theme light|dark --series myth --frame 120 --note "−49٪ من القمة"
    python engine/paper_cover.py <slug> --object house                    no face: a real object from library/paper instead
    python engine/paper_cover.py <slug> --frames                          only find the best frames of his face to choose from

The line with a *star* goes on the torn strip in the series colour (no star: the last line); !a whole line! gets a red strip, for a loss. Saved in projects/<slug>/cover-paper.json.
Writes out/cover-paper.png (1080x1920, the file to upload), out/cover-paper-review.jpg (crop lines, and the 3:4 crop the profile grid shows) and
out/cover-frames/. Works for any project with assets/face, also the ones made before this kit. Title sizes itself and stays inside the 3:4 crop.
"""
import argparse
import html
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
PAPER = ROOT / "library/paper"
SERIES = json.loads((ROOT / "library/series.json").read_text(encoding="utf8"))["series"]
SAFE = (40, 262, 1040, 1658)                    # the 3:4 grid crop (y 240-1680) with a small margin
KEYS = ("title", "theme", "series", "frame", "note", "object")


def read(p, d=None):
    return json.loads(p.read_text(encoding="utf8")) if p.exists() else d


def boxes(proj):
    f = (read(proj / "assets/faces.json", {}) or {}).get("face") or {}
    return f.get("boxes") or [], f.get("typical")


def best_frames(proj, n=6):
    """The sharpest frames where he looks at the camera most (eyes-mouth box wide for its height), spread over the video."""
    files = sorted((proj / "assets/face").glob("*.jpg"))
    b, typ = boxes(proj)
    out = []
    for i in range(2, len(files), max(3, len(files) // 110)):
        bx = (b[i] if i < len(b) else None) or typ or [300, 500, 800, 1100]
        g = np.asarray(Image.open(files[i]).convert("L").crop([int(v) for v in bx]).resize((200, 200)), float)
        sharp = np.abs(4 * g[1:-1, 1:-1] - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]).mean()
        out.append((i + 1, sharp, (bx[2] - bx[0]) / max(1, bx[3] - bx[1])))
    if not out:
        return []
    s, r = np.array([o[1] for o in out]), np.array([o[2] for o in out])
    score = (s - s.mean()) / (s.std() + 1e-6) + 0.8 * (r - r.mean()) / (r.std() + 1e-6)
    pick = []
    for k in np.argsort(-score):
        if all(abs(out[k][0] - p) > len(files) / 14 for p in pick):
            pick.append(out[k][0])
        if len(pick) == n:
            break
    d = proj / "out/cover-frames"
    d.mkdir(parents=True, exist_ok=True)
    for f in d.glob("*.jpg"):
        f.unlink()
    for f in pick:
        Image.open(files[f - 1]).resize((270, 480)).save(d / f"{f:06d}.jpg", quality=86)
    return [int(f) for f in pick]


def title_of(proj, card):
    """The video's own title: what was typed on the card, else the first P.title in its scene."""
    t = (card.get("edit") or {}).get("title")
    if t:
        return t.split("\n")
    src = (proj / "scene.js").read_text(encoding="utf8") if (proj / "scene.js").exists() else ""
    m = re.search(r"P\.title\(\[(.*?)\]", src, re.S)
    return re.findall(r'"((?:[^"\\]|\\.)*)"', m[1]) if m else []


def object_of(proj):
    src = (proj / "scene.js").read_text(encoding="utf8") if (proj / "scene.js").exists() else ""
    for n in re.findall(r'P\.(?:img|drop)\((?:\w+, )?"([a-z0-9-]+)"', src):
        if not n.startswith("note-") and (PAPER / f"{n}.png").exists():
            return n
    return ""


def words(l, strong):
    l = html.escape(l)
    l = re.sub(r"!(.+?)!", r'<b class="loss">\1</b>', l)
    l = re.sub(r"[−+-]\d[\d.,]*٪?", lambda m: f'<bdi dir="ltr">{m[0]}</bdi>', l)          # a sign stays in front of its number
    return re.sub(r"\*(.+?)\*", r"\1" if strong else r'<b class="ac">\1</b>', l).replace("٪", '<i class="pct">٪</i>')


CSS = """
*{margin:0;padding:0;box-sizing:border-box}body{width:1080px;height:1920px;overflow:hidden}
#c{position:relative;width:1080px;height:1920px;overflow:hidden;direction:rtl;font-family:var(--body);background:center/cover}
#c>*{position:absolute}.face{left:0;top:0;width:1080px;overflow:hidden}.face img{position:absolute;transform-origin:0 0}
.torn{left:0;width:1080px;height:120px;background:center/100% 100% no-repeat;z-index:2;filter:drop-shadow(0 -5px 0 rgba(28,11,41,.55))}.band{left:0;width:1080px;bottom:0;background:top center/1080px auto}
.tag{right:52px;display:flex;align-items:center;justify-content:center;white-space:nowrap;background:center/100% 100% no-repeat;transform:rotate(2.5deg);font-weight:500;filter:drop-shadow(6px 9px 0 rgba(28,11,41,.9));z-index:4}
.note{left:56px;display:flex;align-items:center;justify-content:center;white-space:nowrap;background:center/100% 100% no-repeat;transform:rotate(-3deg);font-weight:500;color:#1c0b29;filter:drop-shadow(6px 9px 0 rgba(28,11,41,.9));z-index:4}
.t{left:0;width:1080px;z-index:3;text-align:center;font-family:var(--head);font-weight:700}
.l{position:absolute;left:50%;transform:translateX(-50%);white-space:pre;display:flex;align-items:center;justify-content:center}
.l b,.l i{font-weight:700;font-style:normal;white-space:pre}.pct{font-family:var(--body);font-size:.82em}
.l.on{background:center/100% 100% no-repeat;filter:drop-shadow(8px 12px 0 rgba(28,11,41,.9))}.l.on span{transform:rotate(-1.5deg)}
.obj{filter:drop-shadow(10px 10px 0 rgba(28,11,41,.9))}.floor{left:0;width:1080px;height:5px}
.card{left:70px;width:940px;z-index:2;filter:drop-shadow(10px 14px 0 rgba(28,11,41,.9))}
"""


def page_html(proj, c, look):
    dark, face = c["theme"] == "dark", (proj / "assets/face").is_dir() and any((proj / "assets/face").glob("*.jpg")) and not c.get("object")
    u = lambda n: (PAPER / n).as_uri()
    ink, ac, strip = "#ffffff" if dark else "#1c0b29", look["accent"], look.get("strip") or "purple"
    if dark and ac in ("#6a25a0", "#1f4b8f", "#0f6a51", "#c9301c", "#8a6200"):
        ac = {"#6a25a0": "#d5adef", "#1f4b8f": "#9cc0ff", "#0f6a51": "#8fe0c4", "#c9301c": "#ff8a78", "#8a6200": "#ffd95e"}[ac]
    if look.get("page") and not face:
        return page_cover(proj, c, look, dark, u)
    board = u("board-d.jpg" if dark else "board.jpg")
    L = c["title"]
    on = next((i for i, l in enumerate(L) if "*" in l or re.fullmatch(r"!.+!", l)), len(L) - 1)
    hot = "red" if re.fullmatch(r"!.+!", L[on]) else strip                # !a whole line! = a red strip, for a loss
    top = {1: 1180, 2: 1130, 3: 1060}[len(L)]
    H = [f'<link rel="stylesheet" href="{(ROOT / "runtime/kanz.css").as_uri()}"><style>{CSS}</style>',
         f'<div id="c" style="background-image:url({board});color:{ink};--ac:{ac}">']
    if face:
        n = int(c["frame"])
        b, typ = boxes(proj)
        x0, y0, x1, y1 = (b[n - 1] if n - 1 < len(b) else None) or typ or [300, 520, 800, 1100]
        w, h = Image.open(proj / f"assets/face/{n:06d}.jpg").size
        k = 1080 / w
        z = max(1.0, min(1.35, 520 / max(1, y1 - y0)))                       # bigger only when he sits far from the camera
        lo = min(0, top + 70 - 1920 * z)
        ty = max(lo, min(0, (top - 110) - y1 * z))                            # his mouth ends a little above the torn edge
        ty = min(0, max(ty, 300 - y0 * z))                                    # and his eyes stay inside the profile crop
        tx = max(1080 - 1080 * z, min(0, 540 - (x0 + x1) / 2 * z))
        H.append(f'<div class="face" style="height:{top + 70}px"><img src="{(proj / f"assets/face/{n:06d}.jpg").as_uri()}" style="width:{w * k * z}px;left:{tx}px;top:{ty}px"></div>')
        H.append(f'<div class="band" style="top:{top + 78}px;background-image:url({board});background-position:0 -120px"></div><div class="torn" style="top:{top - 40}px;background-image:url({u("torn-cover-d.png" if dark else "torn-cover.png")})"></div>')
    elif c.get("object"):
        n = c["object"] + ("-d" if dark and (PAPER / f'{c["object"]}-d.png').exists() else "")
        iw, ih = Image.open(PAPER / f"{n}.png").size
        s = min(800 / iw, (top - 60 - 400) / ih)
        H.append(f'<div class="floor" style="top:{top - 20}px;background:{ink}"></div><div class="band" style="top:{top - 15}px;background-image:url({u("floor-d.jpg" if dark else "floor.jpg")})"></div>')
        H.append(f'<img class="obj" src="{u(n + ".png")}" style="width:{iw * s}px;left:{540 - iw * s / 2}px;top:{top - 22 - ih * s}px">')
    if look.get("tag"):
        col = "#1c0b29" if strip in ("lav", "yellow") else "#fff"
        H.append(f'<div class="tag" id="tag" style="top:{top - 96 if face else 276}px;width:500px;height:132px;font-size:54px;color:{col};padding-bottom:10px;background-image:url({u(f"tag-{strip}.png")})">{look["tag"]}</div>')
    if c.get("note"):
        H.append(f'<div class="note" id="note" style="top:{top - 92}px;font-size:56px;padding:22px 46px 26px;background-image:url({u("strip.png")})"><span>{words(c["note"], False)}</span></div>')
    H.append(f'<div class="t" id="t" style="top:{top + 60}px">' + "".join(
        f'<div class="l{" on" if i == on else ""}" style="{f"background-image:url({u(f"tag-{hot}.png")});color:{"#1c0b29" if hot in ("lav", "yellow") else "#fff"}" if i == on else ""}"><span>{words(l, i == on)}</span></div>'
        for i, l in enumerate(L)) + "</div></div>")
    H.append(f"<style>.ac{{color:{ac}}}.loss{{color:{'#ff6f5e' if dark else '#d8402f'}}}.on .loss{{color:inherit}}</style>")
    return "<!doctype html><html lang=ar dir=rtl><meta charset=utf8>" + "".join(H)


def page_cover(proj, c, look, dark, u):
    """Radar how-to: the title over the real app in a phone. Dictionary: the word on a white page with a black edge, an object under it."""
    app, L = look["page"] == "clean", c["title"]
    ink, bg = ("#ffffff" if dark else "#1c0b29"), {True: "#1c0b29" if dark else "#ece4f3", False: "#17121c" if dark else "#fffdf8"}[app]
    H = [f'<link rel="stylesheet" href="{(ROOT / "runtime/kanz.css").as_uri()}"><style>{CSS}.l.on{{background:none!important;filter:none;color:inherit!important}}.l.on span{{transform:none}}.ac{{color:{"#d5adef" if dark else look["accent"]}}}.loss{{color:#d8402f}}</style>',
         f'<div id="c" class="plain" style="background:{bg};color:{ink}">']
    H.append(f'<div class="tag" id="tag" style="top:262px;{"right:290px" if app else "right:72px"};width:500px;height:132px;font-size:54px;color:{"#1c0b29" if look["strip"] == "lav" else "#fff"};padding-bottom:10px;background-image:url({u(f"tag-{look['strip']}.png")})">{look["tag"]}</div>')
    if app:
        fr = proj / f"assets/app/{int(c.get('frame') or 1):06d}.jpg"
        if fr.is_file():
            H.append(f'<div style="left:196px;top:800px;width:688px;height:1460px;background:#0d0913;border-radius:74px;box-shadow:0 0 0 2px #5b4a69,0 40px 80px rgba(28,11,41,.32)"></div><img src="{fr.as_uri()}" style="left:212px;top:816px;width:656px;border-radius:58px">')
    else:
        H.append(f'<div style="left:0;top:0;width:70px;height:1920px;background:{"#6a25a0" if dark else "#1c0b29"}"></div><div style="right:84px;top:852px;width:800px;border-top:6px solid;padding-top:16px;font-size:60px">{words(c.get("note") or "يعني إيه؟", False)}</div>')
        if c.get("object"):
            iw, ih = Image.open(PAPER / f'{c["object"]}.png').size
            s = min(760 / iw, 600 / ih)
            H.append(f'<img class="obj" src="{u(c["object"] + ".png")}" style="width:{iw * s}px;left:{575 - iw * s / 2}px;top:{1630 - ih * s}px">')
    H.append(f'<div class="t" id="t" style="{"" if app else "left:100px;width:910px"}">' + "".join(f'<div class="l">{"<span>" + re.sub(r"[*](.+?)[*]", r"<b class=ac>" + chr(92) + "1</b>", html.escape(l)) + "</span>"}</div>' for l in L) + "</div></div>")
    return "<!doctype html><html lang=ar dir=rtl><meta charset=utf8>" + "".join(H)


FIT = """async ([top, bottom, max, wide]) => { await document.fonts.ready; await Promise.all([...document.images].map((i) => i.decode().catch(() => 0)));
  const L = [...document.querySelectorAll('.l')], n = L.length; let size = max;
  const one = (d) => { d.style.fontSize = size + 'px'; return d.querySelector('span').offsetWidth; };
  const gap = (d) => d.classList.contains('on') ? 1.72 : 1.22, sum = () => L.reduce((a, d) => a + gap(d) * size, 0);
  while (size > 60 && (Math.max(...L.map((d) => one(d) + (d.classList.contains('on') ? 110 : 0))) > wide || sum() > bottom - top)) size -= 2;
  let y = 0; L.forEach((d) => { const h = gap(d) * size; d.style.height = h + 'px'; d.style.top = y + 'px'; d.style.width = d.classList.contains('on') ? Math.min(1010, one(d) + 150) + 'px' : ''; d.style.lineHeight = h * (d.classList.contains('on') ? .84 : 1) + 'px'; y += h; });
  const t = document.getElementById('t'), free = bottom - top - y; t.style.top = top + Math.max(0, free * .42) + 'px';
  const R = (e) => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom].map(Math.round); };
  return { size, boxes: [...L, ...document.querySelectorAll('.tag,.note')].map(R) }; }"""


def render(proj, c, look):
    import slot
    from playwright.sync_api import sync_playwright
    out = proj / "out"
    out.mkdir(exist_ok=True)
    src = out / "_cover-paper.html"
    src.write_text(page_html(proj, c, look), encoding="utf8")
    top = {1: 1180, 2: 1130, 3: 1060}[len(c["title"])]
    slot.hold("cover")
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--allow-file-access-from-files"])
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        pg.goto(src.as_uri())
        plain = pg.evaluate("!!document.querySelector('.plain')")
        box = ([410, 780] if look.get("page") == "clean" else [400, 835]) if plain else [top + 60, 1645]
        r = pg.evaluate(FIT, [*box, {1: 250, 2: 190, 3: 150}[len(c["title"])], 840 if plain and look.get("page") == "page" else 950])
        pg.screenshot(path=str(out / "cover-paper.png"))
        b.close()
    src.unlink()
    warn = [f"something leaves the profile crop: {x}" for x in r["boxes"] if x[0] < 0 or x[1] < SAFE[1] - 12 or x[2] > 1080 or x[3] > SAFE[3] + 12]
    if r["size"] < 92:
        warn.append("the title is long, so it is small: use fewer words")
    im = Image.open(out / "cover-paper.png").convert("RGB")
    rv = im.copy()
    d = ImageDraw.Draw(rv)
    for y in (240, 1680):
        for x in range(0, 1080, 36):
            d.line([(x, y), (x + 20, y)], fill=(216, 64, 47), width=5)
    sheet = Image.new("RGB", (2200, 1920), (245, 245, 247))
    sheet.paste(rv, (0, 0))
    sheet.paste(im.crop((0, 240, 1080, 1680)), (1120, 240))
    sheet.resize((1100, 960)).save(out / "cover-paper-review.jpg", quality=86)
    return r["size"], warn


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug")
    for k in KEYS:
        ap.add_argument("--" + k)
    ap.add_argument("--frames", action="store_true", help="only find the frames to choose from")
    a = ap.parse_args()
    proj = ROOT / "projects" / Path(a.slug).name
    if not proj.is_dir():
        sys.exit(f"no project {proj.name}")
    card, f = read(proj / "video.json", {}), proj / "cover-paper.json"
    c = read(f, {}) or {}
    for k in KEYS:
        if getattr(a, k) is not None:
            c[k] = [l.strip() for l in re.split(r"[|\n]", a.title) if l.strip()][:3] if k == "title" else getattr(a, k)
    if a.frame:                                                              # a face was chosen, so no object
        c["object"] = "" if a.object is None else c["object"]
    has = (proj / "assets/face").is_dir() and any((proj / "assets/face").glob("*.jpg"))
    if has and (a.frames or not c.get("frames")):
        c["frames"] = best_frames(proj)
    if has and not c.get("frame") and c.get("frames"):
        c["frame"] = c["frames"][0]
    c["theme"] = c.get("theme") or card.get("theme") or "light"
    c["series"] = c.get("series") if c.get("series") is not None else card.get("series") or ""
    if c["series"] and c["series"] not in SERIES:
        sys.exit(f"no series «{c['series']}». Series: {', '.join(SERIES)}")
    app = not has and (proj / "assets/app").is_dir() and SERIES.get(c["series"], {}).get("page") == "clean"
    if not has and not app and not c.get("object"):
        c["object"] = object_of(proj)
    if a.frames:
        f.write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding="utf8")
        return print("frames:", c.get("frames"))
    c["title"] = c.get("title") or title_of(proj, card)[:3]
    if not c["title"]:
        sys.exit('give the title: --title "first line|*strong line*"')
    if c.get("object") and not (PAPER / f"{c['object']}.png").exists():
        sys.exit(f"no object «{c['object']}» in library/paper (see library/paper/sheet.jpg)")
    if not has and not app and not c.get("object"):
        sys.exit("no footage of his face here: give an object, for example --object house")
    size, warn = render(proj, c, SERIES.get(c["series"]) or SERIES["any"])
    c["warn"] = warn
    f.write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding="utf8")
    print("cover:", proj / "out/cover-paper.png", f"(title {size} px)")
    print("\n".join("  " + w for w in warn) or "  nothing to fix")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8")
    main()
