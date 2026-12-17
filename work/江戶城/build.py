"""江戶風日本城：總生成器。

    python3 build.py [--quick out.png] [--save]
"""
import argparse
import importlib
import json
import time

from core import *

MODULES = ['land', 'walls', 'gates', 'yagura', 'tenshu', 'grounds', 'garden', 'interior']


def run(upto=None):
    t0 = time.time()
    for name in MODULES:
        try:
            mod = importlib.import_module(name)
        except ModuleNotFoundError as e:
            if e.name != name:
                raise
            continue
        t = time.time()
        mod.build()
        print(f'  {name}: {time.time() - t:.1f}s')
        if name == upto:
            break
    print(f'build {time.time() - t0:.1f}s')
    return M


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--upto')
    ap.add_argument('--quick')
    ap.add_argument('--save', action='store_true')
    a = ap.parse_args()
    run(a.upto)
    if a.quick:
        import quick
        quick.sheet(M, a.quick, scale=4, sections=[80], title='edo')
    if a.save:
        import save
        print(save.save_all())
