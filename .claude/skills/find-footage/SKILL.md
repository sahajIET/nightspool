---
name: find-footage
description: Use when a reel needs film clips, photos or original recordings, when a licence is unclear, when a stock clip may be restricted, or when a download is blocked, slow or too small.
---

# Real footage

Root: the `studio` skill. Rules V1, V5, V6.

**A clip is used only after `python3 studio/footage.py check URL` says YES and you have looked at frames of the file itself.** The link text, a search result and an old note prove nothing: links move to other clips.

## Order of search

1. The event itself: original film, photo, recording, document.
2. The real place, object or people today.
3. Real people doing the everyday thing (stock film).
4. A painting or drawing, only if 1 to 3 cannot exist, and at most two in a reel.

## Sources

| Need | Where | Note |
|---|---|---|
| People and places today | `footage.py search mixkit WORDS` | Only "Free License". Many clips are "Restricted": NO |
| Space, Earth, launches | `footage.py search nasa WORDS` | Original Apollo sound: Archive.org `NIX-LV-*` |
| Film before 1931, city life, work | Archive.org `loc-film-*`, Prelinger | HD scans; the date goes on screen |
| Museum objects, places, portraits, old photos | `studio/py media studio/footage.py sheet reels/REEL/work/find.jpg "Category:Barques" "WORDS"` | Many pictures on one sheet, chosen by eye. Categories work better than words. Take 2000 pixels and more |
| A photo that will become a space (`depth.py`) | the same | People or things standing at different distances, one clear thing in front, no hands or frames at the edge. Straight-on house fronts: the Historic American Buildings Survey (`HABS front elevation house`) |
| Photos today | StockSnap (CC0), Flickr CC BY | Write the name for CC BY |

`footage.py get URL FILE [START SECONDS]` checks, then downloads, and can cut a piece from a long film. Sources go in `assets/source`. Clips become numbered jpgs from `0001` in `assets/clips/NAME` (30 a second). Photos go in `assets/photos`.

## For every line of the script

Write `reels/REEL/footage.md` before downloading:

`line | what the viewer sees | source link | YES from check | what the screen must say (V5)`

How much of a film must be real stands in `brain/style.json` (`real`). Where it is high and a line has nothing real, change the line, not the rule. Where it is 0, this skill is needed only for the pictures the look asks for; facts still need their sources.

Cutting people out: `studio/py cut` (rembg), about 3 seconds a frame. Clean masks over 7 frames before use; see `studio/shape/prep.py`.

Silent films (before 1931) are excellent for old Rome, kings and wars: crowds, armour, real sets. Free in the US and India. If the director died less than 70 years ago, Europe may still protect the film: say so in credits.md and in the message to the owner. Shots of 2 or 3 seconds, always labelled "Silent film, YEAR. Not the real event".

A site answers 429: wait, go slower, or use another source. Never work around a block.
