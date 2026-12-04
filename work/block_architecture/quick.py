"""快速預覽：python quick.py furnace|enchant [view] [U]"""
import sys, time, importlib
import numpy as np
import render as R
name = sys.argv[1]; view = sys.argv[2] if len(sys.argv) > 2 else 'se'; U = int(sys.argv[3]) if len(sys.argv) > 3 else 14
t = time.time()
mod = importlib.import_module(name)
W = mod.build()
print('connect', W.auto_connect(), 'stairs', W.auto_stairs(), 'build', round(time.time() - t, 1))
print(W.stats(skip=('grass_block', 'warped_nylium')))
t = time.time()
im = R.render(W.a, W.pal, f'_prev_{name}_{view}.png', view=view, U=U)
print('render', im.size, round(time.time() - t, 1), 'flat:', R.FLAT)
