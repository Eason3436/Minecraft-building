"""方塊實驗台：用「看」的方式認識方塊的形狀、狀態與組合，不靠背名字。

  forms  <方塊…> --out a.png        一個方塊所有「長得不一樣」的狀態，逐一畫成立體小圖並標尺寸、體積、貼哪幾面
  shapes [關鍵字] [條件…] [--sheet a.png]   依幾何特徵找「方塊＋狀態」：薄片／細桿／小件、貼哪一面（可吊掛、可貼牆）、
                                    佔多少體積、會不會亮、有沒有內膛；外型相同的收成一組（先選形狀，再選材質）
  combo  --back … --front … [--over …] --out a.png   前後疊層的排列組合矩陣（會發光的組合多一列夜景）

共同選項：--metadata mojang-blocks.json（必要）  --cache 貼圖快取（或環境變數 MC_TEXTURE_CACHE）

方塊寫法：名稱後面可用中括號給 state，例如  bamboo_trapdoor[open]  warped_slab[top]  candle[candles=3,lit]
  縮寫：open closed top upside_down lit hanging powered；其餘寫 state=值（true/false/數字/字串）
  combo 裡沒寫方向的方塊會自動「貼著後面那層、正面朝觀看者」。

這三個指令都只是把可能性攤開給你看，選什麼、怎麼配仍然要回到 references/block-expression.md 的試片流程決定。
"""
import argparse
import itertools
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from block_textures import TextureLibrary, _font, shape_of  # noqa: E402
from closeup_render import Camera, Scene, emission, render  # noqa: E402
from structure_builder import Frame, StructureBuilder  # noqa: E402

BLOCK_VERSION = (1 << 24) | (26 << 16) | (60 << 8)
SHORT = {'open': ('open_bit', True), 'closed': ('open_bit', False), 'top': ('minecraft:vertical_half', 'top'),
         'upside_down': ('upside_down_bit', True), 'lit': ('lit', True), 'hanging': ('hanging', True),
         'powered': ('powered_bit', True)}
BG = (24, 26, 32)
KIND_ZH = {'full': '整塊', 'plate': '薄片', 'rod': '細桿', 'small': '小件', 'partial': '部分', 'flat': '平貼面', 'cross': '十字面'}
FACE_ZH = {'down': '下', 'up': '上', 'north': '北', 'south': '南', 'west': '西', 'east': '東'}


# ------------------------------------------------------------------ 基礎
def parse_spec(spec):
    """'name[a=b,open]' → (name, {state: value})"""
    name, _, rest = spec.partition('[')
    states = {}
    for item in filter(None, rest.rstrip(']').split(',')):
        item = item.strip()
        if item in SHORT:
            k, v = SHORT[item]
        else:
            k, _, v = item.partition('=')
            v = True if v in ('true', '') else False if v == 'false' else int(v) if v.lstrip('-').isdigit() else v
        states[k.strip()] = v
    return name.strip().replace('minecraft:', ''), states


def new_model(meta, size):
    return StructureBuilder(size, meta, block_version=BLOCK_VERSION)


def check_names(meta, specs):
    """名稱打錯時列出最接近的官方名稱後結束（基岩版很多名字和 Java 不同，例如橡木柵欄門是 fence_gate）。"""
    import difflib
    known = {n[10:] for n in new_model(meta, (1, 1, 1)).defs}
    bad = [parse_spec(sp)[0] for sp in specs if sp != 'air' and parse_spec(sp)[0] not in known]
    for n in bad:
        tail = n.split('_', 1)[-1]
        near = difflib.get_close_matches(n, known, 4, 0.6) + sorted(k for k in known if k == tail or k.endswith('_' + tail))[:4]
        print(f'找不到方塊 {n}。相近的官方名稱：{", ".join(dict.fromkeys(near)) or "（無）"}', file=sys.stderr)
    if bad:
        sys.exit(2)


