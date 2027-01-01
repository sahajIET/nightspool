# Something does not work

**First:** `./setup.sh check`. It says what is there and what is missing. **Live status** on your website has a light for every part.

**Then:** open your helper in the folder and write **why does it not work?** It can read everything here and repair most of it.

## While setting up

| You see | Do this |
|---|---|
| `Please run this first: xcode-select --install` | Copy that line into the Terminal, say yes in the window, wait, start again |
| `please install Homebrew first` | Open [brew.sh](https://brew.sh), copy the one line there, wait. At its end it shows two lines under *Next steps*: copy these too. Then `./setup.sh` |
| `only ... GB are free` | Free some space. Every reel needs room to work |
| `command not found: claude` | Close the Terminal, open it again. Still there: the installer printed the repair at its end |
| Supabase shows no keys | Open your project there: *Settings, API Keys*, create the new keys, then `./setup.sh storeroom` |
| Supabase refuses a new project | Its free plan has room for two active projects. Pause an old one |
| `Cloudflare gave no address` | Open dash.cloudflare.com, *Workers*, choose your free `workers.dev` name once, then `./setup.sh website` |
| `That was ... letters, it should be 16` | Copy the app password again, all 16 letters |
| Gmail did not accept it | Make the app password while logged in as **that** Gmail, not as another one |
| No code arrives | Look in Spam. Then `./setup.sh mail` again |
| `this is the channel ..., not ...` | You chose another Google account in the browser. Run it again, choose the one with your channel |
| `ATTENTION: Google ends this key in 7 days` | Google Auth Platform, *Audience*, **Publish app**. Then `bash cloud/connect-youtube.sh` again |
| `no voice yet` | The five recordings must lie in `voice/recordings`, named `calm`, `told`, `hook`, `asks`, `close` |

## Later

| What happens | Why, and what helps |
|---|---|
| No reel this morning | *Live status*, history: it says why. Mostly the Mac was closed or not plugged in, your plan was used up, or the calendar was full already |
| The night does not start | One door of the lock was open, or could not be tried. That is on purpose. The newest file in `night/logs` names the door; show it to your helper |
| A reel was not posted | It waits for a yes, or posting is off in **Settings**, or the first posting day has not come. *Today* says which |
| A post failed | An email and *Today* say so. Mostly the key has ended (next line). Then write to your helper: **the reel did not go out, please look** |
| Instagram or YouTube is red | The key has ended. `./setup.sh apps` makes a new one |
| `Asleep or off since ...`, a grey light | The Mac sleeps. Nothing is lost, it goes on when it wakes |
| Reels take too long | Close big programs. With 8 GB of memory the voice needs the Mac for itself |

## Good to know

- What the studio cannot do, and why: [limits.md](limits.md).
- The free plan of Supabase holds 1 GB of films and takes files up to 50 MB. Posted films are removed from it after two days; they stay on your Mac.
- How many reels fit into a night is **learned** from the reels your Mac has made. Until the first one is finished it says "not known yet".

## Stop, update, remove

| | |
|---|---|
| No new reels at night, but everything else goes on | On the website: **Settings, Night run**. A reel that is being made is finished first |
| A short break from everything | On the website: **Settings, Pause everything**. Nothing is made and nothing is posted |
| Stop everything | `bash night/switch.sh off; bash night/replies.sh off; bash night/pulse.sh off` |
| Get the newest version | `./setup.sh update`. Your channel, rules, keys and reels stay as they are |
| Remove it | Stop everything, delete the folder, and delete the projects at Supabase and Cloudflare |

Found a fault in the studio itself? Open an issue on GitHub. **Never paste a key, a password or your `studio.json` there.**
