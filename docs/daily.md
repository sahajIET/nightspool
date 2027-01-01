# Using it every day

You need about five minutes a day. The rest happens while you sleep.

## A normal day

| When | What happens | What you do |
|---|---|---|
| Evening | Your Mac looks for topics and picks the best ones for the free places in your calendar | Leave the Mac open and plugged in. If you like, choose a topic yourself: website, **Topics** |
| Night | It checks facts, writes, speaks, draws, and checks its own film | Sleep |
| Morning | An email: your reel is ready | Watch it on your phone. **Approve**, **Change** (say what), or **Skip** |
| At your times | The reel goes out on Instagram and YouTube, with its first comment | Answer comments under **Comments**. Suggestions stand there already |
| After 1 and 3 days | The numbers come in | Look at **Results** |

Nothing goes out without your yes. If you do nothing, nothing is posted.

## What to write to your helper

Open Terminal, `cd my-studio`, then `claude` (or `codex`, or `agy`). Write it in your own words, for example:

| You want | Write |
|---|---|
| to know where everything stands | show me what is ready |
| ideas | show me topics for Friday |
| a reel now | make a reel about why bread has holes |
| a change | the first line is too slow, make it a question |
| to say what you like | I like the camera in this one, keep that |
| a rule for ever | never use red letters |
| a look | find a look for this channel |
| to bring your own channel | take over my channel |
| a second channel | I want a new channel |
| to learn from numbers | what do our results say |
| help | why does it not work |

**Say what you do not like.** That is the fastest way to good reels. It writes your words down, and every reel after that follows them: what is about one channel (topics, look, voice, music) into `brain/rules.md` of that channel, what is about how you work into `rules.md` at the top, for all your channels.

## Your first week

1. **Day 1:** choose a look, make one reel by day, watch how it is done. Say what you would change.
2. **Day 2 and 3:** one reel a day. Repeat what you liked. By then the rules sound like you.
3. **Day 4:** set the night up once on your Mac: `bash night/switch.sh on`, and set your times in the calendar. From then on you turn it on and off on the website, under **Settings, Night run**.
4. **From then on:** keep three or four approved reels in the calendar, so that a bad night never leaves a hole. Extra ones become **spare reels**.
5. **From the fifth reel with numbers on** the studio tries one change at a time by itself, and keeps what works. **Brain** and **Results** show what it is trying; you can stop it there.

## The website

| Page | For what |
|---|---|
| **Today** | what needs you, the next reel, and how far the others are |
| **Reels** | watch, choose a cover, approve. On the page of a reel you also read and edit every text that goes out with it |
| **Topics** | ideas with a score. Tap to choose, or write your own |
| **Calendar** | 1 to 5 reels a day, your times. Drag reels to other days |
| **Comments** | suggested answers. The studio can answer the first ones by itself if you switch that on |
| **Results** | what worked, and what the studio is learning |
| **Settings** | **Night run** on and off, when it starts, the first posting day, voice, songs, automatic replies. All off at first |
| **Live status** | a light for every part |

## More channels

Write **I want a new channel**. Every channel has its own folder, rules, voice, keys and look. What they share is the tools, the skills and `rules.md`, your rules for every channel.

**Where to open your helper:** in the folder of a channel to work on that channel, in the folder of the studio for everything else. The skills are there in both, and the folder decides which channel is meant.

Nothing of one channel's look goes into another unless you say so. One Mac makes reels for one channel at a time; the others wait for their turn.

## Partners

Under **Partners** you invite somebody by email and write their share. They get one code. You decide who must approve: one yes, the majority, or everyone. The shares are a record; the website moves no money.

Somebody invited you? On your own website: **Join with a code**. The channel appears next to yours. Nothing is copied: your website talks to their storeroom.

### The superadmin

Nightspool has one superadmin: the person who made it, recognised by an email address of which only a fingerprint stands in the rules. **It matters only if you invite this person.** Then they join as an admin like everybody else, and have a switch of their own. While it is on, their yes alone is enough for a reel in that channel, also when your rule says "everyone", and a no of others does not stop it.
- It works only in channels you invited them to. They see nothing else, and have no right over people, shares or rules.
- The history under *Live status* says "said yes as superadmin" each time.
- You do not want this? Do not invite them, or take it out: in `cloud/supabase/migrations/*_superadmin_everywhere.sql` replace the fingerprint by any other text before you run the setup.

## Another voice

Under **Settings, Voice** you switch between your own voice on the Mac and ElevenLabs. The next reel speaks with it; one reel never speaks with two voices.

| | Your voice on this Mac (VoxCPM2) | ElevenLabs |
|---|---|---|
| Costs | nothing | their price per letter |
| You need | five recordings of 10 to 15 seconds | an account and a key; a voice there, or one to two minutes of recordings to clone (Starter plan or higher) |
| Your recordings | never leave the Mac | are sent to ElevenLabs once, only if you clone there |
| Command | `./setup.sh voice` | `bash studio/connect-elevenlabs.sh` |

Only clone your own voice, or that of somebody who has clearly allowed it. The studio talks to ElevenLabs with a small program of its own, so your helper never sees that key.

## Another helper

All three read the same front page (`AGENTS.md`), the same skills and the same seven agents. Change your mind at any time: `python3 studio/engines.py use codex`. The next night works with the new one.

| | Claude Code | Codex | Antigravity |
|---|---|---|---|
| By day, in this folder | `claude` | `codex` | `agy`, or the app |
| At night | tried for many nights | its lock was tried with every door; a whole night was not | written after its documentation, not tried yet |
| Its limits on your website | yes | yes, asked the official way; not seen with an account yet | yes, after its documentation; not with a Gemini API key |

The studio starts the helper on **your** Mac, signed in by **you**. It never sees, stores or passes on your login. This is a tool you run for yourself. If you want to offer it to others as a service, use an API key and read the terms of your helper first.

## Is it safe?

- **At night the helper works inside a lock** (`night/settings.json`). It writes only in the folders of your reels and reaches only sites with free footage. Your passwords, keys, documents, pictures and messages stay shut. Every night starts by trying each door; one open door, and nothing starts.
- **Keys** lie in your Mac's Keychain and in the vault of your own Supabase project. Never in a file, never in the chat.
- **The database itself** refuses to post a film without the yes it needs.
- **Films, photos and sounds** must be free for a channel that earns money. The studio reads the licence on the page of the source; you are responsible for what you publish.
