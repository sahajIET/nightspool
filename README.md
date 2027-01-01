# Nightspool

**Your reels are made at night. You decide what goes out.**

Nightspool is a film studio for Instagram Reels and YouTube Shorts on your own Mac. While you sleep, Claude Code, Codex or Antigravity finds topics, checks the facts, writes the script, and builds a one-minute film from real pictures, spoken in your own voice. In the morning you watch it on your phone and tap **Approve**, **Change** or **Skip**. What you approve goes out at your times.

![The home screen: the brain of the studio, and a channel with its next reels](docs/pictures/home.png)

## Try it in three lines

You need a Mac with an Apple chip (M1 or newer) and macOS 15.

```
git clone https://github.com/sahajIET/nightspool.git my-studio
cd my-studio
./setup.sh
```

It asks one thing at a time. After the first five steps your Mac makes a small example film, **before you need any account of the studio**. You can stop at any time; it goes on where it stopped.

**[From 0 to 100: the whole way in eleven small stations](docs/setup.md)**

| Then | |
|---|---|
| **[Using it every day](docs/daily.md)** | a normal day, what to write to your helper, your first week |
| **[Something does not work](docs/help.md)** | what you see, and what to do |
| **[What it cannot do yet](docs/limits.md)** | every limit we know of, and why |
| **[How it all fits together](docs/how-it-works.md)** | for the curious |
| **[The architecture, with pictures (PDF, 16 pages)](docs/nightspool-architecture.pdf)** | what runs where, what stays on your Mac, the lock, the yes, the learning |

## What it does

<img src="docs/pictures/phone.png" width="270" align="right" alt="A finished reel on the phone, with Approve, Change and Skip">

- **Nothing is posted without your yes.** The database itself refuses it, whoever asks
- **Your voice, on your Mac.** The recordings never leave it. Or ElevenLabs, or no voice, or you speak yourself
- **Every channel has its own look.** You choose it from real samples: photos, drawings, paper, 3D, type
- **You make reels already?** Bring your rules, fonts, skills, templates and finished reels, and it works in **your** style. Or keep making your films, and it does only the calendar, posting, comments and numbers
- **1 to 5 reels a day,** at your times, in a calendar you can drag around
- **It learns from its own numbers.** One change at a time; it is kept if it works, and dropped if not
- **Comments** with suggested answers
- **Partners** with shares and rules for who must approve
- **A real lock at night.** The helper works only in the folders of your reels, and every night starts by trying the doors

<br clear="right">

![Five example films that come with the studio, made from NASA pictures](docs/pictures/films.jpg)

*Five ways to build a film come with it, in `examples/`, with their code.*

![The calendar with planned reels](docs/pictures/calendar.png)

![The living brain: the master agent, its channels, agents and skills](docs/pictures/brain.jpg)

*The channel in these pictures is invented; the films are the examples. Pictures: NASA.*

## What it costs

| | |
|---|---|
| Supabase, Cloudflare, Gmail, the keys of Google and Meta | free plans are enough for one or two channels |
| Claude, ChatGPT or Google plan for your helper | what you pay there anyway. One reel uses a good part of a day's share |
| ElevenLabs | only if you choose that voice |

## What has been tried, and what not

Honest, so that you know where you stand (January 2027):

- **In real use:** Claude Code by day and at night, the own voice on a Mac with 8 GB, the website, posting on Instagram and YouTube
- **Tried with tests, not yet by many people:** the setup on a fresh Mac, taking over an existing channel, learning from numbers
- **Not tried for a whole night:** Codex and Antigravity. **Not tried with a real key:** ElevenLabs

## What it cannot do yet

| | Why |
|---|---|
| **Instagram songs: not the whole library** | Meta gives programs only music that is authorized for third party use. Most songs you know from the app are not in it |
| **No songs from the YouTube Shorts library** | YouTube's interface has no field for a song. Your film brings its own music |
| **Only for Macs with an Apple chip** | The voice, the lock and the keys use parts of macOS. Windows and Linux are possible, but not built yet |
| **The cloned voice is checked in English only** | The program that listens to every take is set to English. Other languages are heard only if you speak yourself |
| **Only Instagram and YouTube** | No TikTok, no Facebook yet |

**[All limits, with the reasons, and which ones you could help to remove](docs/limits.md)**

Something breaks? [Tell us](../../issues), without keys or addresses.

## What is where

| Folder | What is in it |
|---|---|
| `studio/` | the tools that make, check and record reels |
| `night/` | the night run, its lock, and the small jobs in the background |
| `cloud/` | the website, the rules in the database, the emails and the posting |
| `.claude/` | the director, six skills and seven agents. `.agents/` and `.codex/` are the same for Codex and Antigravity |
| `examples/` | five ways to build a film |
| `templates/` | what a new channel starts with |
| `setup/` | the setup |

Your own things (`brain/`, `reels/`, `voice/`, `own/`, `studio.json`, `channel.json`) are left out of git, so they never go up by accident.

**Tests:** `bash studio/tests/run.sh` · `python3 night/test_night.py` · `bash cloud/site-test/run.sh /tmp/pages` · `bash cloud/check.sh`

## Licence

MIT. Fonts under the SIL Open Font License (`studio/fonts/OFL.txt`), icons by Lucide (ISC), logos by Simple Icons (CC0); the logos belong to their owners. three.js under the MIT licence. Remotion is loaded only if a channel uses it, and has [its own licence](https://www.remotion.dev/license). NASA does not endorse this project. Not connected with Anthropic, OpenAI, Meta, Google, Supabase, Cloudflare or ElevenLabs.

You are responsible for what you publish: for its facts, its pictures, its music, and the rules of the apps.
