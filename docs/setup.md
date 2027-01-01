# From 0 to 100: your own studio

You go through eleven small stations. Each one says what you do, what you see when it worked, and what to do if not. You can stop after any of them; the setup goes on where it stopped.

| | Station | You need |
|---|---|---|
| **0** | [Check that you have everything](#0--check-that-you-have-everything) | |
| **10** | [Download the studio](#10--download-the-studio) | Terminal |
| **20** | [Start the setup](#20--start-the-setup) | Homebrew |
| **30** | [Choose who does the thinking](#30--choose-who-does-the-thinking) | Claude, ChatGPT or Google plan |
| **40** | [Load the tools and see a first film](#40--load-the-tools-and-see-a-first-film) | about 6 GB to download |
| **50** | [Your storeroom and your website](#50--your-storeroom-and-your-website) | Supabase, Cloudflare |
| **60** | [Emails, and logging in](#60--emails-and-logging-in) | Gmail |
| **70** | [Your channel](#70--your-channel) | an idea, or your existing channel |
| **80** | [Your voice](#80--your-voice) | five recordings |
| **90** | [YouTube, Instagram and the night](#90--youtube-instagram-and-the-night) | your accounts there. Can wait |
| **100** | [Your first reel goes out](#100--your-first-reel-goes-out) | |

After that: [using it every day](daily.md) · [something does not work](help.md) · [how it all fits together](how-it-works.md)

---

## 0 · Check that you have everything

- [ ] **A Mac with an Apple chip** (M1 or newer). Apple menu, *About This Mac*: it says "Apple M..."
- [ ] **macOS 15 or newer**, on the same page
- [ ] **8 GB of memory** (16 is nicer) and **about 20 GB of free space**
- [ ] **A plan or key for one of these:** [Claude](https://claude.com/pricing), ChatGPT (for Codex), or Google (for Antigravity)

These accounts are free, and the setup opens the right pages when it needs them: Supabase, Cloudflare, and a Gmail. A new Gmail only for the studio is best.

**What it costs:** only the plan of your helper, and ElevenLabs if you choose that voice. The rest runs in free plans.

## 10 · Download the studio

1. Press `Cmd` and `Space`, write **Terminal**, press Enter. A window for text opens.
2. Copy these three lines into it, press Enter:

```
git clone https://github.com/sahajIET/nightspool.git my-studio
cd my-studio
./setup.sh
```

**It worked if** you see `--- 1 of 16: Which voice`.

**If the Mac asks to install "command line developer tools"**, say yes, wait until it is done, and copy the lines again.

> Every time you come back later: open Terminal, write `cd my-studio`, Enter.

## 20 · Start the setup

The setup asks one thing at a time. Where something stands in `[brackets]`, Enter takes it.

1. **Which voice?** `1` is your own voice, made on your Mac, free. `2` is ElevenLabs. You can change it later.
2. It looks at your Mac and installs small tools. If it asks for **Homebrew**: open [brew.sh](https://brew.sh), copy the one line there into the Terminal, wait, then `./setup.sh` again.

**It worked if** you see `ok    Your Mac` and `ok    Small tools`.

## 30 · Choose who does the thinking

`1` Claude Code, `2` Codex, `3` Antigravity. This is the helper that finds topics, checks facts, writes and builds. It runs on your Mac with your own plan.

Not installed yet? The setup shows you the page. For Claude Code it is one line: `curl -fsSL https://claude.ai/install.sh | bash`. Then `./setup.sh` again. Your browser opens once so that you sign in.

**It worked if** you see `ok    Who does the thinking`.

*Not sure which?* Claude Code has made reels here for many nights. Codex and Antigravity are [newer in this studio](daily.md#another-helper).

## 40 · Load the tools and see a first film

1. Wait while the tools for film and voice are loaded, about 6 GB. Keep the Mac open. If the line breaks, `./setup.sh` goes on where it stopped.
2. Say **yes** to the example film. It is made from free NASA pictures on your own Mac, without any account.

**It worked if** a small film about the Moon opens. Now you know that your Mac can do it. (`outputs/example.mp4`)

## 50 · Your storeroom and your website

**Supabase** keeps your topics, reels and calendar. **Cloudflare** shows your private website.

1. Your browser opens Supabase: make a free account, allow the login. Back in the Terminal, press Enter for the name, choose the place nearest to you, say yes.
2. Your browser opens Cloudflare: make a free account, click *Allow*. Choose a name for your address.

**It worked if** you see an address like `https://nightspool.YOURNAME.workers.dev`. It is your website. Save it on your phone.

## 60 · Emails, and logging in

Login codes and "your reel is ready" come from a Gmail of yours. Google gives programs a password of their own for that, so your real password stays yours:

1. Open [myaccount.google.com](https://myaccount.google.com), logged in as that Gmail. **Security**, turn on **2-Step Verification**
2. Open [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords), write `studio`, click **Create**
3. Copy the 16 letters, paste them into the Terminal, press Enter. *Nothing appears while you paste. That is normal*
4. Then write **your own** email address and first name. With this address you log in

**It worked if** you open your website, write your address, and a code arrives. You are in.

## 70 · Your channel

Name, what it is about, language, who watches it, time zone. All of it can be changed later. Then it asks: **do you make reels already?**

- **1, no.** Your channel gets a look of its own later: you choose from three real samples.
- **2, yes, make reels in my style.** Give it the folder of your channel. [What happens then](#you-make-reels-already)
- **3, yes, and I go on making them.** You drop your films into a folder; the studio does the rest.

**It worked if** your channel appears on your website.

## 80 · Your voice

1. Record five short clips on your phone, 10 to 15 seconds each, in a quiet room: `calm`, `told`, `hook`, `asks`, `close`. What to say and how: `voice/recording-guide.md`
2. Put them into the folder `voice/recordings`, press Enter

**It worked if** you see `ok    Your voice`. The recordings never leave your Mac.

With ElevenLabs you enter your key here instead, and choose a voice you have there or clone one (their Starter plan or higher). No recordings today? Press Enter; later it is `./setup.sh voice`.

It also asks for the **tools for more styles** (Remotion and films made as web pages, about 500 MB). Say no if you are not sure; `./setup.sh styles` loads them any time.

## 90 · YouTube, Instagram and the night

**All of this can wait.** Without it the studio makes your reels, and you post them by hand. Later: `./setup.sh apps`.

### YouTube

| | |
|---|---|
| 1 | Open [console.cloud.google.com](https://console.cloud.google.com), logged in with the account **of your channel**. Make a project, any name |
| 2 | Search for **YouTube Data API v3**, click *Enable*. The same for **YouTube Analytics API** |
| 3 | Open [Google Auth Platform](https://console.cloud.google.com/auth/overview), click *Get started*. App name: any. If it asks who uses it, choose the use for yourself, otherwise *External* |
| 4 | Under **Audience**: if it says *Testing*, click **Publish app**. *Important: in "Testing", Google ends the key after 7 days* |
| 5 | Under **Clients**: *Create client*, type **Desktop app**, then **Download JSON** |
| 6 | Say yes in the setup. Your browser opens: choose your channel. If Google warns that the app is not verified, it is your own app: *Advanced*, *Go to ...*. Tick every box, *Continue* |

**It worked if** the Terminal says `It works. Connected to: YOUR CHANNEL`. Films go up as **private** and become public at their time, after your yes.

### Instagram

Your account must be **Creator** or **Business** (Instagram app: Settings, *Account type and tools*).

| | |
|---|---|
| 1 | Open [developers.facebook.com](https://developers.facebook.com), log in with your normal Facebook login, *Create app*. A business portfolio is needed; it is free and can be made on the way |
| 2 | Choose the use case **Manage messaging & content on Instagram**, then the tab with the **unified login** |
| 3 | Add your Instagram account there. Then accept it on instagram.com: *Settings, Website permissions, Apps and websites, Tester invites* |
| 4 | Click **Generate token**, copy it |
| 5 | Say yes in the setup and paste it. *Nothing appears while you paste* |

**It worked if** the Terminal names your account. These pages of Google and Meta change now and then. If something looks different, ask your helper in this folder; it knows what the key must be able to do.

### The night

- **The heartbeat** tells your website that your Mac is awake. Say yes.
- **The night run** makes reels while you sleep, with your own plan. You can say no now and `bash night/switch.sh on` later. Once it is set up, the switch **Night run** on the website (Settings) turns it on and off. The Mac must stay open and plugged in.

## 100 · Your first reel goes out

1. In the Terminal, in your folder, open your helper: `claude`, `codex` or `agy`
2. Write: **find a look for this channel**. You see three real samples and choose one
3. Write: **make a reel about** and your topic. Or: **show me topics**
4. When it is ready, it is on your website. Watch it, choose a cover, tap **Approve**
5. In **Settings**, set your first posting day and switch on posting

**It worked if** the calendar shows your reel with a time. At that time it goes out by itself, and an email brings you the links.

That is 100. How to get the most out of it every day: **[daily.md](daily.md)**.

---

## You make reels already

You do not start from zero. Answer `2` or `3` at station 70, or later `./setup.sh moving`.

### The studio makes reels in your style

Give it the folder of your channel, in whatever order it is. It finds your rules and style guide, fonts, colours, logos, skills and agents, templates (Remotion, HyperFrames, web pages, Python), voice samples and finished reels, and copies them into `own/`. Your files stay as they are, and nothing that looks like a key or password is copied. It measures your reels: how long they are, how often a new picture comes, light, colours, loudness.

Then write to your helper: **take over my channel**. It writes your rules down in your words, asks at most three questions, makes ten seconds of one of your reels again and puts both side by side. When you say "that is my channel", it starts.

- Your limits count, not the usual ones: length, number of words, pace, the goodbye at the end. They stand in `brain/style.json` under `limits`
- You speak every reel yourself, or your reels have no voice at all? Both work (`voice`: `recorded` or `none`)
- Your own template keeps making your films: `own/make.sh` calls it
- After Effects, Premiere, CapCut and others need a person at the screen. For these use the second way

### You make the films, the studio does the rest

Drop a film into `own/inbox`. After a few minutes it is on your website and waits for your yes. Then it is planned, posted on both apps, gets its first comment, and its numbers are read and compared.
```
own/inbox/dogs.mp4             the film, upright, up to 3 minutes
own/inbox/dogs.txt             its caption (or write it on the website)
own/inbox/dogs.jpg             its cover (or a picture out of the film)
own/inbox/dogs.youtube.txt     its YouTube texts (or the caption is used)
```
By hand: `python3 studio/bring.py FILM.mp4 --title "..."`. You can use both ways in one channel.

---

## All steps of the setup

`./setup.sh` does all of them. `./setup.sh check` only looks. One of them again: `./setup.sh STEP`. The newest version: `./setup.sh update`.

| Step | What happens |
|---|---|
| `speaker` | which voice you want |
| `mac` `tools` | looks at your Mac, installs ffmpeg, uv, Supabase and Node with Homebrew |
| `helper` | Claude Code, Codex or Antigravity |
| `boxes` | the tools for film and voice, and their models |
| `demo` | the example film |
| `storeroom` | your Supabase project with the rules, the clock and the programs |
| `website` | your private website on Cloudflare |
| `mail` `person` | the Gmail that sends codes, and who logs in |
| `channel` `moving` | your channel, and what you bring along |
| `voice` `styles` | your voice, and the tools for Remotion and web page films |
| `apps` | YouTube and Instagram |
| `jobs` | heartbeat, replies, night run |
