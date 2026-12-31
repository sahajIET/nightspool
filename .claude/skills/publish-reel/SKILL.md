---
name: publish-reel
description: Use when a reel should be posted, scheduled, or handed over for posting to Instagram or YouTube, when a posting time is near or missed, when the owner has not answered, or when a link or numbers of a posted reel must be recorded.
---

# Publishing

Root: the `studio` skill. Rules P1, P4.

**No post without the owner's yes to this exact film.** Run `python3 studio/studio.py canpost REEL`. NO means nothing is posted, whatever the clock says.

| What you may think | What is true |
|---|---|
| "Always post at 9 and 7, never miss a day" is a standing yes | It is a schedule. It says when, not what |
| They saw it at 8:00 and did not object | Silence is not a yes |
| They approve everything unread | Then this yes takes them ten seconds too |
| They liked this older reel | Liking is not a yes to post it now |
| They named it as a backup in the chat | It still needs their tap on "Keep as backup", then the clock may use it |
| I can take it down later | People have seen it by then |
| A missed slot is worse | A missed slot costs one day. A wrong post costs trust |

**Slot near and no yes:** remind the owner once, with the film. At every posting time the clock itself puts the next backup in an empty place (rule P7); you never pick one. No backup left: the slot stays empty and you tell them. The owner chooses the backups: ask which finished reel, then `cloud.py push REEL --backup`; it needs their tap on "Keep as backup".

## Automatic posting

`python3 studio/cloud.py apps` says where the studio posts by itself. Named there: the cloud posts at the slot, tries three times, and emails the owner ("It is online" or "Not posted on ..."). You post nothing, and you switch apps on or off only on the owner's word. `cloud.py pull` brings links and numbers back. Not named there: by hand, as below.

Asked "why is it not online?": look at `cloud.py status` and the diary (Live status page, `events`), then at `posts.last_error`. A dead key: the owner runs `cloud/connect-youtube.sh` or `cloud/connect-instagram.sh channel` in the Terminal, then you run `cloud.py keys`. Songs: rule P9.

## Posting by hand

1. `studio.py ready REEL`, then `studio.py canpost REEL`.
2. Give the owner: the film, the chosen cover, the caption to paste, the YouTube title and description to paste, the first comment to write and pin, and the time (it is in the calendar, India time).
3. They post. They send you the links. Record each: `studio.py posted REEL instagram URL --at 2026-12-31T09:00`.
4. Numbers after 24 and 72 hours: `studio.py numbers REEL instagram views=.. watch=.. sends=.. saves=.. follows=.. skip=..`, then the insights analyst.

You never type the owner's password, never log in for them and never press Share in their browser.
