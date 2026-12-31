"""wall: one camera travels along one long wall of real pictures. A line connects them, and one counter runs through the whole film."""
from film import *
ROAD = (255, 176, 92); KM = 384400; WALL = 5200                       # the wall is 5200 pixels long; at its end stands the Moon


class Scene(Film):
    def __init__(s, root):
        super().__init__(root, hot={'moon', 'earth', 'months', 'days'}); S, E, w, T = s.T.S, s.T.E, s.T.w, s.T
        s.stops = [(0, 0.), (S(2), 0.), (w(3, 'space'), .10), (S(4), .16), (E(4), .62), (S(5)+.9, 1.), (T.total, 1.)]      # (second, how far along the wall): the ride, tied to the words
        s.plan([(0, s.ride, 'world', 'the wall begins at the Earth and the road runs out of the picture', ''), (S(3), s.ride, 'build', 'the first dot on the road is the space station', ''), (S(4), s.ride, 'data', 'the counter runs and the road does not end', ''), (S(5), s.ride, 'build', 'the Moon stands at the end of the wall', '')])
        s.cue('boom', .02); s.cue('counter', S(2), .4, dur=E(2)-S(2)); s.cue('hit', w(3, 'space'), .6); s.cue('riser', S(4), .5, dur=E(4)-S(4)); s.cue('counter', S(4), .5, dur=E(4)-S(4)); s.cue('boom', S(5)+.8, 1.); s.cue('whoosh', S(5)-.1)
        s.chord(0, ['D3', 'A3', 'F4'], 'D1', pad=1., pulse=.8); s.chord(S(3), ['G2', 'D3', 'Bb3'], 'G1', pad=1., pulse=.9); s.chord(S(4), ['A2', 'E3', 'Db4'], 'A1', pad=1.1, pulse=1.); s.chord(S(5)+.8, ['D3', 'Gb3', 'A3', 'D4'], 'D1', pad=1.4, keys=[('Gb4', .1), ('A4', .5), ('D5', .9)])
        s.covers = [lambda c: (s.wall(c, 1., 0), headline(c, 9, [('160 DAYS', ROAD, 0), ('BY CAR', ICE, 0)], 330, 0, 99, size=260))]
    def at(s, t):
        for (a, x), (b, y) in zip(s.stops, s.stops[1:]):
            if t <= b: return lerp(x, y, io(seg(t, a, b-a)))
        return 1.
    def wall(s, c, u, t):
        c.drawPaint(skia.Paint(Color=col((8, 10, 14)))); X = u*WALL; road = skia.Paint(AntiAlias=True, StrokeWidth=7, StrokeCap=skia.Paint.kRound_Cap, Color=col(ROAD))
        def print_(key, x, y, w_, h_, turn=0, crop=(0, 0, 1, 1), note=''):          # a photo hanging on the wall, with its shadow and its name
            c.save(); c.translate(W/2+x-X, y); c.rotate(turn); r = skia.Rect.MakeXYWH(-w_/2, -h_/2, w_, h_); im = s.P.get(key); iw, ih = im.width(), im.height(); src = skia.Rect.MakeLTRB(crop[0]*iw, crop[1]*ih, crop[2]*iw, crop[3]*ih)
            c.drawRect(r.makeOffset(14, 22), skia.Paint(Color=col((0, 0, 0), .8), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 26))); c.drawRect(r.makeOutset(16, 16), skia.Paint(Color=col((236, 232, 224)))); c.drawImageRect(im, src, r, skia.SamplingOptions(skia.CubicResampler.Mitchell()), skia.Paint(ColorFilter=grade(con=1.12)))
            text(c, note, -w_/2, h_/2+62, 32, LAB, ICE, .8); c.restore()
        print_('earth', 0, 900, 760, 760, -2, note='Earth, Apollo 17, 1972'); print_('earthrise', WALL*.5, 930, 980, 780, 2, (.05, .1, .95, .9), 'Half way: nothing. Photo: Apollo 8, 1968'); print_('moon', WALL, 880, 860, 860, 1, note='The Moon, NASA Goddard')
        c.drawLine(W/2-X, 1440, W/2-X+u*WALL, 1440, road); c.drawCircle(W/2, 1440, 20+4*math.sin(t*6), skia.Paint(AntiAlias=True, Color=col(ROAD)))
        for q, n in ((.10, 'space station: 400 km'),): x = W/2+q*WALL-X; c.drawCircle(x, 1440, 11, skia.Paint(AntiAlias=True, Color=col(ICE))); text(c, n, x-150, 1400, 34, LAB, ICE, .9*seg(u, q-.04, .03))      # drawn far too far away, or nobody could see it
    def ride(s, c, t):
        u = s.at(t); s.wall(c, u, t); lin(c, 0, 620, .92, 0); km = 0 if u <= 0 else int(400*u/.10) if u <= .10 else int(400+(KM-400)*(u-.10)/.90); text(c, f'{km:,} km', X0, 330, 170, HEAD, ICE); d = km/2400; text(c, f'{km/100:.0f} hours by car' if d < 2 else f'{d:.0f} days by car', X0, 410, 56, LAB, ROAD)
