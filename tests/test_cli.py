import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

import codex_assets
import footage


@pytest.mark.parametrize("kind", ["missing", "failed", "exception", "ok"])
def test_assets_status(tmp_path, monkeypatch, capsys, kind):
    spec = tmp_path / "shots.json"
    spec.write_text(json.dumps({"project": "project", "context": "test", "shots": [
        {"name": "one", "modes": ["free"]}, {"name": "two", "modes": ["free"]}]}))
    monkeypatch.setattr(codex_assets, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["assets", str(spec), "--jobs", "1"])
    monkeypatch.setattr(codex_assets, "refs_for", lambda *args: [tmp_path / "missing"] if kind == "missing" else [])
    def run(shot, mode, context, out):
        if kind == "missing":
            pytest.fail("no jobs before reference preflight passes")
        if kind == "exception" and shot["name"] == "one":
            raise OSError("job crashed")
        return shot["name"], mode, "FAILED" if kind == "failed" else "ok", "session", 1
    monkeypatch.setattr(codex_assets, "run", run)
    if kind == "ok":
        codex_assets.main()
        assert "2 succeeded; 0 failed" in capsys.readouterr().out
    else:
        with pytest.raises(SystemExit) as exc:
            codex_assets.main()
        assert exc.value.code == 1
        output = capsys.readouterr().out
        assert "assets:" in output and "failed" in output


def test_assets_subprocess_failure_despite_old_image(tmp_path, monkeypatch):
    monkeypatch.setattr(codex_assets, "GEN", tmp_path / "generated")
    gen = tmp_path / "generated/abc"
    gen.mkdir(parents=True)
    (gen / "old.png").write_bytes(b"old")
    monkeypatch.setattr(codex_assets, "prompt_for", lambda *args: "mock")
    monkeypatch.setattr(codex_assets, "refs_for", lambda *args: [])
    def run(*args, **kwargs):
        kwargs["stdout"].write("session id: abc\n")
        return SimpleNamespace(returncode=1)
    monkeypatch.setattr(codex_assets.subprocess, "run", run)
    result = codex_assets.run({"name": "one"}, "free", "context", tmp_path / "out")
    assert result[2].startswith("FAILED")
    assert not (tmp_path / "out/one.png").exists()


def test_assets_configurable_kanz_root(tmp_path, monkeypatch):
    import importlib
    monkeypatch.setenv("KANZ_REPO", str(tmp_path))
    try:
        importlib.reload(codex_assets)
        assert codex_assets.KANZ == tmp_path
        assert codex_assets.ICON_SHEET.is_relative_to(tmp_path)
    finally:
        monkeypatch.delenv("KANZ_REPO")
        importlib.reload(codex_assets)


def test_footage_rejects_conflicting_options_before_changes(project, monkeypatch):
    face = project / "assets/face"
    face.mkdir(parents=True)
    old = face / "000001.jpg"
    old.write_bytes(b"keep")
    monkeypatch.setattr(sys, "argv", ["footage", str(project), "source", "transcript", "0", "5",
                                    "--video-from", "1", "--tv-until", "2"])
    monkeypatch.setattr(footage.subprocess, "run", lambda *a, **k: pytest.fail("must reject before ffmpeg"))
    with pytest.raises(SystemExit) as exc:
        footage.main()
    assert exc.value.code == 2
    assert old.read_bytes() == b"keep"


BASH = shutil.which("bash")
SCRIPT = Path(__file__).resolve().parents[1] / "engine/vps_render.sh"


@pytest.mark.parametrize("slug,name", [("x;touch injected", "v1"), ("x", "v1'"), ("../x", "v1"), ("", "v1"), ("x", "$(id)")])
def test_vps_rejects_bad_names(tmp_path, slug, name):
    assert BASH, "bash is required for the shell regression tests"
    script = tmp_path / "render.sh"
    shutil.copyfile(SCRIPT, script)
    (tmp_path / "invoke.sh").write_text('bash render.sh "$TEST_SLUG" "$TEST_NAME"\n', newline="\n")
    env = dict(os.environ, TEST_SLUG=slug, TEST_NAME=name)
    result = subprocess.run([BASH, "invoke.sh"], cwd=tmp_path, env=env, capture_output=True, text=True, encoding="utf-8")
    assert result.returncode != 0
    assert "invalid slug or version name" in result.stderr


