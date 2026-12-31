#!/usr/bin/env python3
"""webbox.py : the tool box for films made with web technology: Remotion, and any page with three.js, GSAP, SVG, canvas, CSS or Lottie. Everything lies on this Mac, so it also works at night without internet.
  webbox.py            is it there?        webbox.py setup      loads it once (about 500 MB). Needs Google Chrome
Remotion is free for one person and small companies: https://www.remotion.dev/license . The other libraries are free for everybody."""
import json, os, pathlib, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import config as C
BOX = C.TOP/'.envs/web'; CHROME = os.environ.get('STUDIO_CHROME') or '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'; REMOTION = '4.0.553'
LIBS = ['remotion', '@remotion/cli', '@remotion/transitions', '@remotion/shapes', '@remotion/paths', '@remotion/noise', '@remotion/three', '@remotion/lottie']
MORE = ['react@19', 'react-dom@19', '@react-three/fiber@9', 'puppeteer-core@24', 'three@0.188', 'gsap@3', 'animejs@4', 'd3@7', 'lottie-web@5', 'pixi.js@8', 'p5@1', 'roughjs@4', 'flubber@0.4']
ENV = dict(os.environ, PATH='/opt/homebrew/opt/node@22/bin:/opt/homebrew/bin:'+os.environ.get('PATH', '/usr/bin:/bin'), REMOTION_DISABLE_UPDATE_CHECK='1')
def there(): return (BOX/'node_modules/puppeteer-core').is_dir() and (BOX/'node_modules/@remotion/cli').is_dir()
def ready():
    if not there(): sys.exit('NO  the tool box for web films is not here yet: python3 studio/webbox.py setup')
    if not pathlib.Path(CHROME).exists(): sys.exit('NO  Google Chrome is missing: https://www.google.com/chrome')
def setup():
    BOX.mkdir(parents=True, exist_ok=True); (BOX/'package.json').write_text(json.dumps(dict(name='studio-web-films', private=True)))
    return subprocess.run(['npm', 'install', '--no-audit', '--no-fund', '--save-exact', '--legacy-peer-deps', *(f'{x}@{REMOTION}' for x in LIBS), *MORE], cwd=BOX, env=ENV).returncode
if __name__ == '__main__': sys.exit(setup()) if sys.argv[1:2] == ['setup'] else print('the tool box for web films is here' if there() else 'NO  not here yet: python3 studio/webbox.py setup')
