---
name: package-reel
description: Use when a reel needs its Instagram caption, YouTube title or description, covers, hashtags, credits, or the message that hands it to the owner.
---

# Packaging a reel

Root: the `studio` skill. Rules K1 to K3, P3.

Four files in `reels/REEL/` (finish.sh copies them to `outputs/REEL/`). `studio/shape/` shows the form of each.

All texts are written in the channel's `language` (`channel.json`).

**caption.txt**, in this order:
1. First line, under 125 characters: something to do or send, or the surprise. It is not the reel's first spoken line.
2. The story in 3 or 4 short sentences, with one true detail that is not in the reel.
3. `Sources:` names. `Film and photos:` names.
4. Three hashtags about the topic.
Check: `python3 studio/words.py caption reels/REEL/caption.txt`

**youtube.txt**, with these headings: `TITLE`, `SPARE TITLE (if the first one does badly)`, `DESCRIPTION` (first line: the sentence `description_first` of `channel.json`, then the question, the answer in two sentences, sources, film and photos, the same three hashtags), `FIRST COMMENT` (a question about this story with one emoji that fits it, like `... pick up the phone? 📞`, then exactly the sentence `first_comment_end` of `channel.json`; the cloud turns that last sentence into the right words for each app). The film is the same for both apps (K4). Title under 60 characters, the familiar word first.
Check: `python3 studio/words.py title "TITLE" --cover "COVER WORDS"`. Title and cover never say the same words.

**Covers**: three really different ideas (a face or object; a big word; the surprise), two to four words each, readable at thumbnail size, between y 260 and 1660. Look at them at 270 pixels wide and put the best first.

**credits.md**: every clip, photo and recording with link, maker and the licence words from its page; what was changed; every fact with its source. A CC BY name also goes into the caption.

**Message to the owner**: the film, the three covers with your pick, caption and title, and at most one thing they need to know about the story or a licence. The message is about the reel, not about how it was produced.

The caption repeats no fact that the fact checker has not passed. A new detail goes to the fact checker first.