def test_vps_quotes_all_shell_boundaries(tmp_path):
    assert BASH
    (tmp_path / "engine").mkdir()
    shutil.copyfile(SCRIPT, tmp_path / "engine/vps_render.sh")
    for d in ["runtime", "brand", "library", "node_modules/gsap", "projects/slug"]:
        (tmp_path / d).mkdir(parents=True)
    (tmp_path / "projects/slug/index.html").write_text("test")
    (tmp_path / "projects/slug/scene.js").write_text("test")
    # All commands run locally through a fake ssh. No server, browser, API or encoder.
    remote = "remote space's;$(touch INJECTED)"
    rdir = tmp_path / remote
    (rdir / ".venv/bin").mkdir(parents=True)
    (rdir / ".venv/bin/python").write_text('''#!/usr/bin/env bash
printf '%s\\n' "$@" > args.txt
mkdir -p projects/slug/out
printf 'video' > projects/slug/out/v1.mp4
printf '[]' > projects/slug/out/v1.sfx-used.json
printf 'done\\n'
''', newline="\n")
    setup = '''#!/usr/bin/env bash
set -e
mkdir -p scratch
export TMPDIR="$PWD/scratch"
ssh() { while [ "$1" = -o ]; do shift 2; done; shift; bash -c "$1"; }
sleep() { command sleep 0.05; }
flock() { shift; "$@"; }
pgrep() { return 1; }
export -f ssh sleep flock pgrep
chmod +x "$KANZ_RENDER_DIR/.venv/bin/python"
bash engine/vps_render.sh slug v1 --extra "apostrophe ' ; \\$(touch INJECTED)"
'''
    (tmp_path / "test.sh").write_text(setup, newline="\n")
    env = dict(os.environ, KANZ_RENDER_HOST="mock", KANZ_RENDER_DIR=remote)
    result = subprocess.run([BASH, "test.sh"], cwd=tmp_path, env=env, capture_output=True, text=True, encoding="utf-8", timeout=45)
    assert result.returncode == 0, result.stdout + result.stderr
    assert not list(tmp_path.rglob("INJECTED"))
    assert (tmp_path / "projects/slug/out/v1.mp4").read_bytes() == b"video"
    assert "apostrophe ' ; $(touch INJECTED)" in (rdir / "args.txt").read_text()
    assert not (rdir / "projects/slug/out/v1.mp4").exists()


def test_audio_step_writes_caption_marker_stub(tmp_path):
    import make
    import captions
    (tmp_path / "transcript.json").write_text(json.dumps({"segments": [
        {"text": "تخيل معايا شركة"}, {"text": " "}, {"text": "بتكسب كل سنة"}]}, ensure_ascii=False), encoding="utf-8")
    assert make.voice_script_stub(tmp_path) is True
    md = (tmp_path / "script.md").read_text(encoding="utf-8")
    assert [t["w"] for t in captions.script_tokens(md)] == "تخيل معايا شركة بتكسب كل سنة".split()
    (tmp_path / "script.md").write_text("corrected by hand", encoding="utf-8")
    assert make.voice_script_stub(tmp_path) is False
    assert (tmp_path / "script.md").read_text(encoding="utf-8") == "corrected by hand"


def test_missing_caption_markers_stop_clearly():
    import captions
    with pytest.raises(SystemExit) as exc:
        captions.script_tokens("no markers here")
    assert "captions:start" in str(exc.value)


def test_objects_flags_candidates_and_unlisted(tmp_path):
    import objects
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"objects": [{"file": "kanz-bank-v01.png", "status": "approved"},
                                                {"file": "kanz-roulette-wheel-v01.png", "status": "candidate", "note": "casino"}]}))
    (tmp_path / "scene.js").write_text('K.img(b, OBJ + "kanz-bank-v01.png"); K.img(b, OBJ + "kanz-roulette-wheel-v01.png");')
    found = objects.findings(tmp_path, manifest)
    assert len(found) == 1 and "kanz-roulette-wheel-v01.png: candidate" in found[0]


def test_library_manifest_lists_every_object():
    import objects
    names = {p.name for p in (objects.ROOT / "library/objects").glob("kanz-*.png")}
    listed = objects.statuses()
    assert names == set(listed)
    assert {o["status"] for o in listed.values()} <= {"approved", "candidate", "rejected", "retired"}


def test_ship_stops_at_lint(project, monkeypatch, capsys):
    import make
    calls = []
    def run(cmd, **kwargs):
        calls.append(cmd)
        return SimpleNamespace(returncode=1)
    monkeypatch.setattr(make.subprocess, "run", run)
    monkeypatch.setattr(make, "render", lambda *a, **k: pytest.fail("ship must stop before render"))
    with pytest.raises(SystemExit) as exc:
        make.ship(project, "demo", "v1")
    assert exc.value.code == 1
    assert "--strict" in [str(c) for c in calls[0]]
    assert "SHIP STOPPED at lint" in capsys.readouterr().err


