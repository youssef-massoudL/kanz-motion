# Route: voice note -> Reel

Ahmed sends a recording. Rules: [RULES.md](../RULES.md) (VOICE, CAP, then the shared ones). Worked example for the audio
steps: [`examples/what-is-inflation`](../../examples/what-is-inflation/) (the one Posted Reel: `transcript.raw.json`,
`audio/edl.json`, the corrected `script.md`; its scene is the old look and is not included). For the scene, copy
[`examples/us-dollar-decisions-pace`](../../examples/us-dollar-decisions-pace/): once the voice exists, a voice-note scene
is written exactly like a script one.

1. **Project.** `python engine/make.py new <slug> "<voice-note>"` (English slug). Copies the audio, writes
   `transcript.raw.json` (Scribe with an ElevenLabs key, local Whisper otherwise; its `"events"` list coughs/sighs/laughs).
   Noisy note: `make.py clean <slug>` makes an isolated copy to compare.
   Every new project starts in the paper look; name the style that fits with `--style story|myth|race|word|radar|question|proof|reply|any` and add `--dark`
   if wanted. Then write `scene.js` with [PAPER-KIT.md](../PAPER-KIT.md), not with the old worked example; no image pass is needed. `--style old` = the look before.
2. **Edit list.** Write `audio/edl.json`: keep the last clean take of each retake, reason per cut in `_why`, speed 1.25
   (VOICE-1, VOICE-2). Then `make.py audio <slug>`: cuts, speed, final `transcript.json`, and a `script.md` prefilled from
   the transcript between the caption markers (never overwrites one). Read the new transcript through (VOICE-3).
3. **Breaths.** `make.py breaths <slug>`; mute real ones via `"mute"` in `audio/edl.json`, re-run `make.py audio` (VOICE-8).
4. **Script.** Correct `script.md` against what was said (recognition slips only), mark one `*keyword*` per line, list
   uncertain words at the top for Ahmed (CAP-1).
5. **Retime.** `make.py retime <slug> 1.0` (tightens pauses only; the voice is already 1.25x) (VOICE-5).
   A re-do with "the same voice track" keeps the approved take and retimes it to today's pace (VOICE-10,
   quiz 2026-10-20, Q6; US Dollar v6): `python engine/make.py retime <slug> 1.0`. Keep the existing 1.25x; retime at 1.0, pauses to 0.3 s.
6. Continue with the shared steps in [AGENTS.md](../../AGENTS.md): scene, review, ship (the image pass only in the old look).

Old look only: open on an illustration: a drawn scene in the Live C v10 style under the headline, visible on frame 1 and moving
with the opening words; never a still photo or a static icon (HOOK-1..4). Captions wait for the end of the question
only when the headline shows it (HOOK-3). Pictures arrive and sit still; the explanation moves (PACE-9).
