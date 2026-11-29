"""Grade an article albedo toward the reference (Rodin bakes light into the colour map).
Usage: python tex_grade.py Coat 0.62 1.15   -> brightness multiplier (sRGB), saturation multiplier"""
import sys, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
T = 'Z:/characters/production/character_pipeline/wardrobe_core4/rebind/astaroth/articles/tex'
k, gain, sat = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
src = f'{T}/T_AS_{k}_diffuse.png'
import os, shutil
orig = f'{T}/T_AS_{k}_diffuse_orig.png'
if not os.path.exists(orig): shutil.copy2(src, orig)
im = Image.open(orig).convert('RGB'); a = np.asarray(im).astype(np.float32) / 255.0
g = a.mean(2, keepdims=True)
a = g + (a - g) * sat
a = np.clip(a * gain, 0, 1)
Image.fromarray((a * 255 + 0.5).astype(np.uint8)).save(src)
print('GRADE', k, 'mean before', np.asarray(im).reshape(-1, 3).mean(0).round(1), 'after', (a.reshape(-1, 3).mean(0) * 255).round(1))
