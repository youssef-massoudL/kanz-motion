"""The paper kit's card (engine/card.py): every series has a look and a blank starter, and the build stops on what is not ready."""
import json
import re
import subprocess
from types import SimpleNamespace as NS

import pytest

import card

STARTERS = card.ROOT / "library/starters"


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setattr(card, "PROJ", tmp_path)
    monkeypatch.setattr(card.subprocess, "run", lambda cmd, **k: subprocess.CompletedProcess(cmd, 0))
    return tmp_path


def args(**k):
    return NS(**{"slug": "v", "src": "_none", "name": "A name", "app": None, "type": "motion", "theme": "light", "series": "story", "recipe": "", "audience": "", **k})


def test_every_series_has_a_look():
    d = json.loads((card.ROOT / "library/series.json").read_text(encoding="utf8"))
    assert d["order"] == list(d["series"])
    for k, s in d["series"].items():
        assert {"name", "tag", "types", "title", "accent", "ink", "sounds"} <= set(s), k
        for f, at, gain in s["sounds"]:
            assert (card.ROOT / f"library/sfx/{f}.wav").is_file(), f"{k}: {f}"


@pytest.mark.parametrize("series", [k for k, s in card.SERIES.items() if "motion" in s["types"]])
def test_a_video_without_his_face_starts_from_blank(root, series):
    card.new(args(series=series, app="rec.mp4" if series == "radar" else None))
    scene = (root / "v/scene.js").read_text(encoding="utf8")
    assert "__" not in scene and "K.finish()" in scene and "A name" in scene
    assert "window.DURATION=10" in (root / "v/build/timing.js").read_text(encoding="utf8")
    assert card.load("v")["series"] == series


def test_a_reel_with_his_face_counts_its_frames(root):
    (root / "shot/assets/face").mkdir(parents=True)
    for i in range(3):
        (root / f"shot/assets/face/{i:06d}.jpg").write_bytes(b"x")
    (root / "shot/assets/face-points.json").write_text("{}", encoding="utf8")
    card.new(args(type="reel-face", series="myth", src="shot"))
    assert "const N = 3," in (root / "v/scene.js").read_text(encoding="utf8")
    assert not (root / "v/build/timing.js").exists()          # his words come from the footage project, never from the starter


@pytest.mark.parametrize("bad, says", [({"type": "reel-face"}, "--from"), ({"series": "radar"}, "--app"), ({"series": "nope"}, "no series")])
def test_new_explains_what_is_missing_and_leaves_nothing_behind(root, bad, says):
    with pytest.raises(SystemExit) as e:
        card.new(args(**bad))
    assert says in str(e.value) and not (root / "v").exists()


def test_starters_use_only_art_that_gets_made():
    src = (card.ROOT / "engine/paper_art.py").read_text(encoding="utf8")
    made = set(re.findall(r'"([a-z][a-z-]+)"', src.split("DEFAULT = [")[1].split("]")[0])) | {"note-usd-flat", "note-egp-flat"}
    for f in STARTERS.glob("*.js"):
        s = f.read_text(encoding="utf8")
        used = set(re.findall(r'P\.img\("([^"]+)"|P\.drop\(\w+, "([^"]+)"|icon: "([^"]+)"', s))
        assert {n for t in used for n in t if n} <= made, f.name


def rep(**k):
    return {"fields": [], "numbers": [], "layout": [["alone", 0, 10]], "moves": [], **k}


def test_blank_title_and_unsourced_number_stop_the_build(root):
    c = {"id": "v", "type": "motion", "series": "story", "facts": [{"id": "f", "source": "s", "date": "d", "status": "checked"}]}
    n = {"text": "5", "at": 1, "said": False, "example": False}
    kinds = lambda r: [x["kind"] for x in card.content_check(c, r)]
    assert kinds(rep(fields=[{"value": "اكتب العنوان\nهنا"}])) == ["fact"]
    assert kinds(rep(fields=[{"value": "الشقة ولا الكاش"}])) == []
    assert kinds(rep(numbers=[{**n, "fact": None}])) == ["fact"]
    assert kinds(rep(numbers=[{**n, "fact": "other"}])) == ["fact"]
    assert kinds(rep(numbers=[{**n, "fact": "f"}])) == []


def test_build_needs_an_approved_storyboard(root):
    card.new(args())
    with pytest.raises(SystemExit) as e:
        card.build(NS(slug="v", test=False))
    assert "no approved storyboard" in str(e.value)


def test_approval_ends_when_the_scene_changes(root):
    card.new(args())
    c = card.load("v")
    c["storyboard"] = {"made": "", "scene": card.scene_hash(c), "approved": None}
    card.save(c)
    card.approve(NS(slug="v"))
    with (root / "v/scene.js").open("a", encoding="utf8") as f:
        f.write("// changed")
    with pytest.raises(SystemExit):
        card.build(NS(slug="v", test=False))
