"""Exact eyes, mouth and chin of the speaker: python engine/face_points.py <project>   (paper kit only; Youssef, 11 Dec 2026)

engine/faces.py gives one loose box from his forehead to his collar, so titles and subtitles ended up low, under the platform's buttons. This reads the
same frames with a small face model already in the repo (engine/models/face_yunet.onnx, OpenCV zoo, MIT) and writes assets/face-points.json:
  every 6th frame [x0, eyes y, x1, mouth y, chin y, brow y] in 1080x1920 pixels, or null. engine/card.py runs it once and hands it to runtime/kanz-paper.js.
"""
import json
import sys
from pathlib import Path

EVERY = 6


def read(files):
    """[x0, eyes y, x1, mouth y, chin y, brow y] for each 1080x1920 frame, or None."""
    import cv2
    import numpy as np
    d = cv2.FaceDetectorYN.create("onnx", np.fromfile(str(Path(__file__).parent / "models/face_yunet.onnx"), np.uint8), np.empty(0, np.uint8), (360, 640), 0.6)   # from memory: OpenCV cannot open a path with Arabic letters
    pts = []
    for f in files:
        _, r = d.detect(cv2.resize(cv2.imdecode(np.fromfile(str(f), np.uint8), 1), (360, 640)))
        if r is None:
            pts.append(None)
            continue
        v = max(r, key=lambda z: z[2] * z[3]) * 3.0
        eye = min(v[5], v[7])
        pts.append([float(x) for x in (v[0], eye, v[0] + v[2], max(v[11], v[13]), v[1] + v[3], eye - 0.13 * v[3])])
    return pts


def make(proj):
    import numpy as np
    files = sorted((Path(proj) / "assets/face").glob("*.jpg"))
    if not files:
        return None
    pts = read(files[::EVERY])
    ok = [p for p in pts if p]
    if ok:                                                                   # a hand or a poster: far from where his eyes usually are
        m, h = np.median([p[1] for p in ok]), np.median([p[4] - p[1] for p in ok])
        pts = [p if p and abs(p[1] - m) < 0.7 * h and 0.55 * h < p[4] - p[1] < 1.6 * h else None for p in pts]
    out = {"every": EVERY, "fps": 24, "points": [p and [int(round(float(x))) for x in p] for p in pts]}
    (Path(proj) / "assets/face-points.json").write_text(json.dumps(out, separators=(",", ":")), encoding="utf8")
    return out


if __name__ == "__main__":
    o = make(sys.argv[1])
    print("no face frames" if not o else f"{sum(p is not None for p in o['points'])} of {len(o['points'])} samples have his face")
