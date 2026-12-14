# Image posts and news in the paper style

The same paper, objects, fonts and colours as the videos ([PAPER-KIT.md](PAPER-KIT.md)), for pictures. Posts and lessons are on lilac paper, news is on a newspaper.
Designs approved by Youssef on 11 Dec 2026. **Nobody edits code to make a post**: one file holds the words and numbers, the engine draws the rest.

## Make one

```
python engine/post.py list                                    # the kinds
python engine/post.py new pound-2022 --kind number --name "The pound since 2022"
# write the words and numbers in projects/pound-2022/post.json, wherever it says ◻
python engine/post.py board pound-2022                        # out/board.jpg: every picture and size, and what to fix
python engine/post.py approve pound-2022                      # only after the user has seen the board and said yes
python engine/post.py build pound-2022                        # out/final/: the pictures (2160 px wide) and caption.txt
```

Posts stay on the computer they were made on, like every project (REPO-1). `build --test` makes a trial without the approval and the checks, in `out/test/`.

## Pick the kind

| `--kind` | Use it when | Sizes |
| --- | --- | --- |
| `number` | one price before and after, and it **fell**: the note is cut to what is left | feed, story, wide |
| `comparison` | two to four things from the same start: piles at true scale | feed, story, wide |
| `scenario` | a decision is coming: three roads and what each does to his money | feed, story, wide |
| `lesson` | an idea in a cover, short pages and an ending | feed |
| `friday` | the week in seven pictures, with real photos | feed, story |
| `breaking` | the biggest news only: words alone on a black page | feed, story, wide |
| `breaking-photo` | breaking news when there is a photo | feed, story, wide |
| `decision` | a rate decision and what it means for his money, in one picture | feed, story, wide |
| `decision-3` | the same in three: the decision, his money, what to watch | feed, story |
| `move` | a big day in a market, with its chart | feed, story, wide |
| `news` | a price reached a new level | feed, story |
| `news-event` | a person, a company or an event: the photo leads | feed, story |
| `news-count` | one thing next to something many times its size, counted in notes | feed, story |
| `news-thing` | an object with its price on it | feed, story, wide |
| `news-video` | one story as a 25-second video in six scenes, no voice | story |

Feed is 4:5 (1080x1350), story is 9:16 with everything between the app's own buttons, wide is 16:9 for X.
Change `"sizes"` to make fewer. A picture that has no wide version is left out of wide.

## post.json

- `pages`: one entry per picture, in order. Copy, remove or reorder them freely; every page of `library/posts.json` can go in any post.
- `date`: the day of the news, as it is written on the picture. `section`: the small title at the top of a newspaper page.
- In any text `*word*` is purple (look here) and `!word!` is red (a loss only). A title is a list, one entry per line; a long line gets smaller by itself, and the board says when it
  got too small: use fewer words.
- `object`: any approved name in `library/objects/manifest.json` (`gold-bars`, `bank`, `house`, `oil-barrel`...). It is inked by itself, purple on lilac and grey in the newspaper.
- `photo`: `{"src": "photos/fed.jpg", "from": "who took it, and that we may use it"}`. Put the file in `projects/<slug>/photos/`; it turns newspaper grey by itself.
  `"pos": "50% 30%"` moves the crop, `"box": [0, 0.1, 1, 0.7]` keeps a part of the photo, `"light": 1` leaves its brightness alone (lower = lighter).
- `caption`: the strongest line first, why it matters, then a question answered in one word. It is checked too, and saved beside the pictures.

## Numbers

Every number on a picture or in the caption needs one row in `facts`. `board` adds the missing rows; fill them in:

```json
{"number": "55.19", "what": "USD/EGP reference rate", "source": "Morningstar, https://...", "date": "2026-10-22", "status": "checked"}
```

- One row can hold several numbers from the same source: `"number": "3.13 , 3.03 , 2.91"`.
- An example: `{"number": "100,000", "example": true}`, and the picture must say «مثال».
- A chart needs a row with an `"id"`, and the page says `"chart": {"closes": [...], "fact": "<id>"}`. The last two closes are the last day; `mark` names the top (a fall) or the bottom (a rise).
- What the picture works out itself (the cut of a note, «265 ألف» from 265178) is checked through the numbers it came from.
- Dates and names (17 ديسمبر, EGX100, عيار 21) need no row. The board lists the dates: read them again. Numbers written as words are not seen by the check: read those yourself.
- Piles, cuts, squares and bars are drawn from the numbers, so never round them to look better.

## Rules

- The picture shows what the words say: the notes are one pound and one dollar, so write «جنيه من 2022», not 100.
- One idea per picture, readable at phone size: open `out/board.jpg` at 100 % zoom, where each picture is about as wide as on a phone feed, and read every word there (POST-2).
- Purple is up or "look here", red is only a loss, and neither works alone: a rise or fall also has its sign or an arrow (NUM-6).
- A change between two percentages is in «نقطة» (25٪ → 27٪ = +2 نقطة); ٪ is only the relative change (NUM-7). Say which number it is: stocks, trading value, volume or
  investors, and never call trading value money coming in (NUM-8).
- Redesigning an old post, or making a post from an infographic or article: list every fact of the original in `ledger.md` first (kept, reworded, dropped on purpose) (POST-3).
- Educational, never advice: no ticker with an entry or a stop, no promises, never «مضمون». «محتوى تعليمي، مش توصية» is on the picture by itself (a lesson has it on the last page).
- Western digits with ٪. Never a woman seen from behind. Only photos we may use.
- Reel covers are not made here: they are locked (PAPER-KIT, Cover).

## News as a video

`--kind news-video`: a guess, the answer, how wide it was, why, the road there, who to send it to. Each page has `secs` (about 25 s in all) and `say`, the sentence on the paper strip; the board
holds only numbers. `build` films it with the engine's own renderer, with sounds and no voice: `out/final/<slug>.mp4`. Watch it with the sound on before it goes anywhere.

## Where it lives

`engine/post.py` (the commands and checks), `engine/post_video.py` (films the news video), `engine/post_art.py` (objects, notes and photos, into `library/paper/post/`, made on each
computer), `runtime/kanz-post.js` + `.css` (the designs), `runtime/kanz-post-video.js` (the six scenes), `library/posts.json` (the kinds and blank pages), `tests/test_post.py`.
It reads the videos' paper art and never writes it, so a change here cannot change a video.
