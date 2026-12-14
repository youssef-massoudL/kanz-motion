"""Image posts and news in the paper style: projects/<slug>/post.json is all the words and numbers, nobody edits code (docs/POSTS.md).

    python engine/post.py list                                   the kinds you can make, and the posts on this computer
    python engine/post.py new <slug> --kind number --name "..."  a blank post (library/posts.json)
    python engine/post.py board <slug>                           look at it: every picture in every size, with what to fix -> out/board.jpg
    python engine/post.py approve <slug>                         it is right: allow the build (the user's word, never the agent's)
    python engine/post.py build <slug>                           the final pictures (or the news video) -> out/final/
                                                                 stops without an approval, on a blank text or a number nobody checked (--test skips both)

post.json: "pages" = the pictures; "facts" = one row per number: {"number", "what", "source", "date", "status": "checked"}, or "example": true with «مثال» on
the picture. board adds the rows that are missing. "caption" = the text of the post. Photos go in projects/<slug>/photos/ with a line "from" (who took it).
"""
import argparse
import copy
import datetime as dt
import hashlib
import json
import math
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJ = ROOT / "projects"
HOME = ROOT.as_uri() + "/"
LIB = json.loads((ROOT / "library/posts.json").read_text(encoding="utf8"))
KINDS, PAGES = LIB["kinds"], LIB["pages"]
BLANK = "◻"
SIZES = {"feed": (1080, 1350), "story": (1080, 1920), "wide": (1920, 1080)}
MONTHS = "يناير فبراير مارس أبريل مايو يونيو يوليو أغسطس سبتمبر أكتوبر نوفمبر ديسمبر".split()
NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
MONTH = "|".join(MONTHS + ["ابريل", "اغسطس", "اكتوبر"])
DATES = re.compile(rf"\d{{1,2}}(?:\s*(?:و|لـ|ل|-|–)\s*\d{{1,2}})*\s+(?:{MONTH})|(?<![\d.,])(?:19|20)\d\d(?![\d,٪]|\.\d)")
NAMES = re.compile(r"إس آند بي 500|عيار \d\d|[A-Za-z&]+\s?\d+")                  # numbers that are part of a name
NEVER = re.compile(r"مضمون|TradingView|تريدنج ?فيو", re.I)                        # no promises; no other company's name
HTML = """<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8"><title>{name}</title>
<link rel="stylesheet" href="{root}runtime/kanz.css"><link rel="stylesheet" href="{root}runtime/kanz-post.css"></head>
<body><div id="s"></div><script src="post.js"></script><script src="{root}runtime/kanz-post.js"></script><script src="{root}runtime/kanz-post-video.js"></script></body></html>
"""


def now():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M")


def today():
    d = dt.date.today()
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def load(slug):
    p = PROJ / slug / "post.json"
    if not p.is_file():
        sys.exit(f"no post: {p}")
    try:
        return json.loads(p.read_text(encoding="utf8"))
    except json.JSONDecodeError as e:
        sys.exit(f"{p}: line {e.lineno} is not valid JSON ({e.msg})")


def save(c):
    p = PROJ / c["id"] / "post.json"
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding="utf8")
    tmp.replace(p)


def posts():
    return [json.loads(p.read_text(encoding="utf8")) for p in sorted(PROJ.glob("*/post.json"), key=lambda p: p.stat().st_mtime, reverse=True)]


def blank_page(name, n=1):
    d = {"page": name, **copy.deepcopy(PAGES[name])}
    if "n" in d:
        d["n"] = n
    return d


def walk(x, path=()):
    """Every (key path, value) of a page."""
    if isinstance(x, dict):
        for k, v in x.items():
            yield from walk(v, path + (k,))
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from walk(v, path + (i,))
    else:
        yield path, x


def seen(c):
    """What the approval is for: the words, numbers, sizes and photos. Filling in a source afterwards does not end it."""
    h = hashlib.sha256(json.dumps([c["pages"], c["sizes"], c.get("section"), c["date"], c.get("caption")], ensure_ascii=False, sort_keys=True).encode())
    for d in c["pages"]:
        f = PROJ / c["id"] / str((d.get("photo") or {}).get("src") or "")
        h.update(f.read_bytes() if f.is_file() else b"-")
    return h.hexdigest()[:16]


