"""One command per step, from voice note or written script to video, with human checkpoints between.

Voice-note route
    python engine/make.py new <name> <voice-note>   # create projects/<name>/, copy audio, raw transcript
    python engine/make.py clean <name>              # optional: ElevenLabs voice isolator on a noisy note
    python engine/make.py audio <name>              # apply audio/edl.json (cuts, pauses, speed), final transcript
Script route (ElevenLabs voice, needs .env)
    python engine/make.py script <name>             # create projects/<name>/ with a script.md to fill in
    python engine/make.py sample <name> [speed]     # first two paragraphs only, to choose voice/speed
    python engine/make.py tts <name> [speed] [pause] # script check, voice per paragraph joined by [pause] s (0.25),
                                                    # captions, then the voice check (Scribe vs script)
    python engine/make.py voicecheck <name>         # re-run the voice check alone
No voice: the text is read on screen
    python engine/make.py silent <name>             # script.md -> timed subtitles, one line on screen per line ([2.5] before
                                                    # a line = seconds). Edit script.md later and just run review or ship again
The look (docs/PAPER-KIT.md): new and script start in the paper look
    python engine/make.py script <name> --style myth --dark     # any of them: question, myth, proof, reply, story, race,
                                                    # radar, word, any (library/series.json); --style old = the look before it
    python engine/make.py style <name> <style> [light|dark]     # put any project in it, or change the style later
Both routes
    python engine/make.py breaths <name>            # list audible breaths/sighs to mute (audio/edl.json "mute")
    python engine/make.py captions <name>           # time script.md against the final voice (forced alignment)
    python engine/make.py retime <name> [tempo] [max-pause]  # pace (docs/PACE.md): pauses -> 0.3 s, tempo 1.08
                                                    # (script route default; voice notes: tempo 1.0), then captions
    python engine/sfx_gen.py <category> <name> "<prompt>"   # generate a missing sound effect into library/sfx
    python engine/make.py review <name> 2,10,30     # stills -> one contact sheet out/review.jpg
    python engine/make.py render <name> [version] [--host]  # full MP4 in projects/<name>/out/; local by default
                                                    # --host uses KANZ_RENDER_HOST only when Ahmed asks; --local is a no-op
    python engine/make.py check <name> [version] [--partial]  # 12 frames -> out/check-<version>.jpg + loudness,
                                                    # then engine/shipcheck.py: ending, cut strips (out/cuts-<version>.jpg),
                                                    # notes stills; for cut-out shorts leak, title, freezes, fps, track
                                                    # --partial: small revisions only, frames/loudness/ending/notes (REV-3)
    python engine/make.py ship <name> [version] [--host]  # the gate: lint --strict, render, frame check, loudness;
                                                    # stops at the first failure
    python engine/make.py remix <name> <from> <to> [--host]  # sound only: copy <from>'s picture bit for bit, redo the
                                                    # mix with the current engine (scene and voice unchanged), check
    python engine/make.py note <name> <seconds> "<his words>" [version]   # add a review note (notes.json, open)
    python engine/make.py note <name> fixed <n>    # mark note n fixed; ship then shows it with a still from the MP4
Setup
    python engine/make.py doctor [name] [--shorts]  # tools, fonts, keys, host, Codex; optional shorts dependencies

<name> is a folder in projects/ (your videos, never committed) or examples/ (the curated worked examples).

Between steps: write audio/edl.json (voice route), correct script.md (caption text + *keywords*),
write scene.js (the visuals). See README.md and docs/EFFICIENCY.md.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
WHISPER = ["uv", "run", "--with", "faster-whisper", "python"]
sys.path.insert(0, str(ROOT / "engine"))
import eleven  # noqa: E402

# ElevenLabs Scribe when a key is set (cloud, tags coughs/sighs); local faster-whisper otherwise
TRANSCRIBE = [PY, "engine/transcribe.py"] if eleven.has_key() else WHISPER + ["engine/transcribe.py", "--engine", "whisper"]
SCRIPT_STUB = """# Title (Arabic title)

Source: who wrote it, date. Voice: ElevenLabs (`engine/make.py tts`). The text between the markers is
spoken exactly as written and is also the caption source; `*word*` marks the caption keyword (stripped
before TTS). Blank lines are paragraph pauses.

<!-- captions:start -->
<!-- captions:end -->
"""
VOICE_STUB = """# Title (Arabic title)

