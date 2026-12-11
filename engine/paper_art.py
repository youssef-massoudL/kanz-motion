"""Art for the paper kit (runtime/kanz-paper.js): paper, torn edges, strips, notes, and library objects re-inked in Kanz purple.

    python engine/paper_art.py               base set (paper, floor, torn edge, strips, notes, default objects), light + dark
    python engine/paper_art.py oil-barrel     add one or more objects from library/objects by name
    python engine/paper_art.py --series       torn tags and title sheets in the series colours (library/series.json)
    python engine/paper_art.py --sheet        contact sheet of every piece on both themes -> library/paper/sheet.jpg

Paper is generated here; objects come only from library/objects with status "approved" in its manifest (OBJ-2).
Writes library/paper/*.png|jpg and library/paper/paper-assets.js (names and sizes, read by the runtime over file://).
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter as gf, gaussian_filter1d as g1

ROOT = Path(__file__).resolve().parent.parent
LIB, OUT = ROOT / "library/objects", ROOT / "library/paper"
DEFAULT = ["gold-bars", "house", "oil-barrel", "egp-coin", "egp-coin-stack", "usd-banknote-stack", "egp-banknote-stack", "wallet-open-cash",
           "wallet-open-empty", "safe", "safe-open", "savings-jar", "savings-jar-half", "savings-jar-empty", "money-bag", "bank", "factory", "hourglass",
           "calendar", "calculator", "bull", "bear", "globe", "tomato", "grocery-basket", "share-certificate", "container-ship",
           "balance-scale", "phone-trading", "salary-envelope", "investment-chart", "stock-exchange",
           "balance-scale-base", "balance-scale-beam", "balance-scale-pan"]
THEMES = {  # shadow, mid, light tones for saturated parts / neutral parts / red (loss)
    "": dict(board="#f5eefb", floor="#dfcdee", pur=("#210a30", "#7d3fb0", "#f7f0fc"), ink=("#170726", "#6a4790", "#f6effb")),
    "-d": dict(board="#1b1224", floor="#301c42", pur=("#2b0f3d", "#8d4bc4", "#f7f0fc"), ink=("#2d1742", "#8a66ae", "#fbf6ff")),
}
VIVID = {"gold-bars", "usd-banknote-stack", "egp-banknote-stack", "egp-coin", "egp-coin-stack", "savings-jar", "savings-jar-half", "tomato", "oil-barrel", "share-certificate"}  # fully purple: the thing the line is about
RED = ("#3a0a08", "#cf4433", "#ffeae5")
rng = np.random.default_rng(11)


def hx(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)


def nz(a):
    a = a - a.mean()
    return a / a.std()


def rgba(rgb, a):
    return Image.fromarray(np.dstack([rgb, a * 255]).clip(0, 255).astype("uint8"), "RGBA")


def duo(L, st):
    a, b, c = (hx(x).astype(L.dtype) for x in st)
    L = np.clip(L, 0, 1)[..., None]
    return np.where(L < .5, a + (b - a) * L * 2, b + (c - b) * (L - .5) * 2)


def paper(w, h, base, fib=900, amp=1.0, crease=True):
    g = 1.6 * nz(gf(rng.normal(size=(h, w)), .7)) + 1.5 * nz(gf(rng.normal(size=(h, w)), 3)) + 1.7 * nz(gf(rng.normal(size=(h, w)), 40))
    t = nz(gf(rng.normal(size=(h, w)), 1.6))
    g += 1.5 * nz(t - np.roll(t, (2, 2), (0, 1)))                       # tooth, lit from the upper left
    f = Image.new("L", (w, h), 128)
    d = ImageDraw.Draw(f)
    for _ in range(fib):
        x, y, a, n = rng.random() * w, rng.random() * h, rng.random() * 6.28, rng.uniform(10, 46)
        c, pts = int(128 + rng.choice([-1, 1]) * rng.uniform(25, 80)), []
        for _k in range(7):
            pts.append((x, y))
            a += rng.normal(0, .35)
            x += np.cos(a) * n / 7
            y += np.sin(a) * n / 7
        d.line(pts, fill=c, width=1)
    g += (np.asarray(f.filter(ImageFilter.GaussianBlur(.6)), float) - 128) / 14
    if crease:
        Y, X = np.mgrid[0:h, 0:w]
        for _ in range(5):
            a = rng.random() * 3.14
            s = (X - rng.random() * w) * np.cos(a) + (Y - rng.random() * h) * np.sin(a) + 6 * np.sin((X + Y) / 170 + rng.random() * 6)
            g += 1.8 * np.exp(-(s / 2.2) ** 2) - 1.8 * np.exp(-((s - 5) / 3.5) ** 2) + 1.2 * np.tanh(s / 60)
    return np.clip(hx(base) + g[..., None] * amp * np.array([1.75, 2.0, 1.55]), 0, 255)


def edge(w, amp):
    return amp * sum(k * nz(g1(rng.normal(size=w), s)) for k, s in ((.55, 60), (.5, 14), (.3, 3), (.12, .8)))


def torn_bottom(src, path, H=120, y0=52, amp=9):                        # a sheet ripped along its lower edge, white fibre core showing
    w = src.shape[1]
    Y = np.arange(H)[:, None]
    e = y0 + edge(w, amp)
    core = e + 13 + np.abs(edge(w, 7))
    face, al = np.clip(e[None] - Y + .5, 0, 1), np.clip(core[None] - Y + .5, 0, 1)
    white = np.clip(250 + 3.5 * nz(gf(rng.normal(size=(H, w)), 1.2))[..., None] + np.array([0, -2, 2]), 0, 255)
    white = white * (.86 + .14 * np.clip((Y - e[None]) / 9, 0, 1))[..., None]
    rgba(src[:H] * face[..., None] + white * (1 - face)[..., None], al).save(path)


def torn_sheet(w, h, path, base="#ffffff", amp=4.0):
    p = paper(w, h, base, int(w * h / 2500), .75, False)
    Y, X = np.mgrid[0:h, 0:w]
    left, right, top, bot = [edge(n, amp) + 16 for n in (h, h, w, w)]
    a = np.clip(np.minimum.reduce([X - left[:, None], w - X - right[:, None], Y - top[None], h - Y - bot[None]]) + .5, 0, 1)
    rgba(p, a).save(path)


def load(name, crop=False):
    im = Image.open(LIB / f"kanz-{name}-v01.png").convert("RGBA")
    if crop:                                                            # only the object and a little air: the empty rest is most of the work
        x0, y0, x1, y1 = im.getchannel("A").getbbox()
        im = im.crop((max(0, x0 - 12), max(0, y0 - 12), min(im.width, x1 + 12), min(im.height, y1 + 12)))
    a = np.asarray(im, np.float32 if crop else float)
    return a, (a[..., :3] @ [.3, .59, .11]) / 255, (a[..., :3].max(-1) - a[..., :3].min(-1)) / (a[..., :3].max(-1) + 1)


def stretch(L, al):                                                     # use the whole tone range, so flat library art keeps its detail
    v = L[al > .5]
    lo, hi = np.percentile(v, 2), np.percentile(v, 98)
    return np.clip((L - lo) / max(hi - lo, .05), 0, 1) * .94 + .04


def save(rgb, a, path, w=640):
    im = rgba(rgb, a)
    im = im.crop(im.getchannel("A").point(lambda v: 255 * (v > 20)).getbbox())
    if im.height > im.width * 1.25:
        w = round(w * im.width * 1.25 / im.height)
    im.resize((w, round(w * im.height / im.width)), Image.LANCZOS).save(path, compress_level=4)


def approved():
    m = json.loads((LIB / "manifest.json").read_text(encoding="utf8"))["objects"]
    return {o["file"][5:-8] for o in m if o["status"] == "approved"}


def obj(name):
    if name not in approved():
        sys.exit(f"{name}: not an approved object in library/objects/manifest.json (OBJ-2)")
    a, L, s = load(name, crop=True)
    al = a[..., 3] / 255
    L = stretch(L, al)
    m = gf((s > .22).astype(a.dtype), 1.2)[..., None]
    for suf, th in THEMES.items():
        body = th["pur"] if name in VIVID else th["ink"]
        band = ("#2c0c40", "#5b1c8c", "#a765d6") if name in VIVID else th["pur"]
        save(duo(L, body) * (1 - m) + duo(L, band) * m, al, OUT / f"{name}{suf}.png")
    save(duo(L, RED), al, OUT / f"{name}-r.png")


def notes():                                                            # single banknotes, rectified then laid at three-quarter view
    az, el = np.radians(-28), np.radians(30)
    R, U = np.array([np.cos(az), np.sin(az)]), np.array([np.sin(el) * -np.sin(az), np.sin(el) * np.cos(az)])
    for cur in ("usd", "egp"):
        a, L, _ = load(f"{cur}-banknote")
        cs, _h = cv2.findContours((a[..., 3] > 128).astype("uint8"), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        hull, e = cv2.convexHull(max(cs, key=cv2.contourArea)), .01
        while True:
            q = cv2.approxPolyDP(hull, e * cv2.arcLength(hull, True), True)
            if len(q) <= 4:
                break
            e += .004
        q = q[:, 0].astype(np.float32)
        s_, dd = q.sum(1), q[:, 0] - q[:, 1]
        q = np.float32([q[s_.argmin()], q[dd.argmax()], q[s_.argmax()], q[dd.argmin()]])
        nw, nh = 1000, 425
        M = cv2.getPerspectiveTransform(q, np.float32([[0, 0], [nw, 0], [nw, nh], [0, nh]]))
        fl = np.clip((cv2.warpPerspective(L.astype("float32"), M, (nw, nh), borderMode=cv2.BORDER_REPLICATE) - .05) * 1.1, 0, 1)
        for suf, PP in (("", THEMES[""]["pur"]), ("-r", RED)):
            rgb = duo(fl, PP)
            Image.fromarray(rgb.astype("uint8")).resize((640, 272), Image.LANCZOS).save(OUT / f"note-{cur}-flat{suf}.png", compress_level=4)
            for k, yaw in enumerate((0, 17, -21)):
                y, pts = np.radians(yaw), []
                for x, yy in ((-.5, .2125), (.5, .2125), (.5, -.2125), (-.5, -.2125)):
                    v = np.array([x * np.cos(y) - yy * np.sin(y), x * np.sin(y) + yy * np.cos(y)])
                    pts.append((v @ R, -(v @ U)))
                pts = np.array(pts) * 400
                pts -= pts.min(0) - 8
                (W, H), ss = (pts.max(0) + 8).astype(int), 3
                M = cv2.getPerspectiveTransform(np.float32([[0, 0], [nw, 0], [nw, nh], [0, nh]]), np.float32(pts * ss))
                im = cv2.warpPerspective(np.dstack([rgb, np.full((nh, nw), 255.)]).astype("float32"), M, (W * ss, (H + 6) * ss), flags=cv2.INTER_AREA)
                top = Image.fromarray(im.clip(0, 255).astype("uint8"), "RGBA")
                rim, base = Image.new("RGBA", top.size, (*[int(v) for v in hx(PP[0])], 255)), Image.new("RGBA", top.size, (0, 0, 0, 0))
                for dy in range(0, 4 * ss):
                    base.paste(rim, (0, dy), top.getchannel("A"))
                base.alpha_composite(top)
                base.resize((W, H + 6), Image.LANCZOS).save(OUT / f"note-{cur}{k}{suf}.png", compress_level=4)


def base():
    for suf, th in THEMES.items():
        amp = .62 if not suf else .5
        Image.fromarray(paper(1080, 1920, th["board"], 1500, amp).astype("uint8")).save(OUT / f"board{suf}.jpg", quality=92)
        fl = paper(1080, 1000, th["floor"], 700, amp, False)
        Image.fromarray(fl.astype("uint8")).save(OUT / f"floor{suf}.jpg", quality=92)
        torn_bottom(fl[60:], OUT / f"torn{suf}.png")
    for name, col in (("strip", "#ffffff"), ("strip-p", "#6a25a0"), ("strip-r", "#d8402f")):
        torn_sheet(940, 170, OUT / f"{name}-long.png", col, 4.5)
        torn_sheet(430, 120, OUT / f"{name}.png", col, 3.2)
    notes()
    # chip-34.png and chip-top.png (3D chips, engine-owned) are the only two pieces kept in the repo: nothing here can draw them again


def series():
    """Torn tags and title sheets in the series colours. Own random stream, so the base set stays byte for byte the same."""
    global rng
    old, rng = rng, np.random.default_rng(23)
    for n, c in (("purple", "#6a25a0"), ("red", "#c9301c"), ("blue", "#1f4b8f"), ("green", "#0f6a51"), ("ink", "#1c0b29"), ("lav", "#d5adef"), ("yellow", "#f4c542")):
        torn_sheet(460, 124, OUT / f"tag-{n}.png", c, 3.2)
    for k, h in ((1, 230), (2, 400), (3, 560)):                          # one sheet per number of title lines, so the torn edge is never stretched
        for n, c in (("white", "#ffffff"), ("red", "#c9301c")):
            torn_sheet(1010, h, OUT / f"sheet{k}-{n}.png", c, 4.5)
    for d in ("", "-d"):                                                 # the cover's torn edge: board paper below, his face above
        t, b = Image.open(OUT / f"torn{d}.png").convert("RGBA"), Image.open(OUT / f"board{d}.jpg").convert("RGB")
        a, p = np.asarray(t).astype(float), np.asarray(b.crop((0, 0, 1080, 120))).astype(float)[::-1]
        solid = a[:, :, 3] > 128
        edge = solid.shape[0] - np.argmax(solid[::-1], axis=0)                        # last solid row of each column
        rim = np.clip((np.arange(120)[:, None] - (edge[None, :] - 15)) / 4, 0, 1)[:, :, None] * solid[:, :, None]
        out = np.dstack([p * (1 - rim) + a[:, :, :3] * rim, a[:, :, 3]])
        Image.fromarray(out.clip(0, 255).astype("uint8")).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(OUT / f"torn-cover{d}.png")
    rng = old


def everything():
    """The whole set, on every core: the objects in helpers, paper and torn edges here (one random stream, so the order matters)."""
    n = max(1, min(10, (os.cpu_count() or 2) - 1, len(DEFAULT)))
    with ProcessPoolExecutor(n) as ex:
        jobs = [ex.submit(obj, x) for x in DEFAULT]
        base()
        series()
        for j in jobs:
            j.result()
    index()


def index():
    d = {}
    for p in sorted(OUT.glob("*.png")):
        with Image.open(p) as im:
            d[p.stem] = im.size
    (OUT / "paper-assets.js").write_text("window.KPAPER_ASSETS=" + json.dumps(d) + ";\n", encoding="utf8")
    return d


def sheet():
    d = index()
    names = [n for n in d if not n.endswith(("-d", "-r")) and not n.startswith(("torn", "strip", "tag-", "sheet"))]
    c, W, H = 8, 200, 190
    r = -(-len(names) // c)
    S = Image.new("RGB", (c * W, r * H * 2))
    for k, (suf, bg) in enumerate((("", "#f5eefb"), ("-d", "#1b1224"))):
        S.paste(bg, (0, k * r * H, c * W, (k + 1) * r * H))
        for i, n in enumerate(names):
            im = Image.open(OUT / f"{n + suf if n + suf in d else n}.png").convert("RGBA")
            im.thumbnail((W - 24, H - 34))
            S.paste(im, (i % c * W + (W - im.width) // 2, k * r * H + i // c * H + 4), im)
            ImageDraw.Draw(S).text((i % c * W + 6, k * r * H + i // c * H + H - 16), n, fill="#a35cd6")
    S.save(OUT / "sheet.jpg", quality=88)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    args = sys.argv[1:]
    if "--sheet" in args:
        sheet()
    elif "--series" in args:
        series()
        index()
    elif args:
        [obj(n) for n in args]
        index()
    else:
        everything()
    print("library/paper:", len(list(OUT.glob("*.png"))), "png,", round(sum(p.stat().st_size for p in OUT.iterdir()) / 1e6, 1), "MB")
