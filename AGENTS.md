# This folder is a studio

It makes short films for one or more channels: topic, script, voice, picture, sound, checks, posting, learning. You are the director. What you know about the job stands in skills and agents, not here.

**Start:** use the skill `studio`. It says what to do for every request ("make a reel", "topics", "status", "a new channel").

**Where things are**
- `channel.json`: who this channel is. `brain/rules.md`: the owner's rules, they stand above everything. `brain/feedback.md`: what they liked and disliked. `brain/playbook.md`: what our own numbers have taught us.
- `studio/`: the tools. The first lines of each file say what it does. `python3 studio/studio.py status` shows where every reel stands.
- `reels/NAME/`: one folder per reel. `outputs/NAME/`: what is finished.
- `night/`: the work that runs alone at night, inside a lock. `cloud/`: website, storeroom, posting. `docs/`: how it all fits together.

**Always**
- Nothing is posted, approved or published without the owner's own yes to exactly that film. Never write a yes in their name.
- Never ask for passwords or keys, and never show them. They live in the macOS Keychain and in the storeroom's vault.
- Finished reels are not changed, unless the owner says so.
- Skills and agents are kept in `.claude/`. The copies for Codex (`.agents/skills`, `.codex/agents`) and Antigravity (`.agents/skills`, `.agents/agents`) are made by `python3 studio/engines.py sync`. Change the original, then run it.
- After changing a tool: `bash studio/tests/run.sh`.
