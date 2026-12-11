# Paper kit: the cut-paper style, light and dark

Approved by Youssef on 10-11 Dec 2026 («I like this so much, even if I do it dark mode I still want the same style»). Use it for new reels.
Runtime: `runtime/kanz-paper.js` + `.css`. Art: `engine/paper_art.py` -> `library/paper/`. Card and checks: `engine/card.py`.
RULES.md still holds; this page only says how the kit does it. Example videos are not in the repo: `new` gives you a blank scene to fill in.

## Start
```
python engine/card.py new <slug> --from <project with his footage> --series myth --name "..." --theme light      with his face
python engine/card.py new <slug> --type motion --series story --name "..." --theme light                         without his face
python engine/card.py new <slug> --type motion --series radar --app recording.mp4 --name "..." --theme light     Radar how-to
```
Each writes a blank `scene.js` from `library/starters/`. The first storyboard makes the paper art on your computer, once (about a minute). The build stops
while the title is still the blank one.

## Series: every video belongs to one
`library/series.json` holds one look per series (Youssef approved them on 11 Dec 2026). Give the series on the card; the scene still calls
`P.title([...])` and the kit draws that series' title, sizes it to the words and keeps it off his eyes and mouth.

| `--series` | Title at frame 0 | Give P.title also |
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

`*word*` takes the series colour. `python engine/card.py set <slug> series=myth` moves a video to another series (make the storyboard again after it).

**Without his face** (`new <slug> --type motion`, no `--from`): one `["alone", 0, END]` layout, `build/timing.js` with DURATION and full-sentence CAPTIONS,
`audio/voice.wav` (his cloned voice, or silence). The 3-second and face-time checks are off for these. `new` writes 10 seconds of silence and two blank lines: replace both.

**Radar how-to** (`new <slug> --series radar --type motion --app recording.mp4`): `P.app({ steps: [{ at, title, sub, rec: [a, b], tap: [x, y] }] })`. The full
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

## Make a reel with it

```
python engine/card.py new <slug> --from <project with footage> --name "..." --series myth --theme light --recipe R1
   fill in projects/<slug>/scene.js, and the checked numbers in video.json "facts": [{ "id", "text", "source", "date", "status": "checked" }]
python engine/card.py board <slug>              -> out/storyboard.jpg + what to fix
python engine/card.py board <slug> --at 9.2,9.7  -> extra stills while you work
   show the storyboard to the user and wait
python engine/card.py approve <slug>            only after the user says yes
python engine/card.py build <slug>              -> out/<slug>-vN.mp4, listed on the card
```

`build --test` renders without the approval, for trials of the kit itself. Then check the MP4, not the stills, as for every reel.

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

Board area: split x 40-1040, y 270-884 for text (floor line 884), caption centred on the torn edge (y 1014); alone y 270-1290 (floor `P.FLOOR.alone`, caption ends 1426). Build opening objects ~0.4 s before the cut.
More objects: `python engine/paper_art.py oil-barrel` (approved ones in `library/objects` only); see them all in `library/paper/sheet.jpg` (`--sheet`).
The art (~80 MB) is made on each computer with `python engine/paper_art.py` and Git ignores it; only `chip-*.png` are in the repo, because nothing can draw them again.

## What the card checks
- **facts**: every number on a board is a checked fact (`fact: "id"`, with source and date), said by him (`said: true`) or labelled «مثال» (`example: true`).
- **variety**: the same move with the same object in one of the last 3 kit videos is reported. Change it, or say why it is a deliberate repeat.
- **layout**: text resting off the frame, under the platform bar, on other text or on the caption. `engine/lint.py` cannot see this kit's board; this check replaces it there.
- **face**: opens and closes on him, on screen half the time, no graphic alone over 3 s.

## Race, Radar and dictionary
- **Race graph**: `P.race(scene, { years, series: [{ key, name, icon, w, values }], t0, t1, fact })`, then `r.punch(key, t)` and `r.when(key, value)`. It lives in `runtime/kanz-paper-data.js`; older paper projects need that script tag in `index.html` first.
- **Radar how-to**: each `P.app` step takes `zoom: "none" | "ring" | "magnifier"` (`lens: true` still works) and the video takes `size: "small" | "medium" | "large"` for the phone (default large). Both are choices on the page: they change from video to video. Use the magnifier once, on the hardest button.
- **Dictionary**: the captions in `build/timing.js` are shown as the large moving text, with no subtitle under the graphic. `P.title([word], { small: 2 })` sets when the word shrinks to a small header, `P.ask("...", t)` adds a line. Set `P.FLOOR.alone = 1404` in the scene.