def prop_values(M, name):
    """{state: [可用值…]}，第一個是預設值（與 StructureBuilder.block 的預設一致）。"""
    out = {}
    for p in M.defs['minecraft:' + name]['properties']:
        vals = [v['value'] for v in M.props[p['name']]['values']]
        dflt = {'pillar_axis': 'y', 'persistent_bit': True, 'update_bit': False, 'minecraft:vertical_half': 'bottom'}.get(p['name'])
        if dflt in vals:
            vals.remove(dflt)
            vals.insert(0, dflt)
        out[p['name']] = vals
    return out


def scene_of(M, lib):
    return Scene.from_builder(M, lib)


def boxes_of(scene, k):
    """該 palette 項目的長方體（含樓梯／柵欄等要看鄰居的外型，取場景裡實際出現的那一種）。"""
    out = list(scene.boxes.get(k, []))
    for key, bs in scene.boxes.items():
        if isinstance(key, tuple) and key[0] == k:
            out += bs
            break
    return out


def traits_of(boxes):
    """由長方體算出幾何特徵：外框尺寸、體積比、貼到哪幾面、分類。"""
    if not boxes:
        return None
    B = np.array(boxes, float)
    solid = B[B[:, 6] == 0][:, :6]
    thin_only = len(solid) == 0
    S = B[:, :6] if thin_only else solid          # 有實體就只用實體算外框（葉片、火焰這些面不算）
    lo, hi = np.clip(S[:, :3].min(0), 0, 16), np.clip(S[:, 3:].max(0), 0, 16)
    dim = hi - lo
    grid = np.zeros((16, 16, 16), bool)
    for x0, y0, z0, x1, y1, z1 in solid:
        a = np.clip(np.round([x0, y0, z0]), 0, 16).astype(int)
        b = np.clip(np.round([x1, y1, z1]), 0, 16).astype(int)
        grid[a[0]:b[0], a[1]:b[1], a[2]:b[2]] = True
    vol = float(grid.mean())
    touch = [f for f, hit in (('down', lo[1] <= 0.01), ('up', hi[1] >= 15.99), ('north', lo[2] <= 0.01), ('south', hi[2] >= 15.99),
                              ('west', lo[0] <= 0.01), ('east', hi[0] >= 15.99)) if hit]
    s = sorted(dim)
    if thin_only:
        kind = 'flat' if s[0] < 1.5 else 'cross'
    elif vol > 0.97:
        kind = 'full'
    elif s[0] <= 3.5 and s[1] >= 10:
        kind = 'plate'
    elif s[1] <= 4.5 and s[2] >= 10:
        kind = 'rod'
    elif s[2] <= 12.5 and vol < 0.25:
        kind = 'small'
    else:
        kind = 'partial'
    # 中空：有一塊空的體積，往東西南北四個方向看出去都會撞到實體（鍋、漏斗、堆肥桶的內膛）
    cx = np.maximum.accumulate(grid, 0) & np.maximum.accumulate(grid[::-1], 0)[::-1]
    cz = np.maximum.accumulate(grid, 2) & np.maximum.accumulate(grid[:, :, ::-1], 2)[:, :, ::-1]
    hollow = bool((~grid & cx & cz).mean() > 0.04)
    return {'dim': tuple(round(float(v), 1) for v in dim), 'lo': tuple(lo), 'hi': tuple(hi), 'vol': round(vol, 3),
            'touch': touch, 'kind': kind, 'hollow': hollow}


def trait_text(t):
    d = t['dim']
    return f"{KIND_ZH[t['kind']]}  {d[0]:g}×{d[1]:g}×{d[2]:g}  佔{round(t['vol'] * 100)}%" + ('  中空' if t['hollow'] else '')


# ------------------------------------------------------------------ 小圖
def icon(meta, lib, place, size=(260, 240), eye=(3.75, 2.75, 4.35), target=(1.5, 1.35, 1.5), fov=36, time='day', dims=(3, 4, 3),
         support=None, floor=True):
    """place(M) 在 dims 大小的小場景裡放方塊（主角建議放在 (1,1,1)）。回傳 (PIL 圖, scene, M)。"""
    M = new_model(meta, dims)
    if floor:
        M.box(0, 0, 0, dims[0] - 1, 0, dims[2] - 1, M.block('white_concrete'))
    place(M)
    if support:
        M.put(*support, M.block('smooth_stone'))
    M.auto_connect()
    sc = scene_of(M, lib)
    im = render(sc, Camera(eye, target, fov), None, size=size, ss=2, time=time, note=False, bloom=True)
    return im, sc, M


