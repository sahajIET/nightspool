---
name: make-reel
description: Use when writing the script of a reel, recording its voice, planning or designing its picture and sound, rendering it, or fixing a failed machine check (gate.py), a misheard word, a covered word, a plain-looking film or a voice under the music.
---

# Making the reel

Root: the `studio` skill. Rules by number: `rules.md` (for every channel) and `brain/rules.md` (this channel; its line counts where both have the same number).

## Script

Read `brain/playbook.md` first: what worked in our own numbers is used again, what was dropped stays away, and the running experiment is carried out for real, not mentioned. Then write the plan, in `script.json` under `plan`, and after it the lines. Every part is required (`test` only while an experiment runs):

```json
"plan": {"question": "one everyday question",
 "answer": "one sentence that answers it",
 "steps": ["step 1", "step 2", "step 3"],
 "surprise": "what turns the story near the middle",
 "send_to": "the friend someone would send this to, and why",
 "cut": ["true facts left out because they do not answer the question"],
 "test": "how this reel carries out the running experiment of brain/playbook.md, or 'no: ' and the reason"}
```

A line stays only if it belongs to one of the steps. For each line ask: without it, is the answer still complete? Then it goes. If `cut` is empty, you have not chosen yet: most topics offer eight facts, and a reel holds four.

Then:
1. Three first lines from three different formulas (a surprising fact, a wrong belief, a question, a number, a direct word to the viewer, a small scene), scored with `python3 studio/words.py hooks FILE.txt`. Best true one stays, 65 or more. A high score never excuses an untrue or worn line. It must be understood in one second (rule S11): plain question or plain statement, point first; the clever turn is line 2.
2. 120 to 150 words (at most what `limits` in `brain/style.json` allows; an own length or goodbye stands there too), short spoken lines, everyday words, one thought each. Test: could a 12-year-old retell it? Every name comes with who that is.
3. Last line grows out of this story and opens the next curiosity.
4. `studio.py step REEL script` checks the plan and writes `checks/script.txt` for the viewer.

`script.json` format: copy the shape of `studio/shape/script.json` (`passages` with style, pace, seeds; `segments` with text, caption, gap, `spoken` where the voice needs help).

## Voice

How this channel speaks stands in `brain/style.json` (`voice`). **recorded**: the owner speaks every reel; give them the script, they put `audio/recorded.m4a` into the reel, then `studio/py media studio/recorded.py reels/REEL`. **none**: `python3 studio/draft.py reels/REEL --silent`. **spoken**:

`studio/py voice2 studio/speak.py reels/REEL`, alone, then `studio/py media studio/assemble.py reels/REEL`. It prints what a careful listener heard on every line. A misheard word: another take (`audio/pick.json`) or another word. Never repair it in the mix.

## Picture: the vision first

This is where most of the time belongs. **`brain/style.md` alone decides how this channel looks**; `python3 studio/style.py` shows it in short. It names the ways this channel builds its films, what fills the frame, which tool makes it and what never appears. No look yet: stop, use the skill channel-look first. Does it name `skills`? They are this channel's own: read `own/skills/NAME/SKILL.md` before anything is drawn, they stand above the general ones. Fonts, logos and templates it brought along lie in `own/`. Never borrow from another channel, not even a camera move, unless the owner has had its look copied (`copied_from` in `style.json`).

Then read `brain/feedback.md`, look at the sheets in `brain/level/`, and write `reels/REEL/vision.json` before any picture is fetched or drawn:

```json
{"way": "one of the ways in brain/style.json",
 "world": "one place or thing that only this story could have",
 "camera": "how we travel through it, from the first second to the last",
 "thread": "what runs through the whole film and comes back changed",
 "light": "where light or colour comes from and what each colour means",
 "sound": "instruments, tempo, silences, and how this differs from the last three reels",
 "shots": [{"lines": [2], "kind": "world", "real": "the real photo, film or measurement in this shot, if there is one", "seen": "what the viewer sees, in one sentence",
            "move": "what moves, and how", "shows": "what the picture itself tells, without a word"}]}
```

`kind`: **world** a place one can move through; **space** a photo turned into 3D; **build** something is made, written, drawn, taken apart; **data** real measurements; **clip**, **photo** only play or zoom. How much must be real, how much may only play, and how many shots must tell the story by themselves stands in `brain/style.json`; the tool checks it, and refuses one move three times. Then send **art-director** with the word PLAN; `studio.py step REEL vision` needs its PASS.

## Picture: making it

Who draws the film stands in `style.json` under `maker`:
- **scene**: `scene.py` in Python. `film.py` is the frame every film needs (timing, captions, shots, credits, sound cues).
- **remotion**: the pictures are React in `reels/REEL/film/` (`python3 studio/remotion.py new reels/REEL`). Read the skill `remotion-video` first.
- **page**: the pictures are a web page in `reels/REEL/film/index.html` (`python3 studio/page.py new reels/REEL`): three.js, GSAP, anime.js, SVG, canvas, CSS, Lottie, p5, Pixi, D3. Read the skill that fits (`threejs-fundamentals`, `gsap-core`, `javascript-animation`, `anidoodle`, ...).
- **own**: any other skill (HyperFrames, Manim, Blender, ...). It brings `film/make.sh`, which makes the file it is given (1080 x 1920, 30 pictures a second, no sound), and `film/cover1.jpg` to `cover3.jpg`.

In the last three `scene.py` holds only shots, sound and credits (`film.py`, functions `None`). **One command draws them all, by day and at night: `python3 studio/draw.py REEL`** with `--probe t1,t2,...` (stills), `--strip a:b:n` (a move), `--out` (the film), `--covers`. At night it has no internet: every library, font, model and picture must lie on this Mac or in the reel before. The tool box for web films: `python3 studio/webbox.py setup`.

`draft.py reels/REEL` guesses a timing, so that pictures can be looked at before the voice is recorded. In every maker each cut and each word on the screen hangs on a spoken word, never on a fixed second. Three covers, best first. Register the look of this reel (`studio.py look`) before the voice.

Work in this order: every shot rough, one still each, three sheets side by side at once -> repair -> strips over every move -> **final-checker** EARLY with the sheets -> sound -> full film -> `studio/see.py REEL`, then **art-director** FILM.

Look for: a face covered (eyes and mouth first), a title or caption outside x 112 to 846, a hard edge where a picture ends, an old picture without its label, a title shorter than 1 second, the first frame of a shot black. What this channel has learned about its own look stands in `brain/style.md`.

## Sound and render

`bash studio/make.sh reels/REEL` does all of it. In parts, when only one thing changed: `render.py --cues`, `audio.py`, `bal.py` (voice over background per line), `draw.py REEL --out`, `part.py REEL 3,4` (single ninths of a film made by scene.py), `finish.sh` (join, size, checks, covers).

A failed check is repaired at its cause: voice too low on a line means the music or effect under that line steps back, not a louder voice.

## Common mistakes

| Seen before | Do |
|---|---|
| Seven dates and four rulers in one minute | One question, three steps. The rest goes to `cut` or the caption |
| "A bag of gold flew in" | Say who threw it, and to whom |
| "And no, that famous advert did not start it" | The viewer never heard of it: explain or delete |
| Comparison added so it feels personal | Delete. The topic is already theirs |
| A new kind of picture because "every reel needs a new look" | The look belongs to the channel, not to the reel. Use its ways |
| The same music three times running | A new melody, the character stays that of `brain/style.md` |
