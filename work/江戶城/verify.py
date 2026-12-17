"""驗證：重建 → 存分件 → 重新解析每件、對官方表、拼回等於完整模型；統計；步行走查。"""
import hashlib
import json
from collections import Counter

import numpy as np

import build, finish, save
from core import *
import mini_nbt


def main():
    build.run()
    print('connect', finish.fast_connect())
    pieces = save.save_all()
    H = save.top_y() + 1
    info = {'H': H}
    back = np.full((X, H, Z), -9, np.int32)
    back2 = np.full((X, H, Z), -9, np.int32)
    pal0 = None
    for p in pieces:
        path = save.OUT / p['file']
        raw = path.read_bytes()
        root = mini_nbt.load(raw).compound
        size = [int(v) for v in root['size']]
        assert int(root['format_version']) == 1 and size == p['size'] and size[0] <= 64 and size[2] <= 64
        st = root['structure']
        layers = st['block_indices']
        pal = st['palette']['default']['block_palette']
        assert len(layers) == 2 and all(len(l) == size[0] * size[1] * size[2] for l in layers)
        a = np.array([int(v) for v in layers[0]], np.int32).reshape(size)
        w = np.array([int(v) for v in layers[1]], np.int32).reshape(size)
        assert a.min() >= -1 and a.max() < len(pal)
        key = [(str(b['name']), tuple(sorted((k, str(v)) for k, v in b['states'].items()))) for b in pal]
        pal0 = pal0 or key
        assert key == pal0
        x0, _, z0 = p['offset']
        back[x0:x0 + size[0], :, z0:z0 + size[2]] = a
        back2[x0:x0 + size[0], :, z0:z0 + size[2]] = w
        StructureBuilder.load(path, META)            # 名稱與 state 對官方表
        p['sha'] = hashlib.sha256(raw).hexdigest()
        p['bytes'] = len(raw)
    assert np.array_equal(back, A[:, :H, :]) and np.array_equal(back2, M.secondary[:, :H, :])
    c = Counter()
    names = [str(p['name'])[10:] for p in M.palette]
    for k, n in zip(*np.unique(A[A > 0], return_counts=True)):
        c[names[int(k)]] += int(n)
    ground = {'stone', 'dirt', 'grass_block', 'water', 'mud', 'clay', 'gravel'}
    above = Counter()
    for k, n in zip(*np.unique(A[:, GS + 1:, :][A[:, GS + 1:, :] > 0], return_counts=True)):
        above[names[int(k)]] += int(n)
    info.update(blocks=sum(c.values()), kinds=len(c), palette=len(M.palette), top=c.most_common(8),
                above_blocks=sum(above.values()), above_top=above.most_common(6),
                above_max_share=round(above.most_common(1)[0][1] / sum(above.values()), 3))
    seen, stand = finish.reach(finish.START)
    bad = [k for k, p in finish.TARGETS.items() if not seen[p]]
    assert not bad, bad
    info['reach'] = int(seen.sum())
    info['pieces'] = pieces
    info['count'] = dict(c)
    (save.OUT / 'verify.json').write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding='utf-8')
    return info


if __name__ == '__main__':
    i = main()
    print({k: v for k, v in i.items() if k not in ('pieces', 'count')})