def hangs(t):
    """外型只貼著格子頂面（不碰地、不碰側面）→ 當成吊掛的東西。"""
    return bool(t and t['kind'] != 'full' and 'up' in t['touch'] and len(t['touch']) == 1)


def view_for(t):
    """依貼附面決定小圖怎麼拍：吊掛的在上方放支撐並由下往上看；貼牆的在那一側放支撐，並把相機移到不會被擋住的一側。"""
    v = {'support': None, 'floor': True}
    if not t or t['kind'] == 'full':
        return v
    tc = set(t['touch'])
    if hangs(t):
        return {'support': (1, 2, 1), 'floor': False, 'eye': (3.9, 0.55, 4.4), 'target': (1.5, 1.75, 1.5)}
    if 'down' in tc or 'up' in tc:
        return v
    for f, pos in (('north', (1, 1, 0)), ('west', (0, 1, 1)), ('south', (1, 1, 2)), ('east', (2, 1, 1))):
        if f in tc:
            v['support'] = pos
            if f in ('south', 'east'):
                v.update(eye=(-0.75, 2.75, -1.35))
            break
    return v


def short_states(st, width):
    """state 的簡寫，最多兩行。"""
    items = [f"{k.split(':')[-1]}={v}" for k, v in st.items()] or ['（預設）']
    for i, text in enumerate(items):
        for a, b in (('cardinal_direction', 'cardinal'), ('_bit', ''), ('weirdo_direction', 'weirdo'), ('facing_direction', 'facing'),
                     ('lever_direction', 'lever'), ('dripstone_thickness', 'thickness'), ('bamboo_', ''), ('cauldron_', ''),
                     ('composter_', ''), ('False', '否'), ('True', '是')):
            text = text.replace(a, b)
        items[i] = text
    lines = ['']
    for it in items:
        if lines[-1] and len(lines[-1]) + len(it) + 2 > width:
            lines.append('')
        lines[-1] += (', ' if lines[-1] else '') + it
    lines = lines[:2] + ['']
    return [ln if len(ln) <= width else ln[:width - 1] + '…' for ln in lines[:2]]


