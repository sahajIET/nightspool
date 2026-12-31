#!/usr/bin/env python3
"""cover.py REEL OUT.jpg : the covers. scene.covers = [three functions of a canvas] gives OUT.jpg, OUT_b.jpg, OUT_c.jpg (best one first); older reels have scene.cover(canvas) or use the opening frame. Keep the words between y 260 and 1660, the grid crops the rest."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import skia; from PIL import Image; from render import load, frame
sc = load(sys.argv[1]); sc.cap.ch = []; surf = skia.Surface(1080, 1920); out = sys.argv[2]
def keep(path): a = surf.toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3]; Image.fromarray(a.copy()).save(path, quality=93)
if getattr(sc, 'covers', None):
    for f, x in zip(sc.covers, ('', '_b', '_c')): surf.getCanvas().clear(0xFF000000); f(surf.getCanvas()); keep(out.replace('.jpg', x+'.jpg'))
else: (sc.cover(surf.getCanvas()) if hasattr(sc, 'cover') else frame(sc, 20, surf)); keep(out)
