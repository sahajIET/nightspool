#!/usr/bin/env python3
"""depth.py : turns a flat photo into a space a camera can fly through (world.py draws it). Free model Depth Anything V2 Small, Apache 2.0, on this Mac.
  ~/.claude/skill-envs/cut/bin/python studio/depth.py PHOTO OUT_FOLDER [--cut .45] [--cut .45,.7] [--size 1600] [--mask KEEP.png]
Every --cut is a depth (0 far, 1 near) where the photo is taken apart: what stands in front gets its own layer, and the picture behind it is filled in.
Writes 0.jpg (the back), 1.png, 2.png ... (in front), space.npz (the shape) and look.jpg (look at it: is the cut where the people end?)."""
import argparse, pathlib
import numpy as np, onnxruntime as ort
from PIL import Image
MODEL = pathlib.Path.home()/'.cache/nightspool/depth-anything-v2-small.onnx'; Image.MAX_IMAGE_PIXELS = None
def small(a): h, w = a.shape[:2]; a = np.pad(a, ((0, h % 2), (0, w % 2))+((0, 0),)*(a.ndim-2), 'edge'); return (a[::2, ::2]+a[1::2, ::2]+a[::2, 1::2]+a[1::2, 1::2])/4
def size(a, w, h): return np.stack([np.asarray(Image.fromarray(a[..., i].astype('f4')).resize((w, h), Image.BILINEAR)) for i in range(a.shape[2])], -1) if a.ndim == 3 else np.asarray(Image.fromarray(a.astype('f4')).resize((w, h), Image.BILINEAR))
def fill(a, ok):                                    # fills what is not ok from its surroundings, coarse to fine
    a = a if a.ndim == 3 else a[..., None]; P = [(a*ok[..., None], ok.astype('f4'))]
    while min(P[-1][1].shape) > 2: x, m = P[-1]; P.append((small(x), small(m)))
    x, m = P[-1]; y = x/np.maximum(m, 1e-4)[..., None]
    for x, m in reversed(P[:-1]): y = size(y, m.shape[1], m.shape[0]).reshape(x.shape); y = x+y*(1-m[..., None])
    return y
def depth(im, side=1008):
    s = ort.InferenceSession(str(MODEL), providers=['CPUExecutionProvider']); w, h = im.size; k = side/max(w, h); W, H = [max(14, round(v*k/14)*14) for v in (w, h)]
    x = np.asarray(im.resize((W, H), Image.LANCZOS), 'f4')/255; x = ((x-[.485, .456, .406])/[.229, .224, .225]).transpose(2, 0, 1)[None].astype('f4'); d = s.run(None, {s.get_inputs()[0].name: x})[0][0]
    lo, hi = np.percentile(d, [.5, 99.5]); return np.clip((d-lo)/(hi-lo), 0, 1)
def soft(x, a, b): p = np.clip((x-a)/(b-a), 0, 1); return p*p*(3-2*p)
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('photo'); ap.add_argument('out'); ap.add_argument('--cut', default=''); ap.add_argument('--size', type=int, default=1600); ap.add_argument('--mask'); a = ap.parse_args()
    if not MODEL.exists(): raise SystemExit(f'the depth model is missing: {MODEL}')
    o = pathlib.Path(a.out); o.mkdir(parents=True, exist_ok=True); im = Image.open(a.photo).convert('RGB'); k = a.size/max(im.size); im = im.resize((round(im.width*k), round(im.height*k)), Image.LANCZOS) if k < 1 else im
    w, h = im.size; d0 = depth(im); D = size(d0, w, h); A = np.asarray(im, 'f4'); C = [float(x) for x in a.cut.split(',') if x]; e = .022
    gx = 96; gy = max(8, round(gx*h/w)); shapes = []; keep = size(np.asarray(Image.open(a.mask).convert('L'), 'f4')/255, w, h) if a.mask else None
    for i in range(len(C)+1):
        lo, hi = ([0]+C)[i], (C+[9])[i]; al = soft(D, lo-e, lo+e) if i else np.ones_like(D)
        if keep is not None and i == len(C): al = al*keep
        inside = (D >= lo+(e if i else 0)) & (D < hi-e*1.5) & ((keep > .6) if keep is not None and i == len(C) else True); hide = D >= hi-e*1.5
        if hide.any():                              # a wider rim, so that no edge of the front layer stays behind as a ghost
            m = Image.fromarray((hide*255).astype('u1')).resize((w//4, h//4), Image.BOX); from PIL import ImageFilter; r = np.asarray(m.filter(ImageFilter.MaxFilter(7)).resize((w, h), Image.BILINEAR)) > 40; rgb = fill(A, (~r).astype('f4')); rng = np.random.default_rng(1); rgb = rgb+r[..., None]*rng.normal(0, 3.5, (h, w, 1))
        else: rgb = A
        sd = fill(D, inside.astype('f4'))[..., 0] if inside.any() else np.full_like(D, lo); shapes.append(size(np.clip(sd, 0, 1), gx, gy))
        rgb = rgb.clip(0, 255).astype('u1'); Image.fromarray(rgb).save(o/'0.jpg', quality=93) if i == 0 else Image.fromarray(np.dstack([rgb, (al*255).astype('u1')])).save(o/f'{i}.png', compress_level=3)
    np.savez_compressed(o/'space.npz', shape=np.stack(shapes).astype('f4'), size=(w, h))
    q = [im, Image.fromarray((D*255).astype('u1')).convert('RGB'), Image.open(o/'0.jpg')]+[Image.alpha_composite(Image.new('RGBA', (w, h), (255, 0, 160, 255)), Image.open(o/f'{i}.png')).convert('RGB') for i in range(1, len(C)+1)]
    q = [x.resize((round(w*420/h), 420)) for x in q]; S = Image.new('RGB', (sum(x.width for x in q), 420)); x = 0
    for z in q: S.paste(z, (x, 0)); x += z.width
    S.save(o/'look.jpg', quality=85); print(f'{o}: {w}x{h}, {len(C)+1} layers; look at {o}/look.jpg')
if __name__ == '__main__': main()
