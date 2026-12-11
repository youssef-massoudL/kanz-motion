# Paper kit: the cut-paper style, light and dark

Approved by Youssef on 10-11 Dec 2026 («I like this so much, even if I do it dark mode I still want the same style»). Use it for new reels.
Runtime: `runtime/kanz-paper.js` + `.css`. Art: `engine/paper_art.py` -> `library/paper/`. Check: `engine/lint.py`, run by ship, as before.
RULES.md still holds, except the rules about the old scene (HOOK, LOOK, MOT, IMG): here this page replaces them. Example videos are not in the repo: `new` gives you a blank scene to fill in.

## Start: the same commands as always
A video is made the way it always was: a project, `script.md`, `scene.js`, review, ship. Only the look is new, and you name it at the start.
```
python engine/make.py script <slug> --style story            or: new <slug> "<voice note>" --style myth --dark
python engine/make.py tts <slug>  +  retime <slug>           a voice; or: silent <slug>   no voice, script.md is read on screen
   write projects/<slug>/scene.js                            it starts as a blank scene in that style (library/starters)
python engine/make.py review <slug> 1,4,8                    stills, as before
python engine/make.py ship <slug> v1                         checks, renders, as before
```
- `silent`: the first line comes after the title (3 s; `word` 2.1, `race` 2.9); change it in `silent.json`.
- Change the style or the theme any time: `make.py style <slug> myth dark`. The scene stays. A project in the old look gets a blank scene; its own is kept as `scene-old.js`.
- A short with his face: cut it as always ([shorts](routes/shorts.md)), then `make.py style short-<slug> myth`.
- A Radar how-to: `--style radar --app recording.mp4`. The look before this one: `--style old`.
- The paper art is made once per computer, by itself (about 20 seconds).

## Series: every video belongs to one
`library/series.json` holds one look per series (Youssef approved them on 11 Dec 2026). Name it with `--style`; the scene still calls
`P.title([...])` and the kit draws that series' title, sizes it to the words and keeps it off his eyes and mouth.

| `--style` | Title at frame 0 | Give P.title also |
| --- | --- | --- |
| `question` | purple tag «سؤال من الورشة», white torn paper | |
| `myth` | red tag «خرافات الفلوس», red torn paper, a stamp at 0.7 s | `{ stamp: "تهيؤات" }` |
| `proof` | blue tag «قالها… وبعدين؟», a calendar page | `{ date: "30 يوليو 2026" }` (needed) |
| `reply` | a yellow note with the real comment; small above him after 1.5 s | `{ who, small: 6 }` |
| `any` | torn strips, no series name | |
| `story` | green ticket «حكاية فلوس» | |
| `race` | purple tag «سباق الفلوس», white torn paper | |
| `radar` | lavender tag «الرادار.. إزاي؟», clean lilac page, the real app in a phone (`P.app`) | |
| `word` | ink tag «قاموس كنز», white page with a black edge; the word stays up as the headline | `{ ask: "يعني إيه؟" }`, then `P.ask("...", t)` to change that line |

`*word*` takes the series colour.

**Without his face**: one `["alone", 0, END]` layout. The 3-second and face-time checks are off for these.

**Radar how-to** (`--style radar --app recording.mp4`): `P.app({ steps: [{ at, title, sub, rec: [a, b], tap: [x, y] }] })`. The full
recorded screen, phone centred and still; `rec` is the seconds of the recording that play, then it holds; `tap` or `row` (recording pixels, 720 wide)
draws the ring; `lens: true` only for a target that is truly tiny.
With his face, both use white torn paper with their own tag.

## Cover
```
python engine/paper_cover.py <slug> --title "first line|*line on the strip*" [--theme light|dark] [--note "−49٪ من القمة"] [--frame 120] [--object house]
```
**The cover looks are locked** (Youssef, 11 Dec 2026): his picture on top, the series tag and the title on white paper under his face. The card at the top is for the video only.
One cover look per series, for any project with `assets/face` (older ones too) or with an object. It picks the six sharpest frames where he faces the camera
(`out/cover-frames/`), fits the words, keeps everything in the 3:4 profile crop and writes `out/cover-paper.png` + `out/cover-paper-review.jpg`. Style A
(`engine/cover.py`) is untouched.

## Kanz Studio
`engine/card.py` (`board`, `approve`, `build`, `set`) is what the Studio page uses for the same projects: a storyboard picture to approve, and a list of sourced
numbers. Not needed when you work with `make.py`.

## The style
- His face opens and closes; title on torn strips, complete at frame 0 (`P.title(["line", "line with *purple* or !red!"])`).
- One idea per board, and it is **something that happens** to a real-looking object: it empties, falls, leaves, lands, turns over.
- The number he says is the biggest thing on the frame, at **true scale** when it can be counted (6.37 dollars = 6 notes and 0.37 of one).
- Split first; alone for 3 s at most. Purple is the thing to look at, red only a loss. Hard shadows, no glow, no light that follows.

## Pieces (`const P = K.paper({ n, theme, layout: [["face", 0, 5], ["split", 5, 9], ["alone", 9, 11.5], ["face", 11.5, END]] })`)

