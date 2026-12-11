"""The news video of engine/post.py (docs/POSTS.md): the six scenes of post.json, filmed by engine/render.py. No voice; the sounds come from library/sfx."""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX = """<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8"><title>{name}</title>
<link rel="stylesheet" href="{root}runtime/kanz.css"><link rel="stylesheet" href="{root}runtime/kanz-post.css"></head>
<body><div id="stage"><div id="world"></div><div id="s"></div><div id="captions" style="display:none"></div><div id="overlay"></div></div>
<script src="{root}node_modules/gsap/dist/gsap.min.js"></script><script>window.DURATION={secs};window.TOKENS=[];window.CAPTIONS=[];</script>
<script src="{root}runtime/kanz.js"></script><script src="post.js"></script><script src="{root}runtime/kanz-post.js"></script><script src="{root}runtime/kanz-post-video.js"></script>
<script>KP.video();</script></body></html>
"""


def make(c, d, folder):
    """projects/<slug>/build becomes a small video project of its own, so the render is the one every video uses."""
    secs = sum(float(p.get("secs") or 5) for p in c["pages"])
    b = d / "build"
    (b / "index.html").write_text(INDEX.format(name=c["name"].replace("<", "&lt;"), secs=secs, root=ROOT.as_uri() + "/"), encoding="utf8")
    (b / "audio").mkdir(exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", str(secs), str(b / "audio/voice.wav")], check=True)
    subprocess.run([sys.executable, str(ROOT / "engine/render.py"), str(b), "--name", c["id"]], check=True)
    return Path(shutil.move(b / "out" / f"{c['id']}.mp4", folder / f"{c['id']}.mp4"))