# ---------- the checks ----------
def nums(t):
    return [float(x.replace(",", "")) for x in NUM.findall(str(t))]


def typed(d):
    """Numbers the picture is drawn from."""
    return [abs(float(v)) for p, v in walk(d) if p[-1] in ("value", "pct", "before", "after", "chance", "count") and isinstance(v, (int, float)) and not isinstance(v, bool)]


def worked_out(d):
    """Numbers the page works out by itself from the typed ones: the cut of a note, a short form, the square of a rate, the ends of a chart."""
    out = []
    if isinstance(d.get("before"), dict):
        out.append(round(abs(d["after"]["value"] / d["before"]["value"] - 1) * 100, d.get("dec", 0)))
    if not isinstance(d.get("before"), (dict, type(None))):
        out += [1, .5, .25, .125]
    for v in typed(d):
        out += [round(v), round(v, 2)] + [round(v / k, n) for low, k, n in ((1e9, 1e9, 1), (1e6, 1e6, 1), (1e4, 1e3, 0)) if v >= low][:1]
    v = (d.get("chart") or {}).get("closes") or []
    if v:
        out += [round(x, 0 if x >= 100 else 2) for x in (max(v), min(v), v[-1])]
    return out


def has(n, L):
    return any(math.isclose(n, x, abs_tol=.0051) for x in L)


def number_check(c, words):
    """words = {page: the text on the picture}. Returns the findings and the numbers that have no row yet."""
    out, lacking = [], []
    rows = [(nums(f.get("number", "")), f) for f in c.get("facts", [])]

    def look(n, text, where, sample):
        hit = [f for L, f in rows if has(n, L)]
        good = [f for f in hit if f.get("example") or (f.get("source") and f.get("date") and f.get("status") == "checked")]
        if not hit:
            lacking.append(text)
        if not good:
            out.append({"kind": "number", "where": where, "text": f"{text}: needs a row in \"facts\" with its source, its date and \"status\": \"checked\""})
        elif not sample and not any(not f.get("example") for f in good):
            out.append({"kind": "number", "where": where, "text": f"{text} is an example: the picture must say «مثال»"})

    for i, d in enumerate(c["pages"]):
        text, where = words.get(i, ""), f"picture {i + 1}"
        sample = "مثال" in text
        own = typed(d)
        for n in dict.fromkeys(own):
            look(n, f"{n:,.10g}", where, sample)
        if (d.get("chart") or {}).get("closes"):
            f = next((f for f in c.get("facts", []) if f.get("id") and f["id"] == d["chart"].get("fact")), None)
            if not f or not (f.get("source") and f.get("date") and f.get("status") == "checked"):
                out.append({"kind": "number", "where": where, "text": "the chart needs a row in \"facts\" with an \"id\", and that id in \"chart\": {\"fact\": ...}"})
        clean = NAMES.sub(" ", DATES.sub(" ", text))
        done = own + worked_out(d)
        for m in dict.fromkeys(NUM.findall(clean)):
            n = float(m.replace(",", ""))
            if not has(n, done):
                look(n, m, where, sample)
    for m in dict.fromkeys(NUM.findall(NAMES.sub(" ", DATES.sub(" ", c.get("caption", ""))))):
        n = float(m.replace(",", ""))
        if not has(n, [x for d in c["pages"] for x in typed(d) + worked_out(d)]):
            look(n, m, "the caption", "مثال" in c["caption"])
    return out, list(dict.fromkeys(lacking))


