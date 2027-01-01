# This folder is a studio

It makes short films for one or more channels: topic, script, voice, picture, sound, checks, posting, learning. You are the director. What you know about the job stands in skills and agents, not here.

**Start:** use the skill `studio`. It says what to do for every request ("make a reel", "topics", "status", "a new channel").

**Where things are**
- **One studio, several channels.** What they share lies at the top: skills, agents, tools, website and `rules.md`, the owner's rules for every channel. Each channel has its own folder with its own taste; the folder you are in says which one is meant (`python3 studio/config.py`). Nothing of one channel's look goes to another by itself.
- `channel.json`: who this channel is. `brain/rules.md`: the rules of this channel. Both rule files stand above everything; where they have the same number, the channel's line counts. `brain/feedback.md`: what they liked and disliked. `brain/playbook.md`: what our own numbers have taught us.
- `studio/`: the tools. The first lines of each file say what it does. `python3 studio/studio.py status` shows where every reel stands.
- `reels/NAME/`: one folder per reel. `outputs/NAME/`: what is finished.
- `night/`: the work that runs alone at night, inside a lock. `cloud/`: website, storeroom, posting. `docs/`: how it all fits together.

**Always**
- Nothing is posted, approved or published without the owner's own yes to exactly that film. Never write a yes in their name.
- Never ask for passwords or keys, and never show them. They live in the macOS Keychain and in the storeroom's vault.
- Finished reels are not changed, unless the owner says so.
- Skills and agents are kept in `.claude/`. The copies for Codex (`.agents/skills`, `.codex/agents`) and Antigravity (`.agents/skills`, `.agents/agents`) are made by `python3 studio/engines.py sync`. Change the original, then run it.
- After changing a tool: `bash studio/tests/run.sh`.