@pytest.mark.parametrize("configured,local,host,expect", [
    (None, False, False, "render.py"), ("vps", False, False, "render.py"),
    ("vps", True, False, "render.py"), ("vps", False, True, "vps_render.sh"),
    ("vps", True, True, "vps_render.sh")])
def test_render_host_requires_explicit_flag(project, monkeypatch, configured, local, host, expect):
    import make
    ran = []
    monkeypatch.setattr(make, "render_host", lambda: configured)
    monkeypatch.setattr(make.shutil, "which", lambda name: "bash")
    monkeypatch.setattr(make, "run", lambda cmd: ran.append(" ".join(str(c) for c in cmd)))
    make.render(project, "demo-v1", local, host)
    assert expect in ran[0]


@pytest.mark.parametrize("configured,bash", [(None, "bash"), ("vps", None)])
def test_explicit_host_needs_configuration(monkeypatch, configured, bash):
    import make
    monkeypatch.setattr(make, "render_host", lambda: configured)
    monkeypatch.setattr(make.shutil, "which", lambda name: bash)
    with pytest.raises(SystemExit):
        make.render_target(host=True)


@pytest.mark.parametrize("step", ["render", "ship", "remix"])
@pytest.mark.parametrize("flags,host", [([], False), (["--local"], False), (["--host"], True)])
def test_cli_routes_host_flag(project, monkeypatch, step, flags, host):
    import make
    (project / "transcript.json").write_text("{}")
    args = ["v1", "v2"] if step == "remix" else ["v2"]
    monkeypatch.setattr(sys, "argv", ["make.py", step, "demo", *args, *flags])
    monkeypatch.setattr(make, "project_dir", lambda name: project)
    monkeypatch.setattr(make, "captions", lambda *args: None)
    calls = []
    monkeypatch.setattr(make, step, lambda *args, **kw: calls.append((args, kw)))
    make.main()
    assert calls[0][0][-1] is host
    assert ("v2" in calls[0][0] or "demo-v2" in calls[0][0])


@pytest.mark.parametrize("problems", [[], ["ending failed"], ["loudness failed"]])
def test_partial_check_cli_labels_only_success(project, monkeypatch, capsys, problems):
    import make
    monkeypatch.setattr(sys, "argv", ["make.py", "check", "demo", "v2", "--partial"])
    monkeypatch.setattr(make, "project_dir", lambda name: project)
    seen = []
    def check(*args, **kw):
        seen.append(kw)
        return problems, -16
    monkeypatch.setattr(make, "check", check)
    if problems:
        with pytest.raises(SystemExit):
            make.main()
    else:
        make.main()
    assert seen == [{"partial": True}]
    output = capsys.readouterr().out.lower()
    assert ("partial checks passed" in output) == (not problems)
    assert "ship passed" not in output


def test_partial_flag_cannot_weaken_ship(project, monkeypatch):
    import make
    (project / "transcript.json").write_text("{}")
    monkeypatch.setattr(sys, "argv", ["make.py", "ship", "demo", "v2", "--partial"])
    monkeypatch.setattr(make, "project_dir", lambda name: project)
    monkeypatch.setattr(make, "ship", lambda *a, **k: pytest.fail("partial is only for check"))
    with pytest.raises(SystemExit, match="only for check"):
        make.main()


@pytest.mark.parametrize("lufs,blank", [(-16, False), (-12, False), (-16, True)])
def test_partial_check_still_checks_frames_and_loudness(project, monkeypatch, lufs, blank):
    import make
    import shipcheck
    (project / "out/demo-v2.mp4").write_bytes(b"fixture")
    def run(cmd, **kw):
        return SimpleNamespace(stdout="10", stderr=f"I: {lufs} LUFS")
    monkeypatch.setattr(make.subprocess, "run", run)
    frames = []
    monkeypatch.setattr(make, "frame_stats", lambda mp4, t: frames.append(t) or (50, 0 if blank else 20))
    monkeypatch.setattr(make, "sheet", lambda *args: "sheet.jpg")
    seen = []
    monkeypatch.setattr(shipcheck, "run", lambda *args: seen.append(args[-1]) or ([], [], ["notes sheet"]))
    problems, measured = make.check(project, "demo", "v2", partial=True)
    assert len(frames) == 12 and seen == [True] and measured == lufs
    assert bool(problems) == (blank or lufs != -16)


