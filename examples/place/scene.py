"""place: one real place fills the screen and changes in front of us. One colour survives while everything else turns grey. The camera only moves closer."""
from film import *
BLUE = (96, 178, 255)


class Scene(Film):
    def __init__(s, root):
        super().__init__(root, hot={'blue', 'you', 'everybody'}); S, w, T = s.T.S, s.T.w, s.T
        s.t = dict(blue=w(2, 'blue'), every=S(3), person=w(3, 'person'), moon=w(4, 'moon'), nobody=w(4, 'nobody'), wave=w(5, 'wave'))
        s.plan([(0, s.wide, 'world', 'the whole picture, and a question', 'Photo: Apollo 8, 1968'), (S(2), s.dot, 'build', 'everything loses its colour except the Earth', 'Photo: Apollo 8, 1968'),
                (S(4), s.hills, 'photo', '', 'Photo: Apollo 8, 1968'), (S(5), s.back, 'build', 'the colour comes back, starting at the Earth', 'Photo: Apollo 8, 1968')])
        s.cue('boom', .02); s.cue('whoosh', S(2)-.1); s.cue('swell', s.t['blue']-.6, .6, dur=.6); s.cue('hit', s.t['person'], .6); s.cue('boom', s.t['nobody'], .7); s.cue('sparkle', s.t['wave'], .5)
        s.chord(0, ['D3', 'A3', 'F4'], 'D1', pad=1., pulse=.6); s.chord(s.t['blue'], ['Bb2', 'F3', 'D4'], 'Bb1', pad=1.2, keys=[('D5', .1), ('F5', .7)]); s.chord(S(4), ['D3', 'A3'], 'D1', pad=.7); s.chord(S(5), ['F3', 'C4', 'A4'], 'F1', pad=1.2, pulse=.8, keys=[('A4', .1), ('C5', .5), ('F5', .9)])
        s.covers = [lambda c: (s.still(c, 'earthrise', (.53, .5, 1.6), (.53, .5, 1.6), m=0, con=1.2), scrims(c, .7), headline(c, 9, [('FIND', ICE, 0), ('YOURSELF', BLUE, 0)], 380, 0, 99, size=260))]
    EARTH = (.566, .538)                                              # where the blue thing is in the photo: look it up once
    def grey(s, c, A, B, r, m=None):                                # the photo in grey, and a soft hole of radius r in which the colour lives on
        at, k = s.still(c, 'earthrise', A, B, m, sat=.0, con=1.25, bri=-.10, tint=(.96, 1., 1.05)); q = at(*s.EARTH)
        c.saveLayer(None, None); s.still(c, 'earthrise', A, B, m, sat=1.5, con=1.2); c.drawPaint(skia.Paint(BlendMode=skia.BlendMode.kDstIn, Shader=skia.GradientShader.MakeRadial(q, max(2, r), [0xFFFFFFFF, 0xFFFFFFFF, 0x00FFFFFF], [0, .75, 1]))); c.restore(); return q
    def wide(s, c, t): s.still(c, 'earthrise', (.5, .5, 1.0), (.5, .45, 1.12), con=1.15); scrims(c, .7); headline(c, t, [('CAN YOU', ICE, .05), ('FIND YOU?', BLUE, .2)], 300, 0, s.b, size=230)
    def dot(s, c, t):
        q = s.grey(c, (.5, .45, 1.12), (.545, .53, 2.0), lerp(1500, 420, io(seg(t, s.a, 1.2)))); scrims(c, .6); a = out3(seg(t, s.t['blue'], .4)); c.drawCircle(q, 330+60*(1-a), skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=3, Color=col(BLUE, .8*a)))
        headline(c, t, [('EVERY', ICE, s.t['every']), ('PERSON', BLUE, s.t['person'])], 280, s.t['every']-.05, s.b, size=230)
    def hills(s, c, t): s.still(c, 'earthrise', (.42, .97, 2.1), (.56, .97, 2.3), m=s.p(), sat=0, con=1.3, bri=-.06); scrims(c, .7); headline(c, t, [('NOBODY', ICE, s.t['nobody'])], 330, s.t['nobody']-.05, s.b, size=270)
    def back(s, c, t): s.grey(c, (.545, .53, 1.8), (.5, .5, 1.0), lerp(380, 2300, io(seg(t, s.a+.2, 1.6))), m=io(s.p())); scrims(c, .7); headline(c, t, [('WAVE', BLUE, s.t['wave'])], 330, s.t['wave']-.05, s.b, size=300)
