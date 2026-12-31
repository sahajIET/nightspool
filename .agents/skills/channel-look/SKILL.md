---
name: channel-look
description: Use when a channel has no look of its own yet, when a new channel begins, or when the owner wants a channel to look different from now on.
---

# A look for one channel

Every channel has its own cinematography. **Nothing of one channel's look goes into another.** It is copied only when the owner says so in their own words ("make it look like CHANNEL"); then, and only then: `python3 studio/style.py copy CHANNEL --words "what they wrote"`, and this skill is finished.

## Before you design
1. `python3 studio/style.py others`: one line about each other channel. This is all you may know about them here. Never open their `brain/`, `reels/`, `outputs/` or `examples/`: what you have seen, you repeat.
2. Read `channel.json`: what the channel is about, who watches, which language.
3. Ask the owner in one message, only what they have not said yet: What shall fill the picture (real photos and films, drawings, paper, maps, 3D, only type, a mix)? Which three words shall somebody say about it? Is there a film, a poster, a place that feels right? What do they never want to see?

## Three real directions
Make three looks that differ in *what fills the frame* and *how it moves*, not in colour alone. Take the skills that are installed as tools, one per direction, whichever fits the idea: `remotion-video`, `hyperframes`, `anidoodle`, `cinematic-film`, `threejs-fundamentals`, `gsap-core`, `cinetic-studio`, or the studio's own `studio/film.py`. Read the skill before using it. Every style is allowed, also at night, as long as everything it needs lies on this Mac: draw each sample once with `python3 studio/draw.py` (makers: first lines of that file), so that a look the owner falls in love with can really be made every night.

All three show **the same first story of this channel**, so that only the look is compared. For each one: three stills (the first second, the middle, the best moment) and five seconds that move. No voice needed. Put them into `brain/diary/look/a`, `b`, `c`, and all stills on one sheet.

A direction is worth showing when somebody could recognise the channel from one still without reading a word, when it can be made every day (count the hours), and when it stands no closer to another channel than `style.py others` allows.

## The owner chooses
Show the sheet and the three clips, one line each: what it is, what it is good at, what it costs in time. They choose, mix, or send you back. Do not decide for them, and make no reel before they have.

## Write it down
`style.json` (fields: first lines of `studio/style.py`) and `style.md` in the folder of the chosen direction. `style.md` has, in this order: the look in one sentence; the ways, each with how it is built and which skill or file makes it; what fills the frame; how it moves; letters and colours with their values; sound; what never appears; what went wrong while you made the samples; the four questions the art director asks here. Then `python3 studio/style.py choose FOLDER`. It refuses what is incomplete or too close to another channel.

The samples the owner liked go to `brain/level/`, the others to `brain/level/no/`. From now on every reel of this channel is made and judged by these files alone.

| Thought | What it means |
|---|---|
| "The other channel's camera is proven, I start from there" | That is copying. Start from this channel's subject |
| "I change the colour and the letters, then it is different" | The same film in another shirt. Change what fills the frame and how it moves |
| "The owner is busy, I take the best of the three" | No reel is made before they have chosen |
| "Real pictures are the rule here" | Only where `style.json` says so. `real: 0` is a decision too |
