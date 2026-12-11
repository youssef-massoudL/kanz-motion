"""Image posts and news (docs/POSTS.md): every kind starts blank, a blank or an unchecked number stops the build, and the drawings keep to the numbers."""
import argparse
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "engine"))
import paper_art  # noqa: E402
import post  # noqa: E402

A = argparse.Namespace


@pytest.fixture
def proj(tmp_path, monkeypatch):
    monkeypatch.setattr(post, "PROJ", tmp_path)
    return tmp_path


def start(kind, slug="p"):
    post.new(A(slug=slug, kind=kind, name="Test", date="11 ديسمبر 2026"))
    return post.load(slug)


def checked(number, **k):
    return {"number": number, "source": "CBE", "date": "2026-10-29", "status": "checked", **k}


@pytest.mark.parametrize("kind", post.KINDS)
def test_every_kind_starts_and_cannot_be_posted_blank(proj, kind):
    c = start(kind)
    assert len(c["pages"]) == len(post.KINDS[kind]["pages"])
    assert all(p["page"] in post.PAGES for p in c["pages"])
    assert any(f["kind"] == "blank" for f in post.word_check(c))
    with pytest.raises(SystemExit, match="no approval"):
        post.build(A(slug="p", test=False))


def test_starters_use_approved_objects_and_name_no_real_photo():
    ok = paper_art.approved()
    for name, page in post.PAGES.items():
        for path, v in post.walk(page):
            if path[-1] == "object" and v:
                assert v in ok, f"{name}: {v}"
            if path[-1] == "src":
                assert v == "", f"{name} has a photo in the public repo"


def test_the_code_has_every_page_and_wide_size():
    js = (ROOT / "runtime/kanz-post.js").read_text(encoding="utf8") + (ROOT / "runtime/kanz-post-video.js").read_text(encoding="utf8")
    for name in {post.blank_page(p)["page"] for p in post.PAGES}:
        assert f"\n    {name}(d)" in js or f'"{name}"(d)' in js or f'"{name}": (d)' in js, name


def test_numbers_need_a_checked_row(proj):
    c = start("decision")
    c["pages"][0].update(before=19, after=20)
    words = {0: "19٪ 20٪ كل مربع 1٪ اجتماع 17 ديسمبر 2026"}
    found, lacking = post.number_check(c, words)
    assert lacking == ["19", "20"] and len(found) == 2                     # the date and «كل مربع 1٪» need no row
    c["facts"] = [checked("19 , 20")]
    assert post.number_check(c, words) == ([], [])
    c["facts"] = [checked("19 , 20", status="to check")]
    assert len(post.number_check(c, words)[0]) == 2
    c["facts"] = [{**checked("19 , 20"), "source": ""}]
    assert len(post.number_check(c, words)[0]) == 2


def test_an_example_must_say_so(proj):
    c = start("lesson")
    c["pages"], c["facts"], c["caption"] = c["pages"][:1], [{"number": "100", "example": True}], ""
    assert post.number_check(c, {0: "سهم بـ100 جنيه"})[0]
    assert not post.number_check(c, {0: "مثال: سهم بـ100 جنيه"})[0]


def test_the_chart_and_the_caption_are_checked_too(proj):
    c = start("move")
    c["facts"], c["caption"] = [checked("2 , 1.5 , 1")], "نزل 7٪"
    found, lacking = post.number_check(c, {0: "124 112 −2.00٪ −1.50٪ −1.00٪"})
    assert [f["text"][:9] for f in found] == ["the chart", "7: needs "] and lacking == ["7"]
    c["pages"][0]["chart"]["fact"] = "spx"
    c["facts"] += [checked("124", id="spx"), checked("7")]
    assert post.number_check(c, {0: "124 112 −2.00٪"})[0] == []


@pytest.mark.parametrize("text, free", [("اجتماع 17 ديسمبر 2026", True), ("23 لـ 27 نوفمبر", True), ("19 و20 نوفمبر", True), ("مؤشر EGX100", True), ("إس آند بي 500", True),
                                        ("جنيه من 2022", True), ("2,022 جنيه", False), ("سعره 2500", False), ("زاد 3٪", False)])
def test_dates_and_names_are_not_numbers_to_source(text, free):
    assert (not post.NUM.findall(post.NAMES.sub(" ", post.DATES.sub(" ", text)))) == free


def test_words_that_never_go_out(proj):
    c = start("breaking")
    c["pages"][0]["text"] = "مكسب مضمون 5%"
    kinds = " ".join(f["text"] for f in post.word_check(c))
    assert "مضمون" in kinds and "write 0-9 and ٪" in kinds