def grid(cells, out, columns, title=None, cell_gap=8, label_h=None):
    """cells: [(PIL 圖, [文字行…])] → 拼成一張有標題與說明的圖。"""
    f1, f2 = _font(15), _font(13)
    lines = max(len(c[1]) for c in cells)
    label_h = label_h or 6 + 18 * lines
    w, h = cells[0][0].size
    rows = -(-len(cells) // columns)
    top = 46 if title else 8
    W = columns * (w + cell_gap) + cell_gap
    H = top + rows * (h + label_h + cell_gap) + cell_gap
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im)
    if title:
        d.text((cell_gap + 2, 10), title, font=_font(22), fill=(240, 240, 240))
    for i, (cim, text) in enumerate(cells):
        x = cell_gap + (i % columns) * (w + cell_gap)
        y = top + (i // columns) * (h + label_h + cell_gap)
        im.paste(cim.convert('RGB'), (x, y))
        for j, line in enumerate(text):
            d.text((x + 4, y + h + 4 + 18 * j), line, font=f1 if j == 0 else f2, fill=(236, 236, 236) if j == 0 else (170, 176, 190))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    im.save(out)
    return im


# ------------------------------------------------------------------ forms：狀態就是變形
def enumerate_states(M, name, limit=600):
    pv = prop_values(M, name)
    for k in list(pv):                      # 連接狀態由鄰居決定，另外用「鄰接變形」示範，不逐一列舉
        if k.startswith(('wall_connection_type_', 'minecraft:connection_')) or k in ('wall_post_bit', 'minecraft:corner'):
            pv[k] = pv[k][:1]
    keys = list(pv)
    total = int(np.prod([len(v) for v in pv.values()])) if keys else 1
    if total <= limit:
        combos = [dict(zip(keys, vals)) for vals in itertools.product(*[pv[k] for k in keys])]
    else:                                   # 組合太多：一次只改一個 state
        base = {k: v[0] for k, v in pv.items()}
        combos = [base] + [dict(base, **{k: v}) for k in keys for v in pv[k][1:]]
    return pv, combos


def signature(scene, k):
    Q, ctx = scene._models[k]
    Q = list(Q)
    for key, cq in scene._ctx.items():          # 樓梯、柵欄、牆、玻璃片的實際外型存在這裡
        if key[0] == k:
            Q += cq
    quads = sorted((tuple(np.round(q[1], 2)), tuple(np.round(q[2], 2)), tuple(np.round(q[3], 2)), q[4],
                    tuple(np.round(q[5], 1)), q[6], q[7] & 1) for q in Q)
    return (tuple(quads), ctx, int(scene.emit[k]))


def forms(meta, lib, name, max_forms=24):
    """回傳 [(states, 同形的狀態數, traits)]：外型或貼圖真的不同的狀態各一個。"""
    probe = new_model(meta, (1, 1, 1))
    pv, combos = enumerate_states(probe, name)
    M = new_model(meta, (2 * len(combos), 1, 1))
    ks = []
    for i, st in enumerate(combos):
        k = M.block(name, **st)
        M.put(2 * i, 0, 0, k)
        ks.append(k)
    sc = scene_of(M, lib)
    sig = {i: signature(sc, k) for i, k in enumerate(ks)}
    by_key = {tuple(sorted(c.items(), key=str)): i for i, c in enumerate(combos)}
    relevant = []
    for s, vals in pv.items():              # 換了值外型會變的 state 才列出來
        for c in combos:
            alt = dict(c, **{s: vals[0]})
            j = by_key.get(tuple(sorted(alt.items(), key=str)))
            if j is not None and sig[j] != sig[by_key[tuple(sorted(c.items(), key=str))]]:
                relevant.append(s)
                break
    groups = {}
    for i, c in enumerate(combos):
        groups.setdefault(sig[i], []).append(i)
    out = []
    for g in groups.values():
        i = g[0]
        st = {s: combos[i][s] for s in relevant}
        out.append((combos[i], st, len(g), traits_of(boxes_of(sc, ks[i])), int(sc.emit[ks[i]])))
    return out[:max_forms], len(groups), relevant, sorted(sc.approx)


def neighbour_demo(meta, lib, name, size):
    """要看鄰居才決定外型的方塊（樓梯、柵欄、牆、玻璃片）：畫一組接在一起的樣子。"""
    sh = shape_of(name)

    def place(M):
        if sh == 'stairs':      # 三組 L 形：外轉角、內轉角、倒置外轉角，階面都朝向相機
            for ox, cells, up in ((0, ((1, 0, 1), (0, 1, 3), (1, 1, 1)), False), (3, ((0, 0, 1), (0, 1, 1), (1, 0, 3)), False),
                                  (6, ((1, 0, 1), (0, 1, 3), (1, 1, 1)), True)):
                for dx, z, d in cells:
                    M.put(ox + dx, 1, z, M.block(name, weirdo_direction=d, upside_down_bit=up))
        else:
            k = M.block(name)
            for x, z in ((1, 0), (0, 1), (1, 1), (2, 1), (1, 2), (4, 0), (4, 1), (4, 2), (5, 2), (6, 2), (6, 0)):
                M.put(x, 1, z, k)
    dims = (8, 3, 3) if sh == 'stairs' else (7, 3, 3)
    eye, tgt = ((7.0, 5.6, 9.6), (4.0, 0.9, 1.0)) if sh == 'stairs' else ((10.0, 6.0, 9.0), (3.4, 1.2, 1.3))
    im, _, _ = icon(meta, lib, place, size=size, eye=eye, target=tgt, fov=46 if sh == 'stairs' else 40, dims=dims)
    text = '鄰接變形：外轉角／內轉角／倒置' if sh == 'stairs' else '鄰接變形：十字、直線、轉角、單柱'
    return im, [text, '遊戲依旁邊的方塊自動決定，不是 state']


def cmd_forms(a, lib):
    cells, notes = [], []
    for spec in a.blocks:
        name, _ = parse_spec(spec)
        fs, total, relevant, approx = forms(a.metadata, lib, name, a.max)
        for full, st, n, t, em in fs:
            def place(M, full=full):
                M.put(1, 1, 1, M.block(name, **full))
            im, _, _ = icon(a.metadata, lib, place, size=(a.cell, a.cell - 20), **view_for(t))
            line3 = (trait_text(t) if t else '') + (f'  亮度{em}' if em else '')
            touch = '貼：' + ''.join(FACE_ZH[f] for f in t['touch']) if t and t['touch'] and t['kind'] != 'full' else ''
            cells.append((im, [name] + short_states(st, a.cell // 8) + [line3, touch + (f'  ＋{n - 1} 種狀態同形' if n > 1 else '')]))
        if shape_of(name) in ('stairs', 'fence', 'wall', 'pane'):
            cells.append(neighbour_demo(a.metadata, lib, name, (a.cell, a.cell - 20)))
            cells[-1][1].insert(0, name)
        print(f'{name}: {total} 種不同外型（影響外型的 state：{", ".join(relevant) or "無"}）' + ('  ※近似繪製' if name in approx else ''))
        if name in approx:
            notes.append(name)
    for c in cells:
        c[1].extend([''] * (5 - len(c[1])))
    grid(cells, a.out, a.columns, title='狀態就是變形：' + '、'.join(parse_spec(s)[0] for s in a.blocks)[:70])
    print('圖：', a.out, ('｜近似繪製：' + ', '.join(notes)) if notes else '')


# ------------------------------------------------------------------ shapes：依幾何特徵找方塊
def all_traits(meta, lib, names=None, states=True):
    probe = new_model(meta, (1, 1, 1))
    names = names or sorted(n[10:] for n in probe.defs)
    names = [n for n in names if n not in ('air',) and not n.startswith(('light_block', 'element_', 'hard_', 'colored_torch',
                                                                         'chemical', 'underwater', 'info_update', 'reserved', 'unknown',
                                                                         'client_request', 'structure_', 'jigsaw', 'camera', 'allow', 'deny',
                                                                         'border_block', 'command_block', 'repeating_command', 'chain_command',
                                                                         'moving_block', 'invisible', 'barrier', 'glowingobsidian', 'netherreactor',
                                                                         'bubble_column', 'piston_arm', 'sticky_piston_arm', 'end_gateway',
                                                                         'end_portal', 'portal', 'fire', 'soul_fire', 'water', 'lava', 'flowing_'))]
    M = new_model(meta, (3 * len(names), 2, 1))
    ks = {}
    for i, n in enumerate(names):
        try:
            ks[n] = M.block(n)
        except ValueError:
            continue
        M.put(3 * i, 0, 0, ks[n])
    sc = scene_of(M, lib)
    base = {}
    for n, k in ks.items():
        t = traits_of(boxes_of(sc, k))
        if not t:
            continue
        d = lib.describe(n) or {}
        t.update(name=n, states={}, shape=shape_of(n), emit=int(emission(n, {})), holes=float(d.get('holes', 0) or 0), hue=d.get('hue'),
                 approx=n in sc.approx)
        base[n] = t
    if not states:
        return list(base.values())
    # 同一族（外型與 state 種類都一樣，只差顏色或材質）只展開一個代表，結果套用到全族
    fam = {}
    for n, t in base.items():
        if t['kind'] == 'full':
            continue
        key = (t['shape'], t['kind'], t['dim'], t['lo'], t['vol'], tuple(sorted(p['name'] for p in M.defs['minecraft:' + n]['properties'])))
        fam.setdefault(key, []).append(n)
    todo = []
    for members in fam.values():
        rep = members[0]
        pv, combos = enumerate_states(M, rep, limit=96)
        todo.append((members, pv, combos))
    M2 = new_model(meta, (3 * sum(len(c) for _, _, c in todo) + 1, 2, 1))
    x, placed = 0, []
    for members, pv, combos in todo:
        row = []
        for c in combos:
            k = M2.block(members[0], **c)
            M2.put(x, 0, 0, k)
            x += 3
            row.append(k)
        placed.append(row)
    sc2 = scene_of(M2, lib)
    out = [t for t in base.values() if t['kind'] == 'full']
    for (members, pv, combos), row in zip(todo, placed):
        seen = set()
        for c, k in zip(combos, row):
            bx = boxes_of(sc2, k)
            sig = tuple(sorted(tuple(round(v, 1) for v in b) for b in bx)) if bx else None
            if sig is None or sig in seen:
                continue
            seen.add(sig)
            t = traits_of(bx)
            diff = {s: v for s, v in c.items() if v != pv[s][0]}
            for n in members:
                out.append(dict(base[n], **t, states=diff, full_states=dict(c), emit=int(emission(n, c)), approx=base[n]['approx']))
    return out


def spec_of(t):
    """把一筆結果寫回 '名稱[state=值]' 的形式。"""
    st = t.get('states') or {}
    return t['name'] + ('[' + ','.join(f"{k.split(':')[-1]}={str(v).lower() if isinstance(v, bool) else v}" for k, v in st.items()) + ']' if st else '')


def cmd_shapes(a, lib):
    T = all_traits(a.metadata, lib, states=not a.default_only)
    rows = []
    for t in T:
        n = t['name']
        if a.keywords and not all(k in n for k in a.keywords):
            continue
        if a.kind and t['kind'] not in a.kind:
            continue
        sides = [f for f in t['touch'] if f not in ('down', 'up')]
        if a.touch:
            ok = {'down': 'down' in t['touch'], 'up': 'up' in t['touch'], 'side': bool(sides), 'none': not t['touch']}
            if not all(ok[x] for x in a.touch):
                continue
        if a.only_touch and set(('side' if f in sides else f) for f in t['touch']) != set(a.only_touch):
            continue
        if a.max_vol is not None and t['vol'] > a.max_vol:
            continue
        if a.min_vol is not None and t['vol'] < a.min_vol:
            continue
        if a.glow and not t['emit']:
            continue
        if a.holes is not None and t['holes'] < a.holes:
            continue
        if a.hollow and not t['hollow']:
            continue
        if a.hue and t['hue'] not in a.hue:
            continue
        if a.max_dim is not None and max(t['dim']) > a.max_dim:
            continue
        if a.no_approx and t['approx']:
            continue
        rows.append(t)
    rows.sort(key=lambda t: (t['kind'], t['vol'], len(t['states']), t['name']))
    # 外型相同的收成一組（各色玻璃片、各種木柵欄、同一方塊轉四個方向…）：這裡找的是「形狀」，顏色與材質之後再用 block_textures.py find 挑
    groups = {}
    for t in rows:
        d, lo, hi = t['dim'], t['lo'], t['hi']
        nside = sum(f not in ('down', 'up') for f in t['touch'])
        key = (spec_of(t),) if a.expand else (t['shape'], t['kind'], tuple(sorted((d[0], d[2]))), d[1], round(float(lo[1]), 1), round(float(hi[1]), 1),
                                              nside, round(t['vol'], 2), bool(t['emit']), t['hollow'])
        groups.setdefault(key, []).append(t)
    G = []
    for members in groups.values():
        rep = min(members, key=lambda t: (len(t['states']), len(t['name']), t['name']))
        G.append((rep, sorted({m['name'] for m in members} - {rep['name']})))
    for t, others in G[:a.limit]:
        d = t['dim']
        more = f"  ＋同形 {len(others)} 種：{', '.join(others[:3])}{'…' if len(others) > 3 else ''}" if others else ''
        print(f"{spec_of(t):40s} {KIND_ZH[t['kind']]:4s} {d[0]:>4g}×{d[1]:>4g}×{d[2]:>4g} 佔{round(t['vol'] * 100):>3d}% 貼:{''.join(FACE_ZH[f] for f in t['touch']) or '-':6s}"
              f" {'亮' + str(t['emit']) if t['emit'] else '':4s} {'中空' if t['hollow'] else '':3s}{' ※近似' if t['approx'] else ''}{more}")
    print(f'-- {len(rows)} 筆（方塊×狀態）、{len(G)} 種外型' + (f'（列出前 {a.limit} 種）' if len(G) > a.limit else ''))
    if a.sheet:
        cells = []
        for t, others in G[:a.sheet_limit]:
            def place(M, t=t):
                M.put(1, 1, 1, M.block(t['name'], **t.get('full_states', {})))
            im, _, _ = icon(a.metadata, lib, place, size=(200, 180), **view_for(t))
            st = short_states(t['states'], 28)[0] if t['states'] else ''
            cells.append((im, [t['name'][:24] + (f' ＋{len(others)}' if others else ''), st, trait_text(t),
                               ('亮度%d ' % t['emit'] if t['emit'] else '') + ('貼：' + ''.join(FACE_ZH[f] for f in t['touch']) if t['touch'] else '')]))
        if cells:
            grid(cells, a.sheet, a.columns, title='依外型找到的方塊（含各種狀態；＋N 表示還有 N 種同形不同色／材）')
            print('圖：', a.sheet)


# ------------------------------------------------------------------ combo：疊層矩陣
def oriented(M, spec, F):
    """沒指定方向的方塊，自動擺成『貼著後面那層、正面朝觀看者』。"""
    name, st = parse_spec(spec)
    allowed = {p['name'] for p in M.defs['minecraft:' + name]['properties']}
    if 'minecraft:vertical_half' in st and 'minecraft:vertical_half' not in allowed and 'upside_down_bit' in allowed:
        st['upside_down_bit'] = st.pop('minecraft:vertical_half') == 'top'      # [top] 對活板門、樓梯就是倒置
    if 'upside_down_bit' in st and 'upside_down_bit' not in allowed and 'minecraft:vertical_half' in allowed:
        st['minecraft:vertical_half'] = 'top' if st.pop('upside_down_bit') else 'bottom'
    if set(st) - allowed:
        sys.exit(f'{name} 沒有這個 state：{", ".join(sorted(set(st) - allowed))}。可用的：{", ".join(sorted(allowed)) or "（無）"}')
    sh = shape_of(name)
    auto = {}
    if sh == 'trapdoor':
        auto = {'open_bit': True, 'direction': F.trapdoor('in')}
        if st.get('open_bit') is False or st.get('upside_down_bit'):
            auto = {}
    elif sh == 'stairs':
        auto = {'weirdo_direction': F.stairs('in')}
    elif sh == 'fence_gate':
        auto = {'minecraft:cardinal_direction': 'south'}
    elif 'facing_direction' in allowed:
        auto = {'facing_direction': F.facing_direction('out')}
    elif 'minecraft:cardinal_direction' in allowed:
        auto = {'minecraft:cardinal_direction': 'south'}
    elif 'direction' in allowed and sh not in ('door',):
        auto = {'direction': 0}
    auto = {k: v for k, v in auto.items() if k in allowed}
    auto.update(st)
    return M.block(name, **auto)


def cmd_combo(a, lib):
    w, h = (int(v) for v in a.patch.lower().split('x'))
    times = ['day', 'night'] if a.time == 'both' else [a.time]
    cells = []
    fronts = a.front or ['air']
    glow = lambda sp: sp not in (None, 'air') and emission(*parse_spec(sp)) > 0
    for back in a.back:
        row_times = [t for t in times if t == 'day' or a.time == 'night' or glow(back) or glow(a.over) or any(glow(f) for f in fronts)]
        for tm in row_times:
            for front in fronts:
                def place(M, back=back, front=front):
                    F = Frame(M, (0, 0, 1), 'south')
                    M.box(0, 0, 0, w + 1, h + 1, 0, M.block(a.wall))
                    kb = oriented(M, back, F) if back != 'air' else 0
                    kf = oriented(M, front, F) if front != 'air' else 0
                    ko = oriented(M, a.over, F) if a.over else 0
                    for x in range(1, w + 1):
                        for y in range(1, h + 1):
                            if kb:
                                M.put(x, y, 1, kb)
                            if kf:
                                M.put(x, y, 2, kf)
                            if ko:
                                M.put(x, y, 3, ko)
                cx, cy = (w + 2) / 2, (h + 2) / 2
                im, sc, _ = icon(a.metadata, lib, place, size=(a.cell, round(a.cell * 0.82)), dims=(w + 2, h + 2, 5), floor=False,
                                 eye=(cx + 0.55 * w + 0.6, cy - 0.25 * h, 3.2 + 1.9 * max(w, h)), target=(cx, cy, 1.8), fov=34, time=tm)
                cells.append((im, [f'後：{back}'[:40], f'前：{front}'[:40], (f'再前：{a.over}　' if a.over else '') + ('夜' if tm == 'night' else '日')]))
    grid(cells, a.out, len(fronts), title='疊層矩陣：每一列換「後層」，每一欄換「前層」' + ('（會發光的組合多一列夜景）' if len(times) > 1 else ''))
    print('圖：', a.out)


# ------------------------------------------------------------------ CLI
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--metadata', required=True, help='mojang-blocks.json')
    ap.add_argument('--cache', help='貼圖快取資料夾')
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('forms', help='一個方塊所有不同外型的狀態')
    s.add_argument('blocks', nargs='+')
    s.add_argument('--out', required=True)
    s.add_argument('--columns', type=int, default=6)
    s.add_argument('--cell', type=int, default=250)
    s.add_argument('--max', type=int, default=24, help='每個方塊最多畫幾種')
    s = sub.add_parser('shapes', help='依幾何特徵找方塊')
    s.add_argument('keywords', nargs='*')
    s.add_argument('--kind', nargs='+', choices=list(KIND_ZH), help='plate 薄片 rod 細桿 small 小件 partial 部分 flat 平貼面 cross 十字面 full 整塊')
    s.add_argument('--touch', nargs='+', choices=['down', 'up', 'side', 'none'], help='外型貼到格子的哪一面（可放在哪裡的線索）')
    s.add_argument('--max-vol', type=float, help='佔格子體積的上限 0–1')
    s.add_argument('--min-vol', type=float)
    s.add_argument('--max-dim', type=float, help='最長邊上限（1/16 格）')
    s.add_argument('--glow', action='store_true', help='會發光')
    s.add_argument('--holes', type=float, help='貼圖透空比例至少多少')
    s.add_argument('--hollow', action='store_true', help='有內膛（鍋、漏斗、堆肥桶這類，裡面可以再塞東西或光）')
    s.add_argument('--hue', nargs='+')
    s.add_argument('--no-approx', action='store_true', help='排除渲染器只能近似繪製的方塊')
    s.add_argument('--only-touch', nargs='+', choices=['down', 'up', 'side'], help='只貼這些面（例如 --only-touch up 找純吊掛的）')
    s.add_argument('--default-only', action='store_true', help='只看預設狀態（較快）；預設會把每個方塊的各種狀態都展開來找')
    s.add_argument('--expand', action='store_true', help='不要把同形的方塊收成一組，全部列出')
    s.add_argument('--limit', type=int, default=80)
    s.add_argument('--sheet', help='輸出立體小圖表')
    s.add_argument('--sheet-limit', type=int, default=40)
    s.add_argument('--columns', type=int, default=8)
    s = sub.add_parser('combo', help='前後疊層的排列組合矩陣')
    s.add_argument('--back', nargs='+', required=True, help='後層（通常是實色、花紋或發光方塊）')
    s.add_argument('--front', nargs='+', help='前層（通常是鏤空、薄片、部分方塊）')
    s.add_argument('--over', help='再往前一層（全部共用）')
    s.add_argument('--wall', default='gray_concrete', help='最後面的底牆')
    s.add_argument('--patch', default='3x3', help='每格試片的寬x高')
    s.add_argument('--time', default='both', choices=['day', 'night', 'both'])
    s.add_argument('--cell', type=int, default=300)
    s.add_argument('--out', required=True)
    a = ap.parse_args()
    lib = TextureLibrary(a.cache)
    check_names(a.metadata, a.blocks if a.cmd == 'forms' else a.back + (a.front or []) + ([a.over] if a.over else []) + [a.wall]
                if a.cmd == 'combo' else [])
    {'forms': cmd_forms, 'shapes': cmd_shapes, 'combo': cmd_combo}[a.cmd](a, lib)


if __name__ == '__main__':
    main()
