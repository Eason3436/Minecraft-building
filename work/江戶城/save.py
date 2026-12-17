"""存完整模型（npz）與 3×3 分件 mcstructure（高度裁到實際最高點）。"""
import json

import numpy as np

from core import *

OUT = HERE / 'out'


def top_y():
    return int(np.argwhere(A > 0)[:, 1].max())


def save_all():
    OUT.mkdir(exist_ok=True)
    H = top_y() + 1
    np.savez_compressed(OUT / 'model.npz', blocks=A[:, :H, :], secondary=M.secondary[:, :H, :])
    assert len(M.positions) == 0
    pieces = []
    for i, x0 in enumerate(range(0, X, 64)):
        for k, z0 in enumerate(range(0, Z, 64)):
            x1, z1 = min(x0 + 64, X), min(z0 + 64, Z)
            P = StructureBuilder((x1 - x0, H, z1 - z0), META, block_version=VER)
            P.palette, P.lookup = M.palette, M.lookup
            P.blocks = A[x0:x1, :H, z0:z1].copy()
            P.secondary = M.secondary[x0:x1, :H, z0:z1].copy()
            pid = f'sec_{i}_{k}'
            path = P.save(OUT / f'{pid}.mcstructure')
            pieces.append({'id': pid, 'offset': [x0, 0, z0], 'size': [x1 - x0, H, z1 - z0], 'file': path.name})
    (OUT / 'pieces.json').write_text(json.dumps(pieces, indent=1), encoding='utf-8')
    return pieces
