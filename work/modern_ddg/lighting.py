"""照明補強（防生怪）：把全艦會生怪的暗格補上看不見的光源方塊 light_block_1。

基岩版 1.18 以後，敵對生物只在「方塊光 0」的格子生成。這艘船的雙層底、油水櫃、空艙，以及夜裡沒有燈照到的
露天甲板、艙頂，都有這種格子。每一格放一個亮度 1 的隱形光源：外觀看不出差別（亮度 1 幾乎等於全黑），
也不擋路、可以直接在上面放方塊，但整艘船就不會生怪。

    build.run('all') 的最後一步呼叫 mobproof()；  py -3 lighting.py  單獨列出統計。

判定刻意保守：
- 光只算確定會亮的光源（燈籠、蛙明燈、末地燭、營火、火把、點著的蠟燭、亮著的銅燈）；
  lit_blast_furnace 載入後沒有燃料會熄掉，不算。
- 光只穿過空氣與細小／透明的方塊；整塊、半磚、樓梯一律當成擋光。
- 腳下有「完整頂面」（整塊、上半磚、倒樓梯、蓋在上半的活板門）且腳與頭兩格都是空氣，就當成會生怪。
"""
from collections import deque

import numpy as np

from core import *

LIGHT_NAME = 'light_block_1'
EMIT = {'lantern': 15, 'soul_lantern': 10, 'copper_lantern': 15, 'pearlescent_froglight': 15, 'verdant_froglight': 15,
        'ochre_froglight': 15, 'end_rod': 14, 'campfire': 15, 'redstone_torch': 7, 'copper_torch': 14, 'torch': 14,
        'sea_lantern': 15, 'glowstone': 15}
THIN = ('pane', 'bars', 'chain', '_rod', 'ladder', 'lever', 'button', 'torch', 'candle', 'lantern', 'carpet', 'rail', 'door',
        'pressure_plate', 'glass', 'wall', 'bed', 'cauldron', 'hopper', 'grindstone', 'lectern', 'bell', 'campfire', 'brewing_stand',
        'anvil', 'stonecutter', 'heavy_core', 'light_block', 'flower_pot')
NB6 = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))


def tables():
    names, states = [], []
    for p in M.palette:
        names.append(str(p['name']).split(':')[-1])
        states.append({k: (v.py_data if hasattr(v, 'py_data') else v) for k, v in p['states'].items()})
    return names, states


def emission(n, st):
    if n.startswith('light_block_'):
        return int(n.rsplit('_', 1)[1])
    if n.endswith('candle'):
        return 3 * (int(st.get('candles', 0)) + 1) if st.get('lit') else 0
    if n.endswith('copper_bulb'):
        return 15 if st.get('lit') else 0
    return EMIT.get(n, 0)


def blocks_light(n):
    return not any(t in n for t in THIN)


def top_face(n, st):
    """這個方塊的頂面是不是完整的一格（生物可以站上去生成）。"""
    if n.endswith('slab'):
        return str(st.get('minecraft:vertical_half')) == 'top'
    if n.endswith('stairs'):
        return bool(st.get('upside_down_bit'))
    if n.endswith('trapdoor'):
        return bool(st.get('upside_down_bit')) and not st.get('open_bit')
    return blocks_light(n)


def light_field(names=None, states=None):
    """方塊光（0–15）。回傳 int8 陣列。"""
    if names is None:
        names, states = tables()
    lv = np.zeros(A.shape, np.int8)
    stop = np.zeros(A.shape, bool)
    q = deque()
    for k in np.unique(A):
        k = int(k)
        if k <= 0:
            continue
        m = A == k
        stop[m] = blocks_light(names[k])
        L = emission(names[k], states[k])
        if L:
            for p in np.argwhere(m):
                p = tuple(int(v) for v in p)
                lv[p] = L
                q.append(p)
    while q:
        x, y, z = q.popleft()
        L = lv[x, y, z] - 1
        if L <= 0:
            continue
        for dx, dy, dz in NB6:
            u, v, w = x + dx, y + dy, z + dz
            if inb(u, v, w) and not stop[u, v, w] and lv[u, v, w] < L:
                lv[u, v, w] = L
                q.append((u, v, w))
    return lv


def spawn_cells(names=None, states=None):
    """所有「腳下是完整頂面、腳與頭兩格淨空」的格子（腳的位置）。光源方塊也算淨空。"""
    if names is None:
        names, states = tables()
    floor = np.zeros(A.shape, bool)
    clear = A == 0
    for k in np.unique(A):
        k = int(k)
        if k <= 0:
            continue
        m = A == k
        if names[k].startswith('light_block'):
            clear[m] = True
        else:
            floor[m] = top_face(names[k], states[k])
    ok = np.zeros(A.shape, bool)
    ok[:, 1:Y - 1, :] = floor[:, 0:Y - 2, :] & clear[:, 1:Y - 1, :] & clear[:, 2:Y, :]
    ok[:, Y - 1, :] = floor[:, Y - 2, :] & clear[:, Y - 1, :]        # 最頂層：上面已經是結構外的空氣
    return ok


def dark_cells():
    names, states = tables()
    return spawn_cells(names, states) & (light_field(names, states) == 0)


def mobproof():
    """每個會生怪的暗格放一個 light_block_1。回傳放了幾個。"""
    dark = dark_cells()
    n = int(dark.sum())
    if n:
        A[dark] = B(LIGHT_NAME)
    assert not dark_cells().any()
    return n


def count():
    names, _ = tables()
    ids = [i for i, nm in enumerate(names) if nm.startswith('light_block')]
    return int(np.isin(A, ids).sum()) if ids else 0


if __name__ == '__main__':
    import build
    build.run('all')
    names, states = tables()
    sp = spawn_cells(names, states)
    lv = light_field(names, states)
    print('會生怪的站立格', int(sp.sum()), '其中方塊光 0：', int((sp & (lv == 0)).sum()), '；隱形光源', count())
