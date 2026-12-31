"""word: a real picture fills the screen, and one giant word stands behind the real person. prep.py cuts the person out."""
from film import *
GOLD = (255, 196, 84)


class Scene(Film):
    def __init__(s, root):
        super().__init__(root, hot={'second', 'first', 'visor'}); S, w, T = s.T.S, s.T.w, s.T; s.t = dict(nott=w(2, 'not'), buzz=w(3, 'buzz'), neil=w(4, 'neil'), visor=w(5, 'visor'))
        s.plan([(0, s.man, 'build', 'the question stands behind him', 'Photo: Neil Armstrong, 1969'), (S(2), s.no, 'build', 'the wrong name falls over behind him', 'Photo: Neil Armstrong, 1969'), (S(3), s.name, 'build', 'the right name rises behind him', 'Photo: Neil Armstrong, 1969'), (S(4), s.visor, 'world', 'we fly into his visor and find the photographer', 'Photo: Neil Armstrong, 1969')])
        s.cue('boom', .02); s.cue('hit', s.t['nott'], .8); s.cue('boom', s.t['buzz'], .9); s.cue('whoosh', S(4)-.1); s.cue('swell', s.t['visor']-.7, .5, dur=.7); s.cue('sparkle', s.t['visor'], .5)
        s.chord(0, ['D3', 'A3', 'F4'], 'D1', pad=1., pulse=.7); s.chord(s.t['nott'], ['D2', 'Ab2'], 'D1', pad=.7); s.chord(s.t['buzz'], ['Bb2', 'F3', 'D4'], 'Bb1', pad=1.2, pulse=.9, keys=[('D5', .1), ('F5', .5)]); s.chord(S(4), ['F3', 'C4', 'A4'], 'F1', pad=1.2, keys=[('A4', .2), ('C5', .8)])
        s.covers = [lambda c: s.behind(c, 9, [('NOT', ICE, 0, 0), ('NEIL', GOLD, 0, 0)], (.37, .42, 1.25))]
    def behind(s, c, t, rows, cam, sat=.25):                         # photo, then the words, then the person again on top
        g = dict(sat=sat, con=1.15, bri=-.10); s.still(c, 'aldrin', cam, cam, 0, **g); lin(c, 0, 1000, .55, 0); y = 330
        for tx, rgb, st, fall in rows:
            z = fit(tx, HEAD, 430, 640); y += z*.88; p = out5(seg(t, st, .4)); c.save(); c.translate(48, y+(1-p)*160+fall*900); c.rotate(fall*26); text(c, tx, 0, 0, z, HEAD, rgb, p*(1-fall), shadow=.5); c.restore()
        photo(c, s.P.get('man'), *cam, **g)
    def man(s, c, t): s.behind(c, t, [('WHO', ICE, .08, 0), ('IS THIS?', GOLD, .22, 0)], (lerp(.39, .37, s.p()), .43, lerp(1.12, 1.24, s.move())))
    def no(s, c, t): s.behind(c, t, [('NEIL', ICE, s.a, in3(seg(t, s.t['nott']+.25, .55)))], (.37, .43, lerp(1.24, 1.30, s.p())))
    def name(s, c, t): s.behind(c, t, [('BUZZ', GOLD, s.t['buzz'], 0), ('ALDRIN', ICE, s.t['buzz']+.18, 0)], (.37, .43, lerp(1.30, 1.38, s.p())), sat=.6)
    def visor(s, c, t): m = io(s.p()); s.still(c, 'aldrin', (.37, .43, 1.38), (.514, .118, 6.5), m=m, sat=.8, con=1.15, bri=-.04); scrims(c, .6*(1-m)+.35); headline(c, t, [('HE TOOK IT', GOLD, s.t['neil'])], 300, s.t['neil']-.05, s.t['visor']-.3, size=230)
