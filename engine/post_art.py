"""The pictures inside image posts and news (docs/POSTS.md): big objects, flat banknotes and newspaper photos -> library/paper/post/.

engine/post.py calls this by itself, only for what a post uses. It never writes the paper art of the videos (library/paper/*.png),
so the nine video series look the same with or without it.
"""
import cv2
import numpy as np
from PIL import Image, ImageFilter, ImageOps

import paper_art as pa

OUT = pa.OUT / "post"
PUR, INK = pa.THEMES[""]["pur"], pa.THEMES[""]["ink"]
GREY, BAND, RED = ("#17121c", "#6f6873", "#f6f2ea"), ("#17121c", "#54188a", "#b98fd8"), ("#3a0a08", "#b52f20", "#ffd5cb")
VIVID = pa.VIVID | {"egp-banknote", "share-certificate-stack", "money-bag"}     # fully purple on lilac paper
W = 1100


def ink(name, news=False):
    """One approved object: purple ink on lilac paper, or grey with a purple band for the newspaper."""
    out = OUT / f"{name}{'-n' if news else ''}.png"
    if out.is_file():
        return out
    if name not in pa.approved():
        raise ValueError(f"{name}: not an approved object in library/objects/manifest.json (OBJ-2)")
    a, L, s = pa.load(name, crop=True)
    c = a[..., :3]
    body, band = (GREY, BAND) if news else (PUR, PUR) if name in VIVID else (INK, ("#2c0c40", "#5b1c8c", "#a765d6"))
    blue = ((c[..., 2] > c[..., 1] * 1.12) & (s > .2)).astype("uint8") * 255
    m = np.asarray(Image.fromarray(blue).filter(ImageFilter.GaussianBlur(1.2)), float)[..., None] / 255
    rgb = pa.duo((L - .03) * 1.08, body) * (1 - m) + pa.duo(L, band) * m
    im = Image.fromarray(np.dstack([rgb, a[..., 3]]).clip(0, 255).astype("uint8"), "RGBA")
    im = im.crop(im.getchannel("A").point(lambda v: 255 * (v > 20)).getbbox())
    w = round(W * min(1, im.width / im.height))
    OUT.mkdir(parents=True, exist_ok=True)
    im.resize((w, round(w * im.height / im.width)), Image.LANCZOS).save(out, compress_level=4)
    return out


def note(cur, red=False):
    """A banknote lying flat, big enough to fill a picture."""
    out = OUT / f"note-{cur}{'-r' if red else ''}.png"
    if out.is_file():
        return out
    a, L, _ = pa.load(f"{cur}-banknote")
    cs, _h = cv2.findContours((a[..., 3] > 128).astype("uint8"), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    hull, e = cv2.convexHull(max(cs, key=cv2.contourArea)), .01
    q = cv2.approxPolyDP(hull, e * cv2.arcLength(hull, True), True)
    while len(q) > 4:
        e += .004
        q = cv2.approxPolyDP(hull, e * cv2.arcLength(hull, True), True)
    q = q[:, 0].astype(np.float32)
    s, d = q.sum(1), q[:, 0] - q[:, 1]
    q = np.float32([q[s.argmin()], q[d.argmax()], q[s.argmax()], q[d.argmin()]])
    w, h = 1600, 680
    M = cv2.getPerspectiveTransform(q, np.float32([[0, 0], [w, 0], [w, h], [0, h]]))
    flat = np.clip((cv2.warpPerspective(L.astype("float32"), M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE) - .05) * 1.1, 0, 1)
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray(pa.duo(flat, pa.RED if red else PUR).clip(0, 255).astype("uint8")).save(out, compress_level=4)
    return out


def photo(src, out, box=None, gamma=.78):
    """Any photo in newspaper grey. box = [left, top, right, bottom] as parts of the photo (0 to 1), to keep only some of it."""
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im)
        if box:
            im = im.crop([round(b * s) for b, s in zip(box, (im.width, im.height) * 2)])
        im = ImageOps.autocontrast(im.convert("L"), cutoff=1).point(lambda v: round(255 * (v / 255) ** gamma))
        im.thumbnail((2400, 2400), Image.LANCZOS)
        out.parent.mkdir(parents=True, exist_ok=True)
        im.save(out, quality=93)
        return im.size
