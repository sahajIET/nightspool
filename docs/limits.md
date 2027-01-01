# What it cannot do yet

Every limit we know of, the reason for it, and whether somebody can change it. Checked in January 2027. Is something missing or no longer true? [Tell us](../../../issues).

**Who can change it:** 🟢 anybody who can program · 🟡 somebody has to try it · 🔴 only the company behind it

## Set by the apps

| Limit | Why | |
|---|---|---|
| **Instagram: you do not get the whole music library** | Instagram gives programs only music that is, in Meta's words, ["authorized for third party use"](https://developers.facebook.com/documentation/instagram-platform/content-publishing/audio-api), and it "may vary from what appears in the native app". The contracts with the music labels are for people inside the app. When we asked, the trending list had 25 songs: 10 trending ones and 15 from Meta's free library. A search for well-known songs found none of them, only songs from the free library | 🔴 |
| The studio looks only through the trending list, not through the free library | A search by mood would work, but nobody has built it. Songs from the free library are not trending, so they bring hardly any new viewers | 🟢 |
| Songs need a certain kind of key | Meta offers music only with a key made through *Facebook Login*, for a business or creator account with a connected Page. With the simpler Instagram key everything else works | 🔴 |
| **YouTube: no songs from the Shorts library** | YouTube's interface has no field for a song. Your film brings its own music | 🔴 |
| The first comment is written, but you pin it yourself | We found no way to pin a comment through either interface. The email after each post reminds you | 🔴 |
| Only Instagram and YouTube | TikTok, Facebook and others are not built | 🟢 |

**Want a song from the app?** Leave Instagram switched off under *Settings, Posting*. At the posting time you get an email with the film and all texts, and you post by hand, with any song the app offers you.

## Your computer

| Limit | Why | |
|---|---|---|
| **Only for Macs with an Apple chip, macOS 15 or newer** | Four parts are made for it: the voice runs on the graphics chip (MLX), the lock at night is the one of macOS (Seatbelt), the keys lie in the Keychain, and the alarm is launchd. Each has a counterpart on Linux and Windows | 🟢 |
| One reel at a time, one channel after the other | The voice model needs about 7 GB of memory, and a Mac with 8 GB has to manage | 🟢 |
| The Mac must be awake and plugged in at night | The reels are made on it. Posting does not need it: that runs in your cloud | |

## Languages

| Limit | Why | |
|---|---|---|
| **The cloned voice and ElevenLabs are checked and timed in English only** | The program that listens to every take and finds the time of every word is set to English (`studio/assemble.py`). If you speak your reels yourself, English, German, Spanish, French, Hindi, Portuguese and Italian are heard (`studio/recorded.py`) | 🟢 |
| First lines are scored for English | The list of worn phrases and strong openings is English (`studio/words.py`) | 🟢 |
| The website and the emails are in English | Nobody has translated them | 🟢 |

## Not tried enough

| | | |
|---|---|---|
| Codex | The lock was tried with every door, a whole night was not | 🟡 |
| Antigravity | Written after its documentation, not tried yet | 🟡 |
| ElevenLabs | Tested with invented answers, not with a real key | 🟡 |
| Setup on a fresh Mac, moving in with an existing channel | Tried with tests, not yet by many people | 🟡 |
| Learning | It needs at least five reels with numbers, and small numbers can fool everybody. It does not promise views | 🟡 |

## Free plans

| Limit | Why |
|---|---|
| A film may have up to 50 MB, and all films together 1 GB | The free plan of Supabase. A bigger film is pressed a little; posted films leave the shelf after two days and stay on your Mac |
| One or two channels | More need a paid plan at Supabase, sooner or later |
| One reel uses a good part of a day's share of your helper | It reads sources, writes, draws and checks. If the share is used up, it waits and goes on |

## What no program takes off you

The facts are checked by a helper that can be wrong. You are responsible for what you publish: facts, pictures, music, and the rules of the apps. That is why nothing goes out without your yes.