Source: voice note, date. The text between the markers is the caption source, prefilled from the raw
transcript: correct recognition slips (never change what was said), mark one `*keyword*` per line,
and list uncertain words here for Ahmed.

<!-- captions:start -->
{body}
<!-- captions:end -->
"""


def voice_script_stub(proj):
    """Voice-note route: script.md with the caption markers, prefilled from transcript.json. Never overwrites."""
    md = proj / "script.md"
    if md.exists():
        return False
    segs = json.loads((proj / "transcript.json").read_text(encoding="utf-8"))["segments"]
    md.write_text(VOICE_STUB.format(body="\n".join(s["text"] for s in segs if s["text"].strip())), encoding="utf-8")
    return True


def run(cmd):
    print("+", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run(cmd, check=True, cwd=ROOT)


def scaffold(proj, style="any", theme="light", app=""):
    import card
    if style != "old" and style not in card.SERIES:
        sys.exit(f"no style «{style}». Styles: {', '.join(card.SERIES)}, old")
    proj.mkdir(parents=True, exist_ok=False)
    (proj / "audio").mkdir()
    if style != "old":
        card.dress(proj, style, theme, app)
        return
    for f in ["index.html", "scene.js"]:
        shutil.copy2(ROOT / "projects" / "_template" / f, proj / f)


def captions(proj):
    if (proj / "silent.json").exists():
        run([PY, "engine/captions.py", proj, "--silent"])
        return
    # forced alignment first (cached by hash, so unchanged script + voice costs no API call)
    synthetic = '"no_align": true' in ((proj / "transcript.json").read_text(encoding="utf-8") if (proj / "transcript.json").exists() else "")
    if eleven.has_key() and not synthetic and (proj / "script.md").exists() and (proj / "audio" / "voice.wav").exists():
        run([PY, "engine/align.py", proj])
    run([PY, "engine/captions.py", proj])


def sheet(src, out):
    sys.path.insert(0, str(ROOT / "engine"))
    from contact import sheet as make_sheet
    return make_sheet(src, out)


def warn_stale_lint(proj):
    """Review reminder only; never blocks a render."""
    report, scene = proj / 'out' / 'lint.json', proj / 'scene.js'
    reason = 'missing' if not report.exists() else (
        'older than scene.js' if scene.exists() and report.stat().st_mtime_ns < scene.stat().st_mtime_ns else None)
    if reason:
        print(f'\nWARNING: VISUAL REVIEW IS STALE — out/lint.json is {reason}.\n'
              f'Run python engine/lint.py {proj.relative_to(ROOT).as_posix() if proj.is_relative_to(ROOT) else proj} and review its findings. Rendering continues.\n',
              file=sys.stderr)


def project_dir(name):
    """projects/<name> (local videos) unless only examples/<name> exists."""
    proj, example = ROOT / "projects" / name, ROOT / "examples" / name
    return example if not proj.exists() and example.exists() else proj


def render_host():
    return os.environ.get("KANZ_RENDER_HOST") or eleven.env().get("KANZ_RENDER_HOST") or None


def render_target(local=False, host=False):
    """Local unless --host was requested (REPO-6, REV-4); --local remains an accepted no-op."""
    if not host:
        return None, None
    target, bash = render_host(), shutil.which("bash")
    if not target or not bash:
        sys.exit("render: --host requires KANZ_RENDER_HOST and bash")
    return target, bash


def render(proj, name, local=False, host=False):
    """Render locally by default; the host is opt-in for this job (quiz 2026-10-20, Q8)."""
    host, bash = render_target(local, host)
    if host:
        print(f"render: on {host} (engine/vps_render.sh, explicit --host)", flush=True)
        run([bash, "engine/vps_render.sh", proj.name, name])
        return
    run([PY, "engine/render.py", proj, "--name", name])


def find_mp4(out, name, version):
    mp4 = out / f"{name}-{version}.mp4"
    if not mp4.exists():  # renders named by hand, e.g. kanz-pilot-01-v2.mp4 or just v5.mp4
        found = sorted([*out.glob(f"*-{version}.mp4"), *out.glob(f"{version}.mp4")], key=lambda f: f.stat().st_mtime)
        if not found:
            sys.exit(f"no MP4 for {version} in {out}")
        mp4 = found[-1]
    return mp4


def frame_stats(mp4, t):
    """Mean and spread of one frame (54x96 greyscale): a blank or black frame has almost no spread."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(mp4), "-frames:v", "1", "-vf", "scale=54:96",
                          "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    if not raw:
        return None
    vals = list(raw)
    mean = sum(vals) / len(vals)
    return mean, (sum((v - mean) ** 2 for v in vals) / len(vals)) ** 0.5