| Piece | What it does |
| --- | --- |
| `P.scene(t0, t1)` | a group that lives only in that time; one per idea |
| `P.place(par, [x,y,s] split, [x,y,s] alone)` | a holder that moves with the split <-> alone change |
| `P.img(name, par, {w, foot, shadow})` | an object from `library/paper` (the dark version is picked by itself; `-r` = red) |
| `P.text`, `P.tag` | a headline or number; a short label on a torn strip (`kind` "", "p", "r") |
| `P.drop`, `P.stack` | lands from above; n of them on top of each other |
| `P.pour`, `P.fly`, `P.fall` | notes move into a pile; things leave the frame; a pile comes down in red |
| `P.count`, `P.flip`, `P.swap` | a number runs to its value; one thing turns into another; an object changes state |
| `P.field(key, default, {label, at})` | text or number that can be changed on the card without opening the scene |
| `P.mark(t, label)` | a storyboard frame |

### The exact calls

Pixels on a 1080x1920 frame, seconds from the start. `at` = when it appears, `out` = when it goes; without `at` it is there for the whole scene.
`tl` is `K.tl` (a GSAP timeline: use `fromTo` with `immediateRender: false`, never CSS animation). `F` is the floor: `P.FLOOR.alone = 1262` with a subtitle under it.

```js
const A = P.scene(3, 7.5);                                                        // everything below goes into a scene and leaves with it
P.img("bank", A, { w: 420, x: 540, y: F - 4, foot: true, shadow: "hard" });       // foot: true = y is where it stands; shadow: "hard" | "soft" | "none"
const s = P.drop(A, "safe", { x: 300, y: F - 4, w: 380, foot: true, at: 3.2 });   // falls in and lands, with its sound
P.stack(A, "egp-banknote-stack", { n: 5, x: 760, y: F - 80, w: 230, step: 37, at: 3.4, gap: 0.08 });
P.text(A, "<bdi>9,000</bdi> جنيه", { x: 540, y: 420, size: 150, cls: "pu", at: 4, out: 6, fact: "loan" });   // cls: "pu" purple | "loss" red | "small"
P.tag(A, "مثال", { x: 860, y: 560, size: 50, kind: "p", rot: 2, at: 4.2 });        // kind: "" white | "p" purple | "r" red
P.count(A, { from: 0, to: 24.5, dec: 1, suf: "٪", x: 540, y: 420, size: 200, run: 4.5, dur: 0.6, fact: "cpi" });
const notes = P.pour(A, { cur: "egp", n: 8, from: [200, 500], to: [760, F - 40], at: 4.5, w: 300, step: 12 });   // cur: "egp" | "usd"
P.fall(notes, { at: 6, x: 540, y: F - 30, spread: 350, what: "his notes" });       // a loss: they come down and turn red
P.fly(notes, { at: 6, dir: "up", what: "his notes" });                             // they leave: "up" | "left" | "right"; red: true for a loss. Also takes a P.stack, or [P.drop]
P.swap(full, empty, 5);                                                            // full, empty = two P.img in the same place, no `at`: the second is hidden until 5 s
P.sfx(5, "coin", 0.3);                                                             // paper, pop, hit, coin, whoosh, click; drop, count, pour bring their own
P.mark(5.2, "What this frame shows");                                              // a storyboard picture: one per idea, when it has settled
```

- A bar or a line of your own: `P.el("", A, { left, top, width, height, background })` with px values, grown with `tl.fromTo(e, { scaleY: 0, transformOrigin: "50% 100%" }, { scaleY: 1, duration: 0.35, immediateRender: false }, at)`.
- Bars share one scale and start at zero. Every number needs `fact: "id"`, `said: true` or `example: true`, also in a tag.
- Text sizes: the number 150-300, a headline 80-130, a label 48-76, nothing under 34. Keep text between x 65 and 1015 (120 and 960 below y 1000).
- Red versions for a loss: add `-r` to the name (`house-r`). Objects there are: `python engine/paper_art.py --sheet`, then look at `library/paper/sheet.jpg`.

Board area: split x 40-1040, y 270-884 for text (floor line 884), caption centred on the torn edge (y 1014); alone y 270-1290 (floor `P.FLOOR.alone`, caption ends 1426). Build opening objects ~0.4 s before the cut.
More objects: `python engine/paper_art.py oil-barrel` (approved ones in `library/objects` only); see them all in `library/paper/sheet.jpg` (`--sheet`).
The art (~80 MB) is made on each computer with `python engine/paper_art.py` and Git ignores it; only `chip-*.png` are in the repo, because nothing can draw them again.

## What the card checks
- **facts**: every number on a board is a checked fact (`fact: "id"`, with source and date), said by him (`said: true`) or labelled «مثال» (`example: true`).
- **variety**: the same move with the same object in one of the last 3 kit videos is reported. Change it, or say why it is a deliberate repeat.
- **layout**: text resting off the frame, under the platform bar, on other text or on the caption. `engine/lint.py` runs this check too, in place of the old board rules.
- **face**: opens and closes on him, on screen half the time, no graphic alone over 3 s.

## Race, Radar and dictionary
- **Race graph**: `P.race(scene, { years, series: [{ key, name, icon, w, values }], t0, t1, fact })`, then `r.punch(key, t)` and `r.when(key, value)`. It lives in `runtime/kanz-paper-data.js`; older paper projects need that script tag in `index.html` first.
- **Radar how-to**: each `P.app` step takes `zoom: "none" | "ring" | "magnifier"` (`lens: true` still works) and the video takes `size: "small" | "medium" | "large"` for the phone (default large). Both are choices on the page: they change from video to video. Use the magnifier once, on the hardest button.
- **Dictionary**: the lines of `script.md` are shown as the large moving text, with no subtitle under the graphic. `P.title([word], { small: 2 })` sets when the word shrinks to a small header, `P.ask("...", t)` adds a line. Set `P.FLOOR.alone = 1404` in the scene.
