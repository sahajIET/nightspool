"""record: a real measurement is drawn by a pen while the voice speaks, and the real thing answers in the same moment."""
from film import *
PEN = (255, 214, 120); NEAR, FAR = 363300, 405500                     # kilometres: the closest and the furthest point of an average month
km = lambda day: (NEAR+FAR)/2-(FAR-NEAR)/2*math.cos(day/27.55*2*math.pi)      # calculated from the Moon's path; with real data, read a file here


class Scene(Film):
    def __init__(s, root):
        super().__init__(root, hot={'moon', 'closer', 'away'}); S, E, w, T = s.T.S, s.T.E, s.T.w, s.T
        s.days = [(0, 13.8), (S(2), 13.8), (E(2), 20), (E(3), 27.55), (S(4), 27.55), (E(4), 41.3), (T.total, 55.1)]      # which day of the month each word stands for
        s.t = dict(closer=w(3, 'closer'), away=w(4, 'away'), three=w(5, 'three'))
        s.plan([(0, s.moon, 'world', 'the Moon grows and shrinks in front of us', 'Moon: NASA Goddard'), (S(2), s.paper, 'data', 'the pen draws how far away it is, the Moon follows the pen', 'Moon: NASA Goddard. Distance: calculated'), (S(5), s.ruler, 'build', 'three Earths fit between the two moons', 'Moon: NASA Goddard')])
        s.cue('boom', .02); s.cue('whoosh', S(2)-.1, .6); s.cue('boom', s.t['closer'], .8); s.cue('swell', S(4)-.2, .5, dur=.9); [s.cue('hit', s.t['three']+i*.16, .5) for i in range(3)]
        s.chord(0, ['D3', 'A3', 'F4'], 'D1', pad=1.); s.chord(S(3), ['Bb2', 'F3', 'D4'], 'Bb1', pad=1.2, pulse=.7); s.chord(S(4), ['G2', 'D3', 'Bb3'], 'G1', pad=.9); s.chord(S(5), ['F3', 'C4', 'A4'], 'F1', pad=1.2, pulse=.8, keys=[('C5', .1), ('A4', .5), ('F5', .9)])
        s.covers = [lambda c: (s.disc(c, 760, 900, 520), scrims(c, .6), headline(c, 9, [('IT GETS', ICE, 0), ('BIGGER', PEN, 0)], 330, 0, 99, size=260))]
    def day(s, t):
        for (a, x), (b, y) in zip(s.days, s.days[1:]):
            if t <= b: return lerp(x, y, io(seg(t, a, max(.01, b-a))))
        return s.days[-1][1]
    def disc(s, c, x, y, r, a=1.):                                    # the real Moon, cut out as a circle
        im = s.P.get('moon'); k = r/(.5*im.height()*.93); c.save(); c.clipPath(skia.Path.Circle(x, y, r), True); c.translate(x, y); c.scale(k, k); c.drawImage(im, -im.width()/2, -im.height()/2, skia.SamplingOptions(skia.CubicResampler.Mitchell()), skia.Paint(Alphaf=a, ColorFilter=grade(con=1.15))); c.restore()
    size = lambda s, d: 360*(NEAR/km(d))**3.2                         # the real difference is 12 percent; it is drawn stronger, and the label says so
    def sky(s, c): c.drawPaint(skia.Paint(Color=col((6, 8, 12)))); [c.drawCircle(x*W, y*H, .8+1.6*d*d, skia.Paint(AntiAlias=True, Color=col(ICE, .2+.5*d))) for x, y, d in __import__('reel')._fl]
    def moon(s, c, t): s.sky(c); s.disc(c, W/2, 900, 330+70*math.sin(t*1.9)); scrims(c, .7); headline(c, t, [('BIGGER', PEN, .1), ('TONIGHT?', ICE, .28)], 270, 0, s.b, size=230)
    def paper(s, c, t):
        s.sky(c); d = s.day(t); s.disc(c, W/2, 640, s.size(d)); text(c, 'size drawn stronger than it is', X0, 1040, 28, LAB, ICE, .6); X, Y = lambda q: lerp(-60, 720, (q-d)/27.55+1), lambda q: lerp(1500, 1240, (FAR-km(q))/(FAR-NEAR)); pa = skia.Path()
        for i in range(161): q = d-27.55+27.55*i/160; pa.moveTo(X(q), Y(q)) if not i else pa.lineTo(X(q), Y(q))
        for y, n in ((1240, 'close'), (1500, 'far')): c.drawLine(0, y, W, y, skia.Paint(Color=col(ICE, .18), StrokeWidth=2)); text(c, n, 900, y-12, 30, LAB, ICE, .6)
        for v, a in ((22, .25), (6, 1.)): c.drawPath(pa, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=v, StrokeCap=skia.Paint.kRound_Cap, Color=col(PEN, a), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 12) if v > 9 else None))
        c.drawCircle(X(d), Y(d), 15, skia.Paint(AntiAlias=True, Color=col(ICE))); lin(c, 0, 420, .8, 0); text(c, f'{km(d):,.0f} km', X0, 260, 150, HEAD, ICE)
    def ruler(s, c, t):
        s.sky(c); s.disc(c, 330, 760, 250); s.disc(c, 800, 1040, 190, .8)
        for i in range(3): a = out3(seg(t, s.t['three']+i*.16, .3)); q = skia.Point(440+130*i, 850+62*i); c.drawCircle(q, 58*a, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(skia.Point(q.x()-20, q.y()-20), 80, [col((140, 200, 255)), col((20, 60, 130))])))
        scrims(c, .7); headline(c, t, [('3 EARTHS', PEN, s.t['three']), ('CLOSER', ICE, s.t['three']+.5)], 270, s.t['three']-.05, s.b, size=230)