def word_check(c):
    out = []
    for i, d in enumerate(c["pages"]):
        where = f"picture {i + 1}"
        for p, v in walk(d):
            key = ".".join(map(str, p))
            if isinstance(v, str) and BLANK in v:
                out.append({"kind": "blank", "where": where, "text": f"{key} is still blank"})
            elif isinstance(v, str) and p[0] != "photo":
                if re.search("[٠-٩%]", v):
                    out.append({"kind": "words", "where": where, "text": f"{key}: write 0-9 and ٪"})
                if v.count("*") % 2 or v.count("!") % 2:
                    out.append({"kind": "words", "where": where, "text": f"{key}: a * or ! is missing its pair"})
                if NEVER.search(v):
                    out.append({"kind": "words", "where": where, "text": f"{key}: «{NEVER.search(v)[0]}» is never used"})
        if d["page"] == "number" and d["after"]["value"] >= d["before"]["value"]:
            out.append({"kind": "words", "where": where, "text": "this design cuts a note, so it is only for a fall; for a rise use the kind «comparison»"})
        if isinstance(d.get("photo"), dict) and (d["photo"].get("src") or not (d["page"] == "price" and d.get("object"))):
            src = d["photo"].get("src")
            if not src or not (PROJ / c["id"] / src).is_file():
                out.append({"kind": "blank", "where": where, "text": "the photo is missing: put it in photos/ and write \"src\": \"photos/<file>\""})
            elif not d["photo"].get("from"):
                out.append({"kind": "words", "where": where, "text": "the photo needs \"from\": who took it, and that we may use it"})
    if BLANK in c.get("caption", ""):
        out.append({"kind": "blank", "where": "the caption", "text": "is still blank"})
    if NEVER.search(c.get("caption", "")):
        out.append({"kind": "words", "where": "the caption", "text": f"«{NEVER.search(c['caption'])[0]}» is never used"})
    return out


def layout_check(rep, size, where):
    """Text cut by the edge, text on text, words made very small to fit, and pictures that did not load."""
    W, H = SIZES[size]
    out = [f"picture not found: {b}" for b in rep["broken"]]
    out += [f"«{s['text']}» had to shrink to {s['part']:.0%}: use fewer words" for s in rep["small"]]
    T = rep["texts"]
    for i, x in enumerate(T):
        l, t, r, b = x["b"]
        if l < 34 or r > W - 34 or t < 8 or b > H - 8:
            out.append(f"«{x['s'][:30]}» is cut by the edge or touches it")
        if size == "story" and (t < 240 or b > 1640):
            out.append(f"«{x['s'][:30]}» is under the app's own buttons")
        if x["fs"] < (24 if size != "wide" else 28):
            out.append(f"«{x['s'][:30]}» is too small to read on a phone")
        for y in T[i + 1:]:
            L, t2, R, b2 = y["b"]
            if min(r, R) - max(l, L) > 6 and min(b, b2) - max(t, t2) > 5:
                out.append(f"«{x['s'][:30]}» is on top of «{y['s'][:30]}»")
    return [{"kind": "layout", "where": f"{where}, {size}", "text": t} for t in dict.fromkeys(out)]


# ---------- making the pictures ----------
def need(c):
    """The art this post uses, made once on this computer, and its photos in newspaper grey."""
    import card
    import post_art
    card.art()
    d = PROJ / c["id"]
    pages = copy.deepcopy(c["pages"])
    purple = {"number", "piles", "roads", "lesson-cover", "lesson", "lesson-end", "v-ask", "v-drop"}
    for i, p in enumerate(pages):
        if p["page"] not in PAGES:
            sys.exit(f"picture {i + 1}: no page «{p['page']}». Pages: {', '.join(PAGES)}")
        for path, v in walk(p):
            if path[-1] == "object" and v:
                try:
                    post_art.ink(v, p["page"] not in purple)
                except ValueError as e:
                    sys.exit(f"picture {i + 1}: {e}")
        if p["page"] in ("number", "count", "v-drop"):
            cur = p.get("note") or "egp"
            if cur not in ("egp", "usd"):
                sys.exit(f"picture {i + 1}: note is egp or usd")
            post_art.note(cur)
            post_art.note(cur, True)
        ph = p.get("photo")
        if isinstance(ph, dict):
            src = d / (ph.get("src") or "-")
            if src.is_file():
                key = hashlib.sha256(src.read_bytes() + json.dumps([ph.get("box"), ph.get("light")]).encode()).hexdigest()[:12]
                out = d / "build/photos" / f"{key}.jpg"
                if not out.is_file():
                    post_art.photo(src, out, ph.get("box"), float(ph.get("light") or .78))
                ph["src"] = f"photos/{key}.jpg"
            else:
                ph["src"] = ""
    return pages


