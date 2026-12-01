# Editing formula: how our best reels are cut

[WINNING-FORMULA.md](WINNING-FORMULA.md) says **what** a winning reel is (the recipes, the ranking score). This file
says **how it is edited**: from the raw workshop or live recording to the finished, posted reel. It comes from how the
best reels were cut (P1-15, P1-07, WC-01, RP-01) and from every review round where a cut was sent back. Rule ids EDIT-1..10
are listed in [RULES.md](RULES.md); the SHORT, MOT and SND rules there still hold, and this file points to them instead
of repeating them.

Read it before you cut a short from a long video, re-cut an existing reel, or finish a rough cut.

---

## 1. The shape of a winning reel

Every hit we have follows the same shape. Build the timeline to it, then let the idea stretch or shrink each part.

| Part | Where | What is on screen | What he says |
| --- | --- | --- | --- |
| **Cold open** | frame 0 to ~3-6 s | His face, full frame, the title sticker over it. No graphics, no subtitles under the title | The strongest line in the moment, lifted from inside it: the belief, the number, the truth about the viewer |
| **Setup** | next few seconds | His face | Why it matters, the frame that the strong word needs ("there's a saying…", "say I put in 1,000…") |
| **The point and its example** | the middle | His face; one graphic in the 50/50 split only on the line that says the number | The point, then one example or a list that builds. Nothing that repeats the point without adding |
| **Payoff** | the last ~8 s | His face | The line worth keeping: the one people save and send |
| **End** | ~0.2-0.4 s after the last word | His face, still talking to camera | Nothing after the last word: no card, no logo, no replay |

Worked examples (watch them before cutting):

- **P1-15** (a truth about the viewer, 42 s, face only). Cold open: the hook line lifted from later in the moment,
  «بتعرّيك… عريان» twice with «بفلوسك» between them. Setup: his apology «اسمحلي في اللفظ», which makes the word land
  harder. Middle: «بتعرّي» eight times, one about every 2 s, like a chant. Payoff: «تكبّرك في سنة اللي ما يكبّرهوش لك أي
  حاجة تانية في عشرة». Close on his face. The small pauses inside the list were kept because they carry the rhythm.
- **P1-07** (a money belief broken). The belief and «تهيؤات» three times in the first 2.5 s, then a year and a price.
- **WC-01** (risk as a number). The loss is in the title and the first line; the sum is built on screen as a stack
  (1,000 of his + 9,000 borrowed) beside his face; one idea only.
- **RP-01** (reply to a comment). The comment on screen first, then his face answering it; long, but every second
  answers the question.

## 2. Step by step

### Choose the moment

1. **He is on camera, full frame** (EDIT-1). Check the moment's own seconds: one recording switches between camera,
   gallery and screen share, and a gallery tile or a screen share is not "on camera" even when a face is detected. If
   the line is only in a gallery or a screen share, search the library for the same talk on camera. A must-have gallery
   moment may be cropped from his tile and sharpened, as a last resort, and said so.
2. **Screen out no-go topics before anything else**: advice-like moments, a ticker with an entry or a stop, «مضمون»,
   inside-community information, deep technical analysis and candle talk, political or dated lines.
3. **Find the line** in the transcript: a sentence with a number and «إنت/فلوسك», a belief being broken, or a truth
   about the viewer himself. If the moment has no such line, it is not a reel; move on.
4. **Take the whole moment**, from the sentence before the setup to the sentence after the payoff. Cut down from there;
   never build up from the hook.

### Cut

5. **Cold open** (EDIT-2). Lift the strongest line from inside the moment to frame 0: his face, the title over it, no
   graphics, then a hard cut to the reel's normal start. The title is the idea in a few words (it may differ from his
   words) and is on screen from frame 0: a title that arrives late loses the viewers who needed it. Never repeat the
   cold-open line later as a replay (PACE-6). A title card, if a format uses one, lands at once, it does not type itself
   out slowly.
6. **Remove only what carries nothing** (EDIT-3): silences, fillers, stutters, false starts, repeated phrases, true
   asides (a colourful side story that adds nothing), names, dated details, and lines that point back to the long video
   (SHORT-3, SHORT-18). **Keep**: the setup before the point, the example or consequence after it, the line that frames
   every strong word (a "liar" needs the sentence that says who is lying), the "there's a saying" before a saying, the
   consequence lines of a metaphor, and a repeated word he uses on purpose. Do not reorder lines so a strong word sits
   next to a sentence it was not about.
7. **Tight cuts at measured silences** (EDIT-4). Remove the silence between sentences and phrases, never inside a word.
   Find the gaps in the audio (`engine/pauses.py gaps`; `engine/footage.py` snaps every edge into a measured gap and
   refuses when there is none), never from transcript word times: word times drift and clip first syllables. The
   footage tools' default dead-air tightening uses word times, so cut with `--no-tighten` and remove gaps as joins
   (`--also`). Leave a short breath at each join (about 0.25 s of total silence, SHORT-13). **Exception**: in a rhythm
   list (P1-15), the pauses that carry the repeated word stay.
