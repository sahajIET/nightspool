# Rules of {NAME}

The owner's decisions. A checker names the rule by number. New feedback from the owner is added here the same day, with the date and in their own words. Only the owner changes a rule.

## The owner decides
- **P1** Nothing is posted without the owner's yes to that exact film. A schedule, an earlier yes or silence is not a yes. `studio.py canpost` must say YES.
- **P2** Finished reels are never changed. Feedback on a finished reel counts for the next one, unless the owner says "change it".
- **P3** Captions, files and messages are about the story, not about how the reel was made. Never write a false claim about it.
- **P4** 95 of 100 is good enough to show and to post. Small things are noted and not repaired. Only a stopper holds a reel back: a wrong fact, a picture we may not use, a voice that cannot be understood, a broken file.
- **P5** Problems are found early, while they are cheap: script and look before the voice, stills before the full film. After the full film there is one repair round at most.
- **P6** The bar of 95 is for mistakes. It never excuses a plain film: imagination has its own check, the art director, and comes first.
- **P7** The backup reel is for every posting time. When no approved reel is ready, the oldest approved backup goes out, once.
- **P8** The calendar is the owner's. Nobody else moves reels. When enough reels are planned (`channels.stock`), the night makes no new ones.
- **P9** Trending songs, only on Instagram: the switch is the owner's, off at first. A song is added only after the owner's own tap.
- **P10** YouTube films go up in advance as private; they become public at their posting time, after the yes is asked for again.
- **P11** Automatic replies: the switch is the owner's, off at first. Criticism, doubts, private things and spam always wait for a person.
- **P12** Our own first comment goes under every reel: a question about the story, then where to follow. The owner pins it.
- **P13** Never tell a number of reels or minutes that was not learned from real nights (`studio/capacity.py`).

## Topic
- **T1** {TOPICS}. Not a niche puzzle only experts care about.
- **T2** Tie it to the calendar when there is an honest link. It must still work a year later.
- **T3** Real film or photos must exist for most of it, free for a channel that earns money.
- **T4** No forced comparison to make it "about the viewer".
- **T5** The owner chooses. If they sleep, the top-scored topics are made and still need approval.
- **T6** Every list is a mix: one or two for the date the reel goes out, one or two trending in this field that week, the rest for any day. Never a forced link or an invented trend.
- **T7** A topic can be saved for later and chosen on another day. A saved topic is not offered again and never taken by itself.

## Script
- **S1** One question, three or four steps, one answer. Cut every fact that does not answer the question. 120 to 150 words, up to 165; 45 to 65 seconds.
- **S2** Everyday words, short lines, one idea per line, so that a 12-year-old could retell it. Who did what to whom is clear at first hearing. A name or reference is explained in the same breath or left out.
- **S3** First line under 3 seconds, a claim or question about something familiar. First three words new in every reel.
- **S4** A second surprise near the middle. One moment people want to send to a certain friend.
- **S5** Last line: a full, creative sentence, new every time, that makes people want to follow.
- **S6** Dead silence only if the story needs it.
- **S7** No worn phrases, and no four words in a row from an earlier reel.
- **S8** Every fact has two sources, or one first-hand source. Legends are told as legends.
- **S9** Words are easy for the voice: no word the listener mishears.
- **S10** Hooked, no loose ends: every line makes the next one necessary, and everything the reel opens is closed before it ends.
- **S11** The first line is understood in one second by someone who knows nothing: a plain question or a plain statement, main point first. The clever turn comes in line 2, and the question stands on the screen from the first moment.

## Picture
- **V1** This channel has a look of its own. It stands in `brain/style.md` and `brain/style.json`, chosen by the owner from real samples. No reel is made before that.
- **V2** Nothing is taken from the look of another channel, unless the owner has said so in their own words (`python3 studio/style.py copy`).
- **V3** The same quality every day: a reel uses the ways of this channel. A new way is made only after the owner has said yes to one still picture of it.
- **V4** Every giant word stays readable; nothing covers a face; text inside the safe zone.
- **V5** The screen says what a picture is and when it was made if it is not from the event itself.
- **V6** The licence is read on the source's own page (`footage.py check`). "Credit given" is not a licence. TV news and agency photos are never used.

## Voice and sound
- **A1** The owner's own voice, natural and untreated. Style and pace follow the topic, passage by passage.
- **A2** Voice clearly on top but not loud: 13 to 14 dB over the background on average (12 to 15 is fine), never under 6 on any line.
- **A3** Music and effects are original or licence-free. The melody is new for each reel; the character stays the same.

## Package
- **K1** Caption, YouTube title with a spare, description, 3 covers, credits with every source and licence.
- **K2** 49 MB or less (`studio/size.json`). The storeroom takes nothing over 50 MB.
- **K3** Three hashtags about the topic; no #viral, #fyp.
- **K4** One film for Instagram and YouTube, no second version. Only the texts differ.
- **K5** Working files of older reels are deleted every day once the reel is on the website and approved. Script, scene, sources, checks and the finished film always stay.
