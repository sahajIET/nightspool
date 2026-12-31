#!/usr/bin/env python3
"""hear.py LANG file.wav ... : what a careful listener hears, in English (en) or Hindi/Hinglish (hi). Local, large model."""
import os, pathlib, subprocess, sys, numpy as np
from pywhispercpp.model import Model
def load(p): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(p), '-ac', '1', '-ar', '16000', '-af', 'apad=pad_dur=0.3', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'f4').copy()
def listener(): return Model(str(pathlib.Path.home()/'.cache/whisper-cpp/ggml-large-v3-turbo-q5_0.bin'), print_progress=False, print_realtime=False, redirect_whispercpp_logs_to=None if os.environ.get('LOUD') else os.devnull)
def hear(m, p, lang): return ' '.join(s.text.strip() for s in m.transcribe(load(p), language=lang, no_context=True)).strip()
if __name__ == '__main__':
    m = listener()
    for p in sys.argv[2:]: print(f'{pathlib.Path(p).stem}: {hear(m, p, sys.argv[1])}', flush=True)