def write(c):
    d = PROJ / c["id"] / "build"
    d.mkdir(exist_ok=True)
    pub = {"pages": need(c), "section": c.get("section") or "", "date": c["date"], "art": HOME + "library/paper/", "logo": HOME + "brand/logos/kanz-white.png"}
    (d / "post.js").write_text("window.KPOST=" + json.dumps(pub, ensure_ascii=False) + ";\n", encoding="utf8")
    (d / "post.html").write_text(HTML.format(name=c["name"].replace("<", "&lt;"), root=HOME), encoding="utf8")
    return d / "post.html"


def sizes(c, i):
    """The sizes this picture exists in."""
    page = c["pages"][i]["page"]
    return ["story"] if page.startswith("v-") else [s for s in c["sizes"] if s != "wide" or page in ("number", "piles", "roads", "breaking", "decision", "move", "thing")]


def shoot(c, folder, density):
    """Every picture in every size -> folder. Returns the layout findings and the words on each picture."""
    from playwright.sync_api import sync_playwright
    import slot
    page = write(c)
    folder.mkdir(parents=True, exist_ok=True)
    for p in folder.glob("*.jpg"):
        p.unlink()
    found, words, files = [], {}, []
    slot.hold("post")
    with sync_playwright() as p:
        br = p.chromium.launch(args=["--allow-file-access-from-files"])
        pg = br.new_page(viewport={"width": 1920, "height": 1920}, device_scale_factor=density)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(page.as_uri())
        for i in range(len(c["pages"])):
            for size in sizes(c, i):
                w, h = pg.evaluate("([i, s]) => KP.show(i, s)", [i, size])
                if errs:
                    sys.exit(f"picture {i + 1} ({size}) could not be drawn:\n" + "\n".join(errs))
                rep = pg.evaluate("KP.report()")
                found += layout_check(rep, size, f"picture {i + 1}")
                words[i] = words.get(i, "") + "\n" + rep["words"]
                name = c["id"] + (f"-{i + 1}" if len(c["pages"]) > 1 else "") + ("" if size == "feed" else f"-{size}") + ".jpg"
                pg.screenshot(path=str(folder / name), type="jpeg", quality=93, clip={"x": 0, "y": 0, "width": w, "height": h})
                files.append((folder / name, size))
        br.close()
    return found, words, files


def sheet(files, out):
    from PIL import Image
    W, gap = 380, 16
    ims = [Image.open(f).convert("RGB") for f, _ in files]
    ims = [im.resize((W if s != "wide" else W * 2 + gap, round(im.height * (W if s != "wide" else W * 2 + gap) / im.width)), Image.LANCZOS) for im, (_, s) in zip(ims, files)]
    rows, x = [[]], 0
    for im in ims:
        if x and x + im.width > 4 * (W + gap):
            rows.append([])
            x = 0
        rows[-1].append(im)
        x += im.width + gap
    S = Image.new("RGB", (max(sum(m.width + gap for m in r) for r in rows) + gap, sum(max(m.height for m in r) + gap for r in rows) + gap), "#8f8798")
    y = gap
    for r in rows:
        x = gap
        for m in r:
            S.paste(m, (x, y))
            x += m.width + gap
        y += max(m.height for m in r) + gap
    S.save(out, quality=90)


def new(a):
    if a.kind not in KINDS:
        sys.exit(f"no kind «{a.kind}». Kinds: {', '.join(KINDS)}")
    d, k = PROJ / a.slug, KINDS[a.kind]
    if d.exists():
        sys.exit(f"{d} exists already")
    (d / "photos").mkdir(parents=True)
    n, pages = 0, []
    for name in k["pages"]:
        n += name == "lesson"
        pages.append(blank_page(name, n))
    save({"schema": "kanz-post-1", "id": a.slug, "name": a.name, "kind": a.kind, "made": now(), "date": a.date or today(), "section": k.get("section", ""), "sizes": k["sizes"],
          "pages": pages, "facts": [], "caption": f"{BLANK} أقوى جملة في البوست.\n{BLANK} ليه ده مهم.\n{BLANK} سؤال إجابته كلمة؟\nمحتوى تعليمي، مش توصية."})
    print("new post:", d / "post.json", f"- now write the words and numbers where it says {BLANK} (docs/POSTS.md), then board")


