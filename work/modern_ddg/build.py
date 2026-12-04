"""現代級飛彈驅逐艦：總生成器。依 pass 呼叫各模組，最後存完整模型（npz）與 4 個分件。

    py -3 build.py [--stage hull|super|weapons|sensors|deck|interior|all] [--quick out.png]
"""
import argparse
import importlib
import json
import sys
import time

from core import *
import hull

STAGES = ['hull', 'super', 'weapons', 'sensors', 'deck', 'interior']


def run(upto='all'):
    t0 = time.time()
    last = len(STAGES) - 1 if upto == 'all' else STAGES.index(upto)
    hull.build_hull()
    mods = {}
    for i, name in enumerate(STAGES[1:], 1):
        if i > last:
            break
        modname = {'super': 'superstructure', 'weapons': 'weapons', 'sensors': 'sensors', 'deck': 'deckgear', 'interior': 'interior'}[name]
        try:
            mods[name] = importlib.import_module(modname)
        except ModuleNotFoundError as e:
            if e.name != modname:
                raise
            print('（尚未有模組', modname, '）')
            continue
        mods[name].build()
    if 'hull' in STAGES[:last + 1]:
        hull.details() if hasattr(hull, 'details') else None
    void = hull.finish_exterior()
    changed = M.auto_connect()
    leak = hull.check_watertight()
    lights = 0
    if upto == 'all' and not VAR.get('no_mobproof'):
        import lighting
        lights = lighting.mobproof()                          # 會生怪的暗格補上看不見的 light_block_1
    print(f'stage={upto}  水下船外改 -1：{void} 格；auto_connect {changed}；水密洩漏 {leak} 格；隱形光源 {lights} 個；{time.time() - t0:.1f}s')
    return M


def save_all(out_dir=HERE / 'out'):
    out_dir.mkdir(exist_ok=True)
    np.savez_compressed(out_dir / 'model.npz', blocks=A, secondary=W2)
    full = M.blocks.copy(), M.secondary.copy()
    pieces = []
    for i, z0 in enumerate(range(0, Z, 64), 1):
        z1 = min(z0 + 64, Z)
        P = StructureBuilder((X, Y, z1 - z0), META, block_version=VER)
        P.palette, P.lookup = M.palette, M.lookup
        P.blocks = full[0][:, :, z0:z1].copy()
        P.secondary = full[1][:, :, z0:z1].copy()
        import copy
        pos = type(M.positions)()
        for k, v in M.positions.items():
            idx = int(k)
            x, r = divmod(idx, Y * Z)
            y, z = divmod(r, Z)
            if z0 <= z < z1:
                pos[str(x * (Y * (z1 - z0)) + y * (z1 - z0) + (z - z0))] = v
        P.positions = pos
        path = P.save(out_dir / f'sec_{i}.mcstructure')
        pieces.append({'id': f'sec_{i}', 'offset': [0, 0, z0], 'size': [X, Y, z1 - z0], 'file': path.name})
    (out_dir / 'pieces.json').write_text(json.dumps(pieces, indent=1), encoding='utf-8')
    return pieces


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--stage', default='all')
    ap.add_argument('--quick')
    ap.add_argument('--sections', default='8,20,40,70,120,200,230')
    ap.add_argument('--save', action='store_true')
    a = ap.parse_args()
    run(a.stage)
    print(json.dumps(M.stats(), ensure_ascii=False))
    if a.quick:
        import quick
        quick.sheet(M, a.quick, scale=5, sections=[int(v) for v in a.sections.split(',')], title=f'stage={a.stage}')
    if a.save:
        print(save_all())