8. **Edges**: start on a word, end before the next sentence begins (SHORT-3). Never place an edge in a short dip inside
   running speech, and never let a fade end on the word. When the next word follows right after the last kept word,
   end on room tone (about 0.3 s) instead of cutting into it.
9. **Prove every cut** (EDIT-5). Compare the speech in the cut with the source (no syllable lost), listen to each join
   with a large speech model and by ear, and look at the cut strips (SHORT-10). The ship join check often false-fails on
   short pieces and English words: when it does, prove the cut the other ways and write down what you checked in
   `script.md`. List any word you are unsure of for the user.

### Picture

10. **Crop on his face** (EDIT-6). Check the tracker is on his face, not his hands (fix the x when it wanders). Keep the
    attendee strip with names and any dark band out of both the full and the split crop. No frozen source frames
    (SHORT-17); cover a stall or take other seconds.
11. **Graphics: placed on the cut, not on top of it** (MOT-1, MOT-7, SHORT-6, SHORT-16). One graphic per idea, only on
    the line that says the number or the mechanism, in the 50/50 split beside his face; alone for 3 s at most. Every
    face, split and board change is a clean cut in a pause, onto a board already built; no dissolve, no flash. His face
    stays on screen at least half the reel (SHORT-15). In a cold open: no graphic at all.
12. **Subtitles**: Egyptian Arabic, even where he speaks English (SHORT-14); placement by SHORT-12 (on the seam in the
    split, never over his eyes or mouth); Western digits with ٪ (NUM-3).

### Finish

13. **End on his face** (EDIT-7), held about 0.2-0.4 s after the last word (SHORT-7). No promise card, no logo card, no
    replay of the hook.
14. **Sound**: his voice, SFX only on real moments, no music (SND-1), -16 LUFS (SND-4). Remove an SFX the moment it feels
    decorative.
15. **Watch the final MP4 start to finish as a stranger would** (EDIT-8), with the sound on, not stills. Ask: is the
    point clear without the long video? Does every strong word have its frame? Is any second there only to fill?
    Then the checklist in WINNING-FORMULA section 8.
16. **Package it**: cover = his face and the line (no small paper figures or empty drawings); caption = the strongest
    line word for word, then why, then a one-word question; one cut per platform (WINNING-FORMULA section 6).

## 3. Re-cutting a reel that underperformed

A good idea that lost usually lost on its first 2 seconds, its cover or its caption, not on the idea (EDIT-9). Change the
smallest thing that fixes the symptom, keep the rest, and post it as a new post.

| Symptom | Fix | Example |
| --- | --- | --- |
| The title or the point arrives late | Re-cut with the title and the line at frame 0; trim to the point | P1-12 (gold, second take) |
| Viewers leave in the first seconds on Instagram | New first 2 s: the object or the scene first (Instagram), or the question on his face (X) | P1-08, WC-01 for Instagram, P2-01 (show the note shrinking in the first second) |
| Motion with no face | His face asking the question for 3 s, then the motion | MG-04 |
| The best line is hidden in the video | Make that line the caption, word for word, and the cover | P1-18 «في الترند الصاعد كلنا رامبو», P2-03 «التعويم ده راح من جيب مين؟», P1-04 |
| Cover with paper figures or an empty drawing | New cover: his face and the question | P1-08, P2-10 |
| Won on one platform, failed on another the same week | Do not change the cut; give the other platform its own opening, cover and caption | P1-15 |
| A wrong date or figure | Fix it on screen and in the caption before any re-post | P1-07 |

## 4. Finishing someone's rough cut

When the user hands over a cut they made (EDIT-10), the edit is done: keep it exact, add only what they named
(captions, a graphic, a title), and ship quickly. If the cut came from low-resolution proxies, conform the same edit
from the full-resolution recording before rendering. Do not rebuild boards or change cut points they did not ask about.

## 5. Mistakes that were sent back

From review rounds; each one cost a re-cut.

- Cutting the point "for length": a metaphor's consequence list, the setup of a saying, the example after the claim.
- Moving a strong word next to a line it was not about, so it reads as a different claim.
- Keeping a colourful aside because it was fun.
- Cuts from transcript word times: clipped first syllables, hooks that end mid-sentence.
- Edges in short dips inside running speech; a fade that ends on the last word.
- The title at 4-5 s instead of frame 0; a cold open with a graphic over it.
- A moment from a gallery or a screen share passed as "on camera".
- A promise or logo card at the end.
- A title card that types itself out slowly.
- Long boards alone on screen; a camera push that shrinks a chart into a corner; tiny pieces on a big board.
- Checking stills instead of the rendered MP4 (some reveals show in stills and vanish in the video).

## 6. Keeping it true

Update this file when a review round sends a cut back for a new reason, or when the check after 21 and 28 Dec 2026 shows
a new pattern; add the rule to RULES.md (EDIT) and the dated decision to DECISIONS.md in the same change. Last updated
1 Dec 2026 (Youssef).