def check(c, folder, density):
    found, words, files = shoot(c, folder, density)
    n, lacking = number_check(c, words)
    return word_check(c) + n + found, lacking, files


def board(a):
    c = load(a.slug)
    d = PROJ / a.slug
    look = seen(c)
    found, lacking, files = check(c, d / "out/board", 1)
    sheet(files, d / "out/board.jpg")
    c = load(a.slug)
    for t in lacking:
        c.setdefault("facts", []).append({"number": t, "what": "", "source": "", "date": "", "status": "to check"})
    b = c.get("board") or {}
    c["board"] = {"made": now(), "seen": look, "approved": b.get("approved") if b.get("seen") == look else None}
    save(c)
    print("look at:", d / "out/board.jpg", f"({len(files)} pictures) at 100 % zoom: that is about phone size (POST-2)")
    print("\n".join(f"  [{f['kind']}] {f['where']}: {f['text']}" for f in found) or "  nothing to fix")
    dates = dict.fromkeys(m for p in c["pages"] for _, v in walk(p) if isinstance(v, str) for m in DATES.findall(v))
    if dates:
        print("  dates on the pictures, read them again:", " · ".join(dates))
    return found


def approve(a):
    c = load(a.slug)
    if (c.get("board") or {}).get("seen") != seen(c):
        sys.exit("the post changed since the last board: run board again first")
    c["board"]["approved"] = now()
    save(c)
    print("approved:", c["name"])


def build(a):
    c = load(a.slug)
    b, d = c.get("board") or {}, PROJ / a.slug
    if not a.test and (b.get("seen") != seen(c) or not b.get("approved")):
        sys.exit("no approval for this version: run board, show it, then approve")
    if not a.test:
        found = word_check(c)
        if found:
            sys.exit("fix first:\n" + "\n".join(f"  {f['where']}: {f['text']}" for f in found))
    work = d / "out" / ("test" if a.test else "final")
    found, _, files = check(c, work, 2)
    if found and not a.test:
        for f, _ in files:
            f.unlink()
        sys.exit("fix first:\n" + "\n".join(f"  [{f['kind']}] {f['where']}: {f['text']}" for f in found))
    if any(p["page"].startswith("v-") for p in c["pages"]):
        import post_video
        files = [(post_video.make(c, d, work), "video")]
    (work / "caption.txt").write_text(c.get("caption", ""), encoding="utf8")
    print("\n".join(str(f) for f, _ in files))


def show(a):
    print("Kinds:")
    for k, v in KINDS.items():
        print(f"  {k:<15} {v['name']}: {v['hint']}  [{', '.join(v['sizes'])}]")
    mine = posts()
    if mine:
        print("Posts on this computer:")
    for c in mine:
        print(f"  {'approved' if (c.get('board') or {}).get('approved') else 'draft':<9} {c['id']:<28} {c['kind']:<15} {c['name']}")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(dest="cmd", required=True)
    n = s.add_parser("new")
    n.add_argument("slug")
    n.add_argument("--kind", required=True, help=", ".join(KINDS))
    n.add_argument("--name", required=True)
    n.add_argument("--date", help="the date on the picture; today when left out")
    for k in ("board", "approve", "build"):
        q = s.add_parser(k)
        q.add_argument("slug")
        if k == "build":
            q.add_argument("--test", action="store_true", help="a trial: skips the approval and the checks, saves to out/test")
    s.add_parser("list")
    a = ap.parse_args()
    {"new": new, "board": board, "approve": approve, "build": build, "list": show}[a.cmd](a)


if __name__ == "__main__":
    main()