LUFS_TOLERANCE = 1.0


def check(proj, name, version, picture=True, partial=False):
    """12 frames from the MP4 -> out/check-<version>.jpg, plus loudness. Returns (problems, lufs)."""
    out = proj / "out"
    mp4 = find_mp4(out, name, version)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4)],
                               capture_output=True, text=True, encoding="utf-8", check=True).stdout)
    cd = out / f"check-{version}"
    cd.mkdir(exist_ok=True)
    for f in cd.glob("*.*"):
        f.unlink()
    problems = []
    for i in range(12):
        t = round(dur * (i + 0.5) / 12, 1)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", str(mp4), "-frames:v", "1",
                        str(cd / f"f{i:02d}-{t:05.1f}s.jpg")], check=True)
        stats = frame_stats(mp4, t)
        if stats is None:
            problems.append(f"no frame at {t}s")
        elif stats[1] < 2.0:
            problems.append(f"blank frame at {t}s (mean {stats[0]:.0f}, spread {stats[1]:.1f})")
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(mp4), "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True, encoding="utf-8").stderr
    found = re.findall(r"I:\s+(-?[\d.]+) LUFS", log)
    lufs = float(found[-1]) if found else None
    if lufs is None:
        problems.append("loudness not measured")
    elif (proj / "silent.json").exists() and lufs < -16.0:
        print(f"quieter than -16 is fine here: effects only, no voice ({lufs} LUFS)")
    elif abs(lufs + 16.0) > LUFS_TOLERANCE:
        problems.append(f"loudness {lufs} LUFS, outside -16 +/- {LUFS_TOLERANCE}")
    print(f"{mp4.name}: {dur:.1f}s, integrated loudness {lufs if lufs is not None else '?'} LUFS (target -16)")
    print("check sheet ->", sheet(cd, out / f"check-{version}.jpg"))
    import shipcheck  # review hardening 2026-10-18: ending, cut strips, notes; leak, title, freezes, fps for shorts
    more, warns, info = shipcheck.run(proj, mp4, version, lint_allowances(proj), picture, partial)
    for line in info:
        print(line)
    for w in warns:
        print("WARNING:", w, file=sys.stderr)
    problems += more
    return problems, lufs


