"""Crops the SolidWorks view captures to the model and writes PNGs for the repo."""
import sys; from pathlib import Path; from PIL import Image, ImageChops
import numpy as np
R = Path(__file__).resolve().parent.parent
for f in sorted((R/'out').glob('view_*.bmp')):
    im = Image.open(f).convert('RGB'); a = np.asarray(im).astype(int)
    e = (abs(np.diff(a, axis=0, prepend=a[:1])).sum(2) > 25) | ((a.max(2)-a.min(2)) > 25)   # edges or colour; the background is a smooth grey
    ys, xs = np.where(e); p = 60
    box = (max(xs.min()-p, 0), max(ys.min()-p, 0), min(xs.max()+p, im.width), min(ys.max()+p, im.height))
    im.crop(box).save(R/'figures'/(f.stem+'.png')); print(f.stem, box)
