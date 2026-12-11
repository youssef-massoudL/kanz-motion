"""The paper look inside the old way of working: make.py --style, style, silent."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "engine"))
import captions  # noqa: E402
import card  # noqa: E402
import make  # noqa: E402
import shipcheck  # noqa: E402


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setattr(card, "PROJ", tmp_path)
    monkeypatch.setattr(card, "art", lambda: None)
    return tmp_path


def look(d):
    c = json.loads((d / "video.json").read_text(encoding="utf8"))
    return c["series"], c["theme"], c["type"]


def test_a_new_project_starts_in_the_paper_look(root):
    make.scaffold(root / "v", "story", "dark")
    assert look(root / "v") == ("story", "dark", "motion")
    assert "K.paper(" in (root / "v/scene.js").read_text(encoding="utf8") and "kanz-paper.js" in (root / "v/index.html").read_text(encoding="utf8")
    assert '"series": "story"' in (root / "v/build/card.js").read_text(encoding="utf8")


def test_the_old_look_is_still_there(root):
    make.scaffold(root / "v", "old")
    assert not (root / "v/video.json").exists()
    assert (root / "v/scene.js").read_bytes() == (ROOT / "projects/_template/scene.js").read_bytes()


def test_an_unknown_style_leaves_nothing_behind(root):
    with pytest.raises(SystemExit, match="no style «nope»"):
        make.scaffold(root / "v", "nope")
    assert not (root / "v").exists()


def test_changing_the_style_keeps_the_scene(root):
    make.scaffold(root / "v", "story")
    (root / "v/scene.js").write_text("const P = K.paper({}); P.title(['x'])", encoding="utf8")
    card.dress(root / "v", "myth", "dark")
    assert look(root / "v")[:2] == ("myth", "dark") and "P.title(['x'])" in (root / "v/scene.js").read_text(encoding="utf8")


def test_an_old_look_scene_is_kept_beside_the_new_one(root):
    make.scaffold(root / "v", "old")
    (root / "v/scene.js").write_text("K.look(); // mine", encoding="utf8")
    card.dress(root / "v", "word")
    assert "mine" in (root / "v/scene-old.js").read_text(encoding="utf8") and "K.paper(" in (root / "v/scene.js").read_text(encoding="utf8")


def silent(root, text):
    d = root / "s"
    d.mkdir(exist_ok=True)
    (d / "silent.json").write_text('{"start": 2}')
    (d / "script.md").write_text(f"# t\n<!-- captions:start -->\n{text}\n<!-- captions:end -->\n", encoding="utf8")
    captions.silent(d)
    s = (d / "build/timing.js").read_text(encoding="utf8")
    return json.loads(s.split("CAPTIONS=")[1].split(";\n")[0]), float(s.split("DURATION=")[1].split(";")[0])


def test_no_voice_one_line_is_one_subtitle(root):
    caps, end = silent(root, "[2.5] معاك *1,000 جنيه* بس\n\nواستلفت")
    assert [(c["start"], c["end"]) for c in caps] == [(2, 4.5), (4.5, 6.1)] and end == 6.5
    assert [w["key"] for w in caps[0]["words"]] == [False, True, True, False]
    with pytest.raises(SystemExit, match="missing its pair"):
        silent(root, "واحد *اتنين")
    with pytest.raises(SystemExit, match="no text"):
        silent(root, "")


def test_silent_never_replaces_a_real_voice(root, monkeypatch):
    (root / "v/audio").mkdir(parents=True)
    (root / "v/audio/voice.wav").write_bytes(b"his voice")
    monkeypatch.setattr(make, "project_dir", lambda n: root / n)
    monkeypatch.setattr(sys, "argv", ["make.py", "silent", "v"])
    with pytest.raises(SystemExit, match="has a voice already"):
        make.main()
    assert (root / "v/audio/voice.wav").read_bytes() == b"his voice"


def test_the_paper_title_counts_as_the_title(root):
    (root / "scene.js").write_text('P.title(["x"]); K.footage({})', encoding="utf8")
    assert shipcheck.title_problems(root) == []
