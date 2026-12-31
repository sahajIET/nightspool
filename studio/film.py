"""film.py : the frame every film needs, so that a scene.py holds only its own idea.

  from film import *
  class Scene(Film):
      def __init__(s, root):
          super().__init__(root, hot={'moon'})                 # hot: words that light up in the captions
          S, w = s.T.S, s.T.w                                   # S(2): when line 2 begins.  w(2, 'moon'): when that word is spoken. Every time in a film comes from the voice
          s.plan([(0, s.opening, 'world', 'what this picture itself shows', 'NASA, 1969'), (S(2), s.next, ...)])
          s.cue('boom', S(2)); s.chord(0, ['D3', 'A3', 'F4'], 'D1', pulse=.7)
      def opening(s, c, t): ...                                 # c: the canvas (skia, 1080 x 1920), t: seconds
Inside a shot: s.a and s.b (its beginning and end), s.p() (0 to 1 through it), s.move() (arrives fast, then drifts), s.still('photo', from, to) a camera move over a photo.
plan(): start, function, kind (world, space, build, data, clip, photo), what the picture itself shows, credit on the screen."""
from reel import *


class Film:
    def __init__(s, root, hot=(), hide=()):
        s.root = pathlib.Path(root); s.T = Timing(root); s.P = Photos(s.root/'assets/photos'); s.C = Clips(s.root/'assets/clips'); s.cap = Captions(s.T, hide=hide, hot=hot); s.cues, s.score, s.beds, s.covers, s.now, s.a, s.b, s.credit = [], [], [], [], 0, 0, 1, ''
    def plan(s, shots): s.shots = [(max(0, q[0]-(.06 if q[0] else 0)), *q[1:]) for q in shots]; s.ends = [q[0] for q in s.shots[1:]]+[s.T.total]
    def cue(s, kind, at, gain=1., **k): s.cues.append(dict(type=kind, t=round(max(0, at), 3), gain=gain, **k))
    def chord(s, at, notes, bass=None, **k): s.score.append(dict(t=round(max(0, at), 3), chord=notes, **({'bass': bass} if bass else {}), **k))      # flats, never sharps: Db4, Bb3
    def p(s): return clamp((s.now-s.a)/max(.01, s.b-s.a))
    def move(s, d=.6, k=.65): return k*out3(seg(s.now, s.a, d))+(1-k)*s.p()
    def still(s, c, key, A, B, m=None, **g): m = s.move() if m is None else m; return photo(c, s.P.get(key), *[lerp(x, y, m) for x, y in zip(A, B)], **g)      # A, B: (x, y, zoom), 0..1 of the photo
    def draw(s, c, t, f):
        i = max(k for k, q in enumerate(s.shots) if t >= q[0]-1e-6)
        if s.shots[i][1] is None: raise SystemExit('NO  the pictures of this reel are in film/: use studio/draw.py')
        s.now, s.a, s.b = t, s.shots[i][0], s.ends[i]; s.shots[i][1](c, t); vignette(c); s.cap.draw(c, t)
        if s.shots[i][4]: text(c, s.shots[i][4], X0, 1352, 28, LAB, ICE, .72, shadow=.7)
        grain(c, f)