def test_project_dir_falls_back_to_examples(monkeypatch, tmp_path):
    import make
    monkeypatch.setattr(make, "ROOT", tmp_path)
    (tmp_path / "examples/demo").mkdir(parents=True)
    assert make.project_dir("demo") == tmp_path / "examples/demo"
    (tmp_path / "projects/demo").mkdir(parents=True)
    assert make.project_dir("demo") == tmp_path / "projects/demo"


@pytest.mark.parametrize("problems", [[], ["blank frame", "loudness not measured"]])
def test_check_cli_exit_status(project, monkeypatch, capsys, problems):
    import make
    monkeypatch.setattr(sys, "argv", ["make.py", "check", "demo"])
    monkeypatch.setattr(make, "project_dir", lambda name: project)
    monkeypatch.setattr(make, "check", lambda *args, **kw: (problems, -16))
    try:
        make.main()
        code = 0
    except SystemExit as exc:
        code = exc.code
    assert code == (1 if problems else 0)
    assert capsys.readouterr().err.count("CHECK:") == len(problems)


@pytest.mark.parametrize("status", ["candidate", "rejected", "unlisted", "approved", "local", "local-alias"])
def test_ship_object_approval_gate(project, monkeypatch, capsys, status):
    import make
    import objects
    name = "kanz-test-v01.png"
    monkeypatch.setattr(objects, "statuses", lambda *args: {} if status == "unlisted" else
                        {name: {"status": "candidate" if status.startswith("local") else status}})
    src = f'K.img(b, "../../library/objects/{name}");'
    if status == "local":
        src = f'K.img(b, "assets/codex/kanz/{name}");'
    elif status == "local-alias":
        src = f'const ART = "assets/codex/kanz/"; K.img(b, ART + "{name}");'
    (project / "scene.js").write_text(src)
    calls = []
    monkeypatch.setattr(make.subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=0))
    monkeypatch.setattr(make, "captions", lambda *a: None)
    monkeypatch.setattr(make, "render", lambda *a: calls.append("render"))
    monkeypatch.setattr(make, "check", lambda *a: ([], -16))
    if status in ("candidate", "rejected", "unlisted"):
        with pytest.raises(SystemExit) as exc:
            make.ship(project, "demo", "v1")
        assert exc.value.code == 1
        assert not calls
        assert "SHIP STOPPED at objects" in capsys.readouterr().err
    else:
        make.ship(project, "demo", "v1")
        assert calls == ["render"]


def test_library_path_with_nonstandard_unlisted_name(project):
    import objects
    (project / "scene.js").write_text('K.img(b, "../../library/objects/custom.png");')
    assert "custom.png: not in" in objects.findings(project)[0]


@pytest.mark.parametrize("gambling", [None, False, True])
def test_free_photo_prompt_scopes_gambling(gambling):
    shot = {"line": "line", "subject": "a street"}
    if gambling is not None:
        shot["gambling"] = gambling
    prompt = codex_assets.prompt_for(shot, "free", "context")
    assert ("No woman wearing a hijab or headscarf" in prompt) == (gambling is True)


def test_draft_render_warns_on_candidate(project, monkeypatch, capsys):
    import make
    import objects
    (project / "transcript.json").write_text("{}")
    monkeypatch.setattr(sys, "argv", ["make.py", "render", "demo"])
    monkeypatch.setattr(make, "project_dir", lambda name: project)
    monkeypatch.setattr(objects, "findings", lambda proj: ["kanz-test-v01.png: candidate"])
    monkeypatch.setattr(make, "captions", lambda *args: None)
    calls = []
    monkeypatch.setattr(make, "render", lambda *args: calls.append("render"))
    make.main()
    assert calls == ["render"]
    assert "WARNING: object kanz-test-v01.png: candidate" in capsys.readouterr().err


@pytest.mark.parametrize("top,shot,expected", [(True, False, True), (False, True, True), (False, False, False)])
def test_assets_inherits_gambling_flag(tmp_path, monkeypatch, top, shot, expected):
    spec = tmp_path / "shots.json"
    spec.write_text(json.dumps({"project": "project", "context": "test", "gambling": top, "shots": [
        {"name": "one", "mode": "free", "line": "line", "subject": "street", "gambling": shot}]}))
    monkeypatch.setattr(codex_assets, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["assets", str(spec), "--jobs", "1"])
    prompts = []
    def run(s, mode, context, out):
        prompts.append(codex_assets.prompt_for(s, mode, context))
        return s["name"], mode, "ok", "session", 0
    monkeypatch.setattr(codex_assets, "run", run)
    codex_assets.main()
    assert ("No woman wearing a hijab or headscarf" in prompts[0]) == expected
