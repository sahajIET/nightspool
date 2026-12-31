# Five ways to build a film
One look a channel can choose, not a rule: `style.json` and `style.md` here. Every channel has its own look; the skill for that shows you three to choose from.

Five small films about one question: how far away is the Moon? Each one is complete: script, scene, texts, credits. Take the method, never the look or the topic.

| Folder | The way |
|---|---|
| `place` | one real place fills the screen and changes; one colour survives while the rest turns grey |
| `wall` | one camera travels along a wall of real pictures; one counter runs through the film |
| `record` | a pen draws a real measurement while the real thing answers it |
| `night` | real pictures stand in one dark world; a light travels from one to the next |
| `word` | a real picture full screen, one giant word stands behind the real person |

Look at one without recording anything:
```
cp -R examples/wall reels/00-try && python3 studio/footage.py pictures reels/00-try && python3 studio/draft.py reels/00-try
studio/py media studio/render.py reels/00-try --probe 0.5,3,6,9,12,15 --sheet reels/00-try/work/look.jpg
```
The pictures come from NASA and are downloaded with their licence checked. `word` needs one more step: `studio/py cut examples/word/prep.py reels/00-try`.