def test_the_cut_note_is_only_for_a_fall(proj):
    c = start("number")
    assert not any("cuts a note" in f["text"] for f in post.word_check(c))
    c["pages"][0]["after"]["value"] = 200
    assert any("cuts a note" in f["text"] for f in post.word_check(c))


def test_a_photo_needs_its_owner(proj):
    c = start("news")
    assert any("photo is missing" in f["text"] for f in post.word_check(c))
    (proj / "p/photos/a.jpg").write_bytes(b"x")
    c["pages"][0]["photo"]["src"] = "photos/a.jpg"
    assert any("who took it" in f["text"] for f in post.word_check(c))


def test_a_change_ends_the_approval_but_a_source_does_not(proj):
    c = start("breaking")
    c["board"] = {"seen": post.seen(c), "approved": None}
    post.save(c)
    post.approve(A(slug="p"))
    c = post.load("p")
    c["facts"] = [checked("5")]
    assert c["board"]["approved"] and c["board"]["seen"] == post.seen(c)
    c["pages"][0]["text"] = "كلام تاني"
    assert c["board"]["seen"] != post.seen(c)
    post.save(c)
    with pytest.raises(SystemExit, match="changed"):
        post.approve(A(slug="p"))


def test_layout_check_sees_cut_and_covered_text():
    t = lambda s, b, fs=50: {"s": s, "b": b, "fs": fs}
    rep = {"broken": [], "small": [], "texts": [t("a", [60, 100, 500, 160]), t("b", [400, 120, 700, 180]), t("c", [10, 300, 300, 360]), t("d", [60, 500, 300, 520], 18)]}
    text = " | ".join(f["text"] for f in post.layout_check(rep, "feed", "picture 1"))
    assert "«a» is on top of «b»" in text and "«c» is cut" in text and "«d» is too small" in text
    assert "buttons" in " ".join(f["text"] for f in post.layout_check(rep, "story", "picture 1"))


def test_post_art_never_writes_the_art_of_the_videos():
    import post_art
    assert post_art.OUT == paper_art.OUT / "post"
    assert "glob(\"*.png\")" in (ROOT / "engine/paper_art.py").read_text(encoding="utf8")        # the videos' index does not look inside post/


def test_every_page_draws_at_true_scale(proj):
    """One real browser run over every page and size: nothing missing, and the drawings follow the numbers."""
    pytest.importorskip("playwright.sync_api")
    from playwright.sync_api import sync_playwright
    names = [n for n in post.PAGES]
    c = start("number")
    c["pages"], c["sizes"] = [post.blank_page(n) for n in names], ["feed", "story", "wide"]
    c["pages"][names.index("decision")].update(before=3.75, after=4)
    page = post.write(c)
    import slot
    slot.hold("post test")
    with sync_playwright() as p:
        try:
            br = p.chromium.launch(args=["--allow-file-access-from-files"])
        except Exception:
            pytest.skip("no Chromium: python -m playwright install chromium")
        pg = br.new_page(viewport={"width": 1920, "height": 1920})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(page.as_uri())
        for i in range(len(names)):
            for size in post.sizes(c, i):
                assert tuple(pg.evaluate("([i, s]) => KP.show(i, s)", [i, size])) == post.SIZES[size]
                rep = pg.evaluate("KP.report()")
                assert not rep["broken"] and rep["texts"] and not errs, (names[i], size, rep["broken"], errs)
        wide = lambda sel: pg.evaluate("(s) => [...document.querySelectorAll(s)].map(e => [e.offsetWidth, e.offsetHeight])", sel)
        pg.evaluate("(i) => KP.show(i, 'feed')", names.index("decision"))
        squares = wide(".sq i")
        assert len(squares) == 16 and max(w for w, _ in squares) - min(w for w, _ in squares) <= 1       # 4٪ in quarter points
        pg.evaluate("(i) => KP.show(i, 'feed')", names.index("winners"))
        bars = [w for w, _ in wide(".bar")]
        assert bars[0] / bars[1] == pytest.approx(2, rel=.02) and bars[1] / bars[3] == pytest.approx(2, rel=.02)
        pg.evaluate("(i) => KP.show(i, 'feed')", names.index("days"))
        tall = [h for _, h in wide(".bar")]
        assert tall[1] / tall[0] == pytest.approx(1.3, rel=.02)
        br.close()


def test_the_list_is_valid():
    lib = json.loads((ROOT / "library/posts.json").read_text(encoding="utf8"))
    for k, v in lib["kinds"].items():
        assert v["name"] and v["hint"] and set(v["sizes"]) <= set(post.SIZES) and all(p in lib["pages"] for p in v["pages"]), k
