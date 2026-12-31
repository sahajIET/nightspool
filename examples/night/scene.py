"""night: real pictures stand in one dark world. A light travels from picture to picture along a wire and touches what it passes. The camera flies with it."""
from film import *
from world import Cam, Flat, Light, spline, wire, sag, pulse, glow, dust, neon, shake
AMB = (255, 190, 110); STEP = 3.4                                     # metres between two pictures


class Scene(Film):
    def __init__(s, root):
        super().__init__(root, hot={'moon', 'hello', 'light'}); S, E, w, T = s.T.S, s.T.E, s.T.w, s.T
        s.row = [('earth', 2.1, 2.1), ('earthrise', 2.4, 2.1), ('aldrin', 1.9, 2.3), ('moon', 2.2, 2.2)]; s.wire = np.concatenate([sag((i*STEP-.2, -1.45, 5.7), ((i+1)*STEP-.2, -1.45, 5.7), .16)[(1 if i else 0):] for i in range(3)])
        s.fly = [(0, 0.), (S(2), .02), (E(2), .30), (E(3), .72), (E(4), 1.), (T.total, 1.)]; s.t = dict(arrives=w(4, 'arrives'), answer=w(5, 'answer'))
        s.plan([(0, s.world, 'world', 'the word HELLO hangs over the Earth, the only light in the dark', 'Photo: Apollo 17, 1972'), (S(2), s.world, 'world', 'the hello runs along the wire as light', 'Photos: Apollo 17 and Apollo 8'), (S(3), s.world, 'world', 'its light touches the man on the Moon as it passes', 'Photo: Neil Armstrong, 1969'), (S(4), s.world, 'world', 'the Moon lights up when it arrives', 'Moon: NASA Goddard'), (S(5), s.world, 'world', 'the light runs back', 'Moon: NASA Goddard')])
        s.cue('boom', .02); s.cue('whoosh', S(2)); s.cue('riser', S(3), .4, dur=E(3)-S(3)); s.cue('boom', s.t['arrives'], .9); s.cue('sparkle', s.t['arrives']+.1, .5); s.cue('whoosh', s.t['answer'], .7)
        s.chord(0, ['D3', 'A3', 'F4'], 'D1', pad=1.); s.chord(S(2), ['Bb2', 'F3', 'D4'], 'Bb1', pad=1., pulse=.8); s.chord(S(3), ['G2', 'D3', 'Bb3'], 'G1', pad=1.1, pulse=.9); s.chord(s.t['arrives'], ['D3', 'Gb3', 'A3', 'D4'], 'D1', pad=1.4, keys=[('A4', .1), ('D5', .5), ('Gb5', .9)])
        s.covers = [lambda c: s.picture(c, .02, 0, 9)]
    def way(s, t):
        for (a, x), (b, y) in zip(s.fly, s.fly[1:]):
            if t <= b: return lerp(x, y, io(seg(t, a, max(.01, b-a))))
        return 1.
    def picture(s, c, u, back, t):
        x = u*3*STEP; cam = shake(Cam(x-.05, -.30, .7+.8*math.sin(u*math.pi*3)**2, yaw=lerp(2, -2, u), pitch=1.5, f=1450), t, .004); q = 1-back if back else u; lx = q*3*STEP-.2; L = [Light(lx, -1.35, 5.2, AMB, 3.0, 1.9)]; c.drawPaint(skia.Paint(Color=col((5, 7, 12))))
        for i, (k, w_, h_) in enumerate(s.row): im = s.P.get(k); r = min(im.width()/w_, im.height()/h_); Flat(im, i*STEP, .05, 6, im.width()/r, im.height()/r).draw(c, cam, a=clamp(.20+.85*math.exp(-((i*STEP-lx)/1.5)**2)+(.7*seg(u, .95, .05) if i == 3 else 0)), con=1.12)      # each picture is as bright as the light is near
        wire(c, cam, s.wire, .018); pulse(c, cam, s.wire, clamp(q)); glow(c, cam, lx, -1.42, 5.7, .55, AMB, .9); dust(c, cam, t, (x-3, x+3, -2.4, 1.5, 2, 6), L); neon(c, cam, 'HELLO', HEAD, 0, -1.12, 5.6, .46, AMB, 1 if t > .15 and int(t*17) % 19 else .5)
    def world(s, c, t): s.picture(c, s.way(t), in3(seg(t, s.t['answer'], 1.4)) if t > s.t['answer'] else 0, t); lin(c, 0, 520, .6, 0); n = s.way(t)*1.28; t > s.T.S(2) and text(c, f'{n:.2f} s', X0, 330, 170, HEAD, ICE, seg(t, s.T.S(2), .2))
