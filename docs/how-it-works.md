# How the studio works

The same with pictures, 16 pages: [nightspool-architecture.pdf](nightspool-architecture.pdf). It is made from `docs/architecture/book.html` by `bash docs/architecture/make.sh`.

```
            your website (Cloudflare)  <──────  you: approve, change, skip
                     │                                   ▲
                     ▼                                   │ email, bell
   storeroom and clock (Supabase) ── posts at your times ┴──►  Instagram, YouTube
        ▲            │                                              │
        │ films      │ your answers                                 │ numbers after 24 and 72 hours
        │            ▼                                              ▼
   your Mac:  night run ──► the master agent ──► seven agents   learn.py ──► playbook ──┐
                                 ▲                                                      │
                                 └────────────── every new reel reads it ◄──────────────┘
```

## One reel, from the idea to the post
| Station | What happens | Who looks at it with fresh eyes |
|---|---|---|
| Topic | the best stories for the day it goes out; you choose, or the clock takes the best | topic scout |
| Script | one question, three steps, one answer; the first line is clear in one second | fact checker, viewer |
| Picture | one world, real pictures, planned before anything is downloaded | art director |
| Voice | several takes; the one that is understood and sounds most like you | |
| Film | every cut hangs on a spoken word; early stills are checked before the long render | final checker |
| Checks | 29 measured things, from loudness to the loop | art director, final checker |
| You | watch it on your website | |
| Post | Instagram and YouTube at your time, with caption, cover and first comment | |

The master agent writes, designs and cuts. The seven agents are one team for all your channels: for each channel they read its own rules, taste and numbers. They never hear what it hopes to hear, so their answers are honest.

## Every channel has its own look
A channel's cinematography belongs to it alone: `brain/style.json` (what the tools check) and `brain/style.md` (the look in words). A new channel begins without one, and no reel is made before you have chosen from three real samples: real pictures, drawings, paper, maps, 3D or only type, made with the studio's own tools, with Remotion, with any web page (three.js, GSAP, SVG, canvas, CSS), or with any other skill you have installed. One command draws them all: `studio/draw.py`.

- Nothing carries over by itself. A new look that comes too close to another channel is refused, and at night a channel cannot even open the reels, code and look of another one.
- You want the same look on purpose? Say so in your own words, for example: *copy the look of my first channel*. Then, and only then, it is copied.
- The art director judges every film by the look of its own channel.

**At night too.** The helper works in a lock where no program may talk to another one. Films from web pages need exactly that, so they are drawn in a second locked room (`draw_lock` in `night/night.py`): programs there may talk to each other on this Mac, but there is no internet, no key, no private folder, and they can write only into the reel they draw. Its doors are tried before every night that needs it. Whatever a style uses must lie on the Mac before: libraries, fonts, pictures (`python3 studio/webbox.py setup` loads the usual ones).

## A channel that exists already moves in
`studio/adopt.py` takes over what its owner has (rules, fonts, skills, templates, finished reels) into `own/`, and measures the habits of the reels. The skill for taking over a channel turns that into `brain/rules.md` and `brain/style.json`, in the owner's words. `own/` belongs to one channel: at night it can only be read, and no other channel can open it.

Somebody who makes the films by hand uses only the second half of the studio: `own/inbox` in, and calendar, approval, posting, comments, numbers and learning work the same. In the comparison of the numbers these films count like all others.

## How it learns
From five reels on (each with numbers from both apps, 72 hours old) the circle turns by itself, every night:

1. **Compare.** `studio/learn.py` puts every reel next to our own usual one: who stays after the first seconds, how much is watched, how often it is sent on, who follows, how many see it. A reel with few views counts little.
2. **One idea.** The insights analyst names one change for one part of a reel, and the one number that decides it.
3. **Do it.** `brain/playbook.md` tells every new reel. A script is not finished before it says how it carries the change out, or why it cannot.
4. **Decide.** After three reels the numbers decide: kept, dropped, or two more tries. A change that helps one thing and costs another too much is dropped.
5. **Again.** What was kept is checked again with every later reel, and thrown out when it stops working. What was dropped never comes back. Then the next idea.

Your rules (`rules.md` for every channel, `brain/rules.md` for one) always stand above the numbers. If the numbers speak against a rule, you get a question, not a change. You can stop any experiment or lesson with one tap.

Small numbers can fool everybody. The studio says how many reels a lesson rests on, and does not promise views.

## The brain
**Brain** on your website shows the whole studio as it is now: the master agent in the middle, a brain for every channel you are part of, and inside each of them its reels, agents, rules, topics and lessons. Tap anything to go deeper, tap the way back or press Escape to come out. What is working at this moment glows.

It is drawn from the files of the studio (`studio/brainmap.py`), so nobody has to keep it up to date. Your Mac sends it whenever something has changed. Without a graphics chip, or for a screen reader, the same is there as a list.

## Where things are
| Folder | What is in it |
|---|---|
| `studio/` | the tools. The first lines of each file say what it does |
| `night/` | the night run and its lock |
| `cloud/` | website, storeroom, emails, posting |
| `.claude/` | skills and agents: the originals. `.agents/` and `.codex/` are copies for Codex and Antigravity (`python3 studio/engines.py sync`) |
| `AGENTS.md` | the front page every helper reads first |
| `rules.md` | your rules for every channel |
| `examples/` | one look with five ways to build a film, with their code. A channel may choose it, no channel has to |
| a channel | its own folder (`channels/NAME`; the first channel lies in the studio itself, unless `studio.json` names a folder for it): `channel.json`, `brain/` with its own rules and look, `reels/`, `outputs/`, `voice/`, and `own/` for what you brought along |

## Tests
`bash studio/tests/run.sh` tools · `python3 night/test_night.py` the night · `bash cloud/site-test/run.sh /tmp/pages` the website · `bash cloud/check.sh` the rules in the storeroom, on the real one, everything taken back
