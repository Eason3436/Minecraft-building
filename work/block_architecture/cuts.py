"""剖視預覽：python cuts.py furnace|enchant"""
import sys, importlib
import numpy as np
import render as R
name = sys.argv[1]
mod = importlib.import_module(name)
W = mod.build(); W.auto_connect(); W.auto_stairs()
OX, OZ = mod.OX, mod.OZ
def cy(y):
    def f(a):
        a[:, y + 1:, :] = 0; return a
    return f
def cz(z):
    def f(a):
        a[:, :, z + OZ + 1:] = 0; return a
    return f
def cx(x):
    def f(a):
        a[x + OX + 1:, :, :] = 0; return a
    return f
U = int(sys.argv[2]) if len(sys.argv) > 2 else 16
for tag, view, cut in mod.CUTS:
    c = {'y': cy, 'z': cz, 'x': cx}[cut[0]](cut[1]) if cut else None
    R.render(W.a, W.pal, f'_cut_{name}_{tag}.png', view=view, U=U, cut=c)
    print(tag)
