#!/usr/bin/env python3
"""booth.py REEL : records the voice of a reel and listens to it when the studio works locked at night. Inside the lock the graphics chip is shut, so this only leaves a note;
night/night.py, outside the lock, checks the note, runs speak.py and assemble.py for exactly this reel and answers with what they printed. Only new or changed passages are recorded, so run it again after every change to the words or to audio/pick.json."""
import json, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import config
R = config.ROOT/'reels'/pathlib.Path(sys.argv[1]).name; A = R/'audio'; ask, ans = A/'voice.ask', A/'voice.answer'
if not (R/'script.json').exists(): sys.exit(f'NO  {R.name} has no script.json')
ans.unlink(missing_ok=True); ask.write_text(R.name); t0 = time.time()
while not ans.exists():
    if time.time()-t0 > 3300: ask.unlink(missing_ok=True); sys.exit('NO  nobody answered from the voice booth')
    time.sleep(3)
time.sleep(.3); d = json.loads(ans.read_text()); print(d['log']); sys.exit(0 if d['ok'] else 'NO  '+d['why'])