def lint_allowances(proj):
    try:
        data = json.loads((proj / "lint-ok.json").read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


def note(proj, args):
    """The notes ledger: projects/<slug>/notes.json, one entry per review note (Ahmed's words, time, status)."""
    f = proj / "notes.json"
    items = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
    if args and args[0] == "fixed":
        i = int(args[1]) - 1
        items[i]["status"] = "fixed"
        items[i].pop("checked_in", None)  # shown fixed only once ship has a still of it from a new version
        print(f"note {i + 1} marked fixed: ship shows it with a still before it can be reported fixed")
    elif len(args) >= 2:
        items.append({"t": float(args[0]), "note": args[1], "status": "open", **({"version": args[2]} if len(args) > 2 else {})})
        print(f"note {len(items)} at {float(args[0]):.1f}s added (open)")
    else:
        sys.exit('usage: make.py note <name> <seconds> "<his words>" [version] | make.py note <name> fixed <n>')
    f.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")


def project_warnings(proj):
    """Warnings, never failures: a new scene's structure, and objects that still need Ahmed's approval."""
    import objects
    warns = []
    scene = proj / "scene.js"
    if scene.exists():
        src = scene.read_text(encoding="utf-8", errors="replace")
        if "K.look(" in src and "K.pace(" not in src:
            warns.append("scene.js calls K.look() without K.pace(): new videos use pace (docs/RULES.md PACE-1)")
        if "K.pace(" in src and "K.finish()" not in src:
            warns.append("scene.js calls K.pace() without K.finish() as its last line (docs/RULES.md PACE-1)")
    warns += [f"object {line}" for line in objects.findings(proj)]
    return warns


def ship(proj, name, version, local=False, host=False):
    """The gate before delivery (workflow review M5): every step must pass; stops at the first failure."""
    def stop(step, why):
        print(f"\nSHIP STOPPED at {step}: {why}", file=sys.stderr)
        sys.exit(1)
    import objects
    unapproved = objects.findings(proj)
    if unapproved:  # OBJ-2 is a delivery gate; drafting commands still only warn
        stop("objects", "; ".join(unapproved))
    for w in project_warnings(proj):
        print("WARNING:", w, file=sys.stderr)
    print("ship 1/4: lint --strict", flush=True)
    code = subprocess.run([PY, "engine/lint.py", proj, "--strict"], cwd=ROOT).returncode
    if code:
        stop("lint", f"engine/lint.py --strict exited {code}: fix each finding or justify it in lint-ok.json")
    import shortinfo
    if shortinfo.cut_from(proj):  # SHORT-4 cannot be excused in lint-ok.json
        import shipcheck
        title = shipcheck.title_problems(proj)
        if title:
            stop("title", "; ".join(title))
    print("ship 2/4: render", flush=True)
    try:
        captions(proj)
        render(proj, f"{name}-{version}", local, host)
    except subprocess.CalledProcessError as e:
        stop("render", f"{' '.join(str(c) for c in e.cmd[:3])} exited {e.returncode}")
    print("ship 3/4 + 4/4: frames from the MP4, loudness", flush=True)
    problems, _ = check(proj, name, version)
    if problems:
        stop("check", "; ".join(problems))
    print(f"\nSHIP PASSED: {name}-{version}. Look at out/check-{version}.jpg before delivery; rendered is not approved.")


def remix(proj, name, src_version, version, local=False, host=False):
    """Redo only the sound of an approved render (Ahmed 2026-10-18: "mix and master all videos properly ... even the
    ones you're uploading now fix it then re-upload"): the picture is copied, so it stays exactly what he approved."""
    src = find_mp4(proj / "out", name, src_version)
    newest = max([proj / "scene.js", proj / "audio" / "voice.wav"], key=lambda f: f.stat().st_mtime)
    if newest.stat().st_mtime > src.stat().st_mtime:
        sys.exit(f"{newest.name} changed after {src.name} was rendered: its cues may not match the picture. Ship a new version instead.")
    out_name = f"{name}-{version}"
    host, bash = render_target(local, host)
    if host:
        run([bash, "engine/vps_render.sh", proj.name, out_name, "--remix", src.name])
    else:
        run([PY, "engine/render.py", proj, "--name", out_name, "--remix", src.name])
    problems, _ = check(proj, name, version, picture=False)  # the picture is the approved one: sound checks only
    if problems:
        sys.exit("REMIX CHECK FAILED: " + "; ".join(problems))
    print(f"\nREMIX PASSED: {out_name} (picture of {src.name}, new mix). Rendered is not approved.")


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "doctor":
        import doctor
        args = [a for a in sys.argv[2:] if a != "--shorts"]
        sys.exit(doctor.main(project_dir(args[0]) if args else None, shorts="--shorts" in sys.argv))
    if len(sys.argv) < 3:
        print(__doc__)
        return
    local = "--local" in sys.argv
    host = "--host" in sys.argv
    partial = "--partial" in sys.argv
    argv = [a for a in sys.argv if a not in ("--local", "--host", "--partial")]
    look = {"style": "any", "theme": "dark" if "--dark" in argv else "light", "app": ""}
    argv = [a for a in argv if a not in ("--dark", "--light")]
    for k in ("style", "app"):
        if f"--{k}" in argv:
            i = argv.index(f"--{k}")
            look[k] = argv[i + 1] if i + 1 < len(argv) else sys.exit(f"--{k} needs a value")
            del argv[i:i + 2]
    step, name = argv[1], argv[2]
    if partial and step != "check":
        sys.exit("--partial is only for check on a small revision; first deliveries use ship (REV-3)")
    arg = argv[3] if len(argv) > 3 else None
    proj = project_dir(name)
    out = proj / "out"
    if step in ("captions", "retime", "stills", "review", "render", "ship") and not (proj / "transcript.json").exists() and not (proj / "silent.json").exists():
        sys.exit(f"{name} has no voice yet: run `make.py tts {name}` (script route) or `make.py audio {name}` first. No voice wanted: `make.py silent {name}`.")
    if step == "new":
        src = Path(arg)
        scaffold(proj, **look)
        shutil.copy2(src, proj / "audio" / ("source" + src.suffix))
        run(TRANSCRIBE + [proj / "audio" / ("source" + src.suffix), proj / "transcript.raw.json"])
        print(f"\nNext: write {proj / 'audio' / 'edl.json'} (keep ranges, speed) from transcript.raw.json"
              ' (its "events" list coughs, sighs and laughs to cut)')
    elif step == "clean":
        src = next((proj / "audio").glob("source.*"))
        clean = proj / "audio" / "source-clean.mp3"
        clean.write_bytes(eleven.upload("/audio-isolation", {}, {"audio": src}, raw=True))
        run(TRANSCRIBE + [clean, proj / "transcript.raw.json"])
        print(f"\nIsolated voice -> {clean}. Compare it with {src.name}; if it sounds better, set"
              f' "source": "{clean.name}" in audio/edl.json (timings are unchanged).')
    elif step == "audio":
        (proj / "silent.json").unlink(missing_ok=True)  # it has a voice now
        run([PY, "engine/edit_audio.py", proj])
        run(TRANSCRIBE + [proj / "audio" / "voice.wav", proj / "transcript.json"])
        wrote = voice_script_stub(proj)
        print(f"\nNext: correct {proj / 'script.md'}" + (" (prefilled from transcript.json between the caption markers)"
              if wrote else " (kept as it was)") + ": fix recognition slips, mark *keywords*")
    elif step == "script":
        scaffold(proj, **look)
        (proj / "script.md").write_text(SCRIPT_STUB, encoding="utf-8")
        print(f"Next: paste the copy into {proj / 'script.md'} between the markers, mark *keywords*, then sample/tts")
    elif step == "style":
        import card
        c = card.dress(proj, arg or "", argv[4] if len(argv) > 4 else "", look["app"])
        print(f"{name}: {c['series']}, {c['theme']}")
    elif step == "silent":
        if (proj / "audio" / "voice.wav").exists() and not (proj / "silent.json").exists():
            sys.exit(f"{name} has a voice already: silent would replace it with silence. Move audio/voice.wav away first if you want that.")
        c = proj / "video.json"
        series = json.loads(c.read_text(encoding="utf-8")).get("series") if c.exists() else ""
        (proj / "silent.json").write_text(json.dumps({"start": {"word": 2.1, "race": 2.9}.get(series, 3)}), encoding="utf-8")
        captions(proj)
    elif step == "sample":
        run([PY, "engine/tts.py", proj, "--sample", "--speed", arg or "1.0"])
    elif step == "tts":
        run([PY, "engine/voicecheck.py", proj, "--pre"])
        pause = argv[4] if len(argv) > 4 else "0.25"
        (proj / "silent.json").unlink(missing_ok=True)  # it has a voice now
        run([PY, "engine/tts.py", proj, "--speed", arg or "1.0", "--pause", pause])
        captions(proj)
        run([PY, "engine/voicecheck.py", proj])
    elif step == "voicecheck":
        run([PY, "engine/voicecheck.py", proj])
    elif step == "breaths":
        run([PY, "engine/breaths.py", proj])
    elif step == "captions":
        captions(proj)
    elif step == "retime":
        mp = argv[4] if len(argv) > 4 else "0.3"
        run([PY, "engine/retime.py", proj, "--tempo", arg or "1.08", "--max-pause", mp])
        captions(proj)
    elif step in ("stills", "review"):
        captions(proj)
        run([PY, "engine/render.py", proj, "--stills", arg, "--name", "review"])
        print("review sheet ->", sheet(out / "stills-review", out / "review.jpg"))
    elif step == "render":
        warn_stale_lint(proj)
        for w in project_warnings(proj):
            print("WARNING:", w, file=sys.stderr)
        captions(proj)
        render(proj, f"{name}-{arg or 'v1'}", local, host)
    elif step == "check":
        for w in project_warnings(proj):
            print("WARNING:", w, file=sys.stderr)
        problems, _ = check(proj, name, arg or "v1", partial=partial)
        for prob in problems:
            print("CHECK:", prob, file=sys.stderr)
        if problems:
            sys.exit(1)
        if partial:
            print(f"partial checks passed: {name}-{arg or 'v1'}. Review the check/notes sheets and changed intervals (REV-3/7).")
    elif step == "ship":
        ship(proj, name, arg or "v1", local, host)
    elif step == "note":
        note(proj, argv[3:])
    elif step == "remix":
        if len(argv) < 5:
            sys.exit("usage: make.py remix <name> <from-version> <to-version>")
        remix(proj, name, arg, argv[4], local, host)
    else:
        print(__doc__)


if __name__ == "__main__":
    from console import utf8
    utf8()
    main()
