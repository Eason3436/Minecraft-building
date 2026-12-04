"""方塊建築共用核心：世界陣列、調色盤、方向輔助、形狀工具、連接/樓梯轉角、NBT 序列化與檢查。不依賴 amulet_nbt。"""
import json, struct, random
from collections import deque
from pathlib import Path
import numpy as np

HERE = Path(__file__).parent
BLOCK_VERSION = (1 << 24) | (26 << 16) | (60 << 8)
NAMESPACE = 'blockarch_261204'

_meta = json.loads((HERE / 'mojang-blocks.json').read_text(encoding='utf8'))
DEFS = {v['name']: v for v in _meta['data_items']}
PROPS = {v['name']: v for v in _meta['block_properties']}
_DEFAULTS = {'pillar_axis': 'y', 'persistent_bit': True, 'update_bit': False, 'minecraft:vertical_half': 'bottom'}

DIRS = {'n': (0, -1), 'e': (1, 0), 's': (0, 1), 'w': (-1, 0)}
OPP = {'n': 's', 's': 'n', 'e': 'w', 'w': 'e'}
CCW = {'n': 'w', 'w': 's', 's': 'e', 'e': 'n'}      # 逆時針（面向該方向時的左手）
FULL = {'n': 'north', 'e': 'east', 's': 'south', 'w': 'west'}
WEIRDO = {'e': 0, 'w': 1, 's': 2, 'n': 3}
WEIRDO_R = {v: k for k, v in WEIRDO.items()}
FACING6 = {'d': 0, 'u': 1, 'n': 2, 's': 3, 'w': 4, 'e': 5}


class World:
    def __init__(self, size, seed=1):
        self.size = tuple(size)
        self.a = np.zeros(self.size, dtype=np.uint16)
        self.w2 = np.zeros(self.size, dtype=bool)        # 次層放水（含水方塊）
        self.void = np.zeros(self.size, dtype=bool)      # 主層寫 -1（保留原地形）
        self.pal = [('minecraft:air', {})]
        self.lookup = {('minecraft:air', ()): 0}
        self.names = ['air']
        self.rng = random.Random(seed)
        self.ox = self.oy = self.oz = 0                   # put/get 的座標偏移（建築局部座標用）

    # ---------- 調色盤 ----------
    def B(self, name, **st):
        full = name if ':' in name else 'minecraft:' + name
        if full not in DEFS:
            raise ValueError('未知方塊 ' + name)
        allowed = [p['name'] for p in DEFS[full]['properties']]
        st = {('minecraft:' + k if ('minecraft:' + k) in allowed and k not in allowed else k): v for k, v in st.items()}
        bad = set(st) - set(allowed)
        if bad:
            raise ValueError(f'{name} 沒有 state {bad}；可用 {allowed}')
        vals = {k: PROPS[k]['values'][0]['value'] for k in allowed}
        for k, v in _DEFAULTS.items():
            if k in vals:
                vals[k] = v
        vals.update(st)
        for k, v in vals.items():
            ok = [a['value'] for a in PROPS[k]['values']]
            if v not in ok or type(v) is not type(ok[0]):
                raise ValueError(f'{name} {k}={v!r} 不合法；可用 {ok}')
        key = (full, tuple(sorted(vals.items())))
        if key not in self.lookup:
            self.lookup[key] = len(self.pal)
            self.pal.append((full, vals))
            self.names.append(full[10:])
        return self.lookup[key]

    def inb(self, x, y, z):
        x += self.ox; y += self.oy; z += self.oz
        return 0 <= x < self.size[0] and 0 <= y < self.size[1] and 0 <= z < self.size[2]

    def put(self, x, y, z, b, keep=False):
        """越界靜默忽略；keep=True 只在空氣處放。b 可為索引或回傳索引的函式。"""
        x += self.ox; y += self.oy; z += self.oz
        if 0 <= x < self.size[0] and 0 <= y < self.size[1] and 0 <= z < self.size[2]:
            if keep and self.a[x, y, z] != 0:
                return
            self.a[x, y, z] = b() if callable(b) else b

    def get(self, x, y, z):
        x += self.ox; y += self.oy; z += self.oz
        if 0 <= x < self.size[0] and 0 <= y < self.size[1] and 0 <= z < self.size[2]:
            return int(self.a[x, y, z])
        return 0

    def name(self, x, y, z):
        return self.names[self.get(x, y, z)]

    def box(self, x0, y0, z0, x1, y1, z1, b, keep=False):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for z in range(min(z0, z1), max(z0, z1) + 1):
                for y in range(min(y0, y1), max(y0, y1) + 1):
                    self.put(x, y, z, b, keep)

    def col(self, x, z, y0, y1, b, keep=False):
        for y in range(y0, y1 + 1):
            self.put(x, y, z, b, keep)

    def cells(self, cells, y0, y1, b, keep=False):
        for (x, z) in cells:
            for y in range(y0, y1 + 1):
                self.put(x, y, z, b, keep)

    def mix(self, *pairs):
        """mix((blk,weight),...) -> 取樣函式（固定 seed）"""
        blks = [p[0] for p in pairs]; ws = [p[1] for p in pairs]
        return lambda: self.rng.choices(blks, ws)[0]

    # ---------- 方向性方塊 ----------
    def stairs(self, mat, asc, upside=False):
        """asc＝高側（背側）所朝方向。"""
        return self.B(mat, weirdo_direction=WEIRDO[asc], upside_down_bit=upside)

    def slab(self, mat, top=False):
        return self.B(mat, vertical_half='top' if top else 'bottom')

    def trapdoor(self, mat, d, open=True, top=False):
        return self.B(mat, direction={'e': 0, 'w': 1, 's': 2, 'n': 3}[d], open_bit=open, upside_down_bit=top)

    def log(self, mat, axis='y'):
        return self.B(mat, pillar_axis=axis)

    def door(self, x, y, z, mat, out, hinge=False):
        cd = {'s': 'east', 'w': 'south', 'n': 'west', 'e': 'north'}[out]
        self.put(x, y, z, self.B(mat, cardinal_direction=cd, upper_block_bit=False, door_hinge_bit=hinge))
        self.put(x, y + 1, z, self.B(mat, cardinal_direction=cd, upper_block_bit=True, door_hinge_bit=hinge))

    def ladder(self, facing):
        return self.B('ladder', facing_direction=FACING6[facing])

    def facing(self, mat, d, **st):
        return self.B(mat, cardinal_direction=FULL[d], **st)

    def rod(self, mat, d='u'):
        return self.B(mat, facing_direction=FACING6[d])

    def lantern(self, hanging=False, soul=False):
        return self.B('soul_lantern' if soul else 'lantern', hanging=hanging)

    def candle(self, color, n=1, lit=True):
        return self.B((color + '_candle') if color else 'candle', candles=n - 1, lit=lit)

    # ---------- 連接狀態 ----------
    NONSOLID = ('air', '_pane', '_bars', '_wall', 'fence', 'carpet', 'torch', 'lantern', 'candle', 'flower', 'sapling',
                'grass', 'fern', 'water', 'lava', 'rail', 'vine', 'button', 'pressure_plate', 'snow_layer', 'waterlily',
                'pot', 'petals', 'lichen', 'slab', 'stairs', 'trapdoor', 'door', 'ladder', 'leaves', 'chain', 'bed',
                'sign', 'banner', 'bush', 'campfire', 'bell', 'lever', 'rod', 'azalea', 'scaffolding', 'cauldron',
                'anvil', 'grindstone', 'lectern', 'chest', 'hopper', 'roots', 'sprouts', 'fungus', 'fire', 'cluster',
                'enchanting_table', 'brewing_stand', 'stonecutter', 'light_block', 'web')

    def solid_table(self):
        s = np.array([not any(k in n for k in self.NONSOLID) or n in ('grass_block', 'double_slab') for n in self.names])
        s[0] = False
        return s

    def auto_connect(self):
        X, Y, Z = self.size
        names = self.names
        pad = [False] * 4096
        solid = np.array(list(self.solid_table()) + pad)
        linkable = np.array([any(s in n for s in ('_pane', '_bars')) or n.endswith('_wall') for n in names] + pad)
        fence = np.array([n.endswith('_fence') or n.endswith('_fence_gate') for n in names] + pad)
        isconn = np.array([any(k.startswith('minecraft:connection_') or k.startswith('wall_connection_type_') for k in st) and 'fire' != n
                           for (_, st), n in zip(self.pal, names)])
        isfence = [n.endswith('_fence') for n in names]
        iswall = [n.endswith('_wall') for n in names]
        xs, ys, zs = np.nonzero(isconn[self.a])
        changed = 0
        a = self.a
        for x, y, z in zip(xs.tolist(), ys.tolist(), zs.tolist()):
            k = int(a[x, y, z]); name, st = self.pal[k]
            new = dict(st)
            fz = isfence[k]; wl = iswall[k]
            links = 0
            for d, (dx, dz) in (('east', (1, 0)), ('west', (-1, 0)), ('south', (0, 1)), ('north', (0, -1))):
                nx, nz = x + dx, z + dz
                nk = int(a[nx, y, nz]) if 0 <= nx < X and 0 <= nz < Z else 0
                if fz:
                    link = bool(solid[nk] or fence[nk])
                elif wl:
                    link = bool(solid[nk] or linkable[nk] or (fence[nk] and names[nk].endswith('gate')))
                else:
                    link = bool(solid[nk] or linkable[nk])
                if 'minecraft:connection_' + d in st:
                    new['minecraft:connection_' + d] = link
                else:
                    ab = int(a[x, y + 1, z]) if y + 1 < Y else 0
                    new['wall_connection_type_' + d] = ('tall' if (solid[ab] or linkable[ab]) else 'short') if link else 'none'
                links += link
            if 'wall_post_bit' in st:
                ew = new['wall_connection_type_east'] != 'none' and new['wall_connection_type_west'] != 'none'
                ns = new['wall_connection_type_north'] != 'none' and new['wall_connection_type_south'] != 'none'
                ab = int(a[x, y + 1, z]) if y + 1 < Y else 0
                new['wall_post_bit'] = not ((ew and links == 2) or (ns and links == 2)) or bool(solid[ab]) or (ab != 0 and not linkable[ab])
            if new != st:
                a[x, y, z] = self.B(name, **new); changed += 1
        return changed

    def auto_stairs(self):
        """依鄰接樓梯計算 minecraft:corner（Java 版 StairBlock 形狀規則）。"""
        X, Y, Z = self.size
        a = self.a
        info = {}
        for k, (name, st) in enumerate(self.pal):
            if 'weirdo_direction' in st and 'minecraft:corner' in st:
                info[k] = (WEIRDO_R[st['weirdo_direction']], st['upside_down_bit'])
        if not info:
            return 0
        isst = np.zeros(len(self.pal) + 4096, bool)
        isst[list(info)] = True
        xs, ys, zs = np.nonzero(isst[a])
        def at(x, y, z):
            if 0 <= x < X and 0 <= z < Z:
                return info.get(int(a[x, y, z]))
            return None
        changed = 0
        todo = []
        for x, y, z in zip(xs.tolist(), ys.tolist(), zs.tolist()):
            k = int(a[x, y, z]); f, half = info[k]
            def can(d):
                dx, dz = DIRS[d]; s = at(x + dx, y, z + dz)
                return s is None or s[0] != f or s[1] != half
            shape = 'none'
            dx, dz = DIRS[f]
            b = at(x + dx, y, z + dz)
            if b and b[1] == half and (b[0] in 'ns') != (f in 'ns') and can(OPP[b[0]]):
                shape = 'outer_left' if b[0] == CCW[f] else 'outer_right'
            else:
                fr = at(x - dx, y, z - dz)
                if fr and fr[1] == half and (fr[0] in 'ns') != (f in 'ns') and can(fr[0]):
                    shape = 'inner_left' if fr[0] == CCW[f] else 'inner_right'
            name, st = self.pal[k]
            if st['minecraft:corner'] != shape:
                todo.append((x, y, z, name, dict(st, **{'minecraft:corner': shape})))
        for x, y, z, name, st in todo:
            a[x, y, z] = self.B(name, **st); changed += 1
        return changed

    # ---------- 統計 ----------
    def stats(self, skip=()):
        cnt = np.bincount(self.a.ravel(), minlength=len(self.pal))
        by = {}
        for i, c in enumerate(cnt):
            if i and c:
                by[self.names[i]] = by.get(self.names[i], 0) + int(c)
        tot = sum(v for k, v in by.items() if k not in skip) or 1
        top = sorted(((k, v) for k, v in by.items() if k not in skip), key=lambda kv: -kv[1])[:8]
        return {'distinct': len(by), 'variants': len(self.pal) - 1, 'placed': sum(by.values()),
                'top': [(k, v, round(v / tot, 3)) for k, v in top]}

    # ---------- NBT ----------
    def to_bytes(self, origin=(0, 0, 0)):
        sub = self.a; sw = self.w2
        used = np.unique(sub)
        water = self.B('water')
        remap = np.zeros(len(self.pal), dtype=np.int32)
        local = []
        for g in used.tolist():
            remap[g] = len(local); local.append(g)
        if sw.any() and water not in local:
            remap[water] = len(local); local.append(water)
        prim = remap[sub].astype('<i4')
        prim[self.void & (sub == 0)] = -1
        sec = np.where(sw & (sub != water), remap[water], -1).astype('<i4')
        size = sub.shape
        out = bytearray()
        def s(v):
            b = v.encode('utf8'); return struct.pack('<H', len(b)) + b
        def tag(t, name):
            return bytes([t]) + s(name)
        def ilist(name, arr):
            return tag(9, name) + bytes([3]) + struct.pack('<i', len(arr)) + struct.pack('<%di' % len(arr), *arr)
        out += tag(10, '')
        out += tag(3, 'format_version') + struct.pack('<i', 1)
        out += ilist('size', list(size))
        out += tag(10, 'structure')
        out += tag(9, 'block_indices') + bytes([9]) + struct.pack('<i', 2)
        for arr in (prim, sec):
            flat = np.ascontiguousarray(arr).ravel()      # x*(Y*Z)+y*Z+z
            out += bytes([3]) + struct.pack('<i', flat.size) + flat.tobytes()
        out += tag(9, 'entities') + bytes([10]) + struct.pack('<i', 0)
        out += tag(10, 'palette') + tag(10, 'default')
        out += tag(9, 'block_palette') + bytes([10]) + struct.pack('<i', len(local))
        for g in local:
            name, st = self.pal[g]
            out += tag(8, 'name') + s(name)
            out += tag(10, 'states')
            for k, v in st.items():
                if isinstance(v, bool):
                    out += tag(1, k) + bytes([int(v)])
                elif isinstance(v, int):
                    out += tag(3, k) + struct.pack('<i', v)
                else:
                    out += tag(8, k) + s(v)
            out += b'\x00'
            out += tag(3, 'version') + struct.pack('<i', BLOCK_VERSION)
            out += b'\x00'
        out += tag(10, 'block_position_data') + b'\x00'
        out += b'\x00'      # default
        out += b'\x00'      # palette
        out += b'\x00'      # structure
        out += ilist('structure_world_origin', list(origin))
        out += b'\x00'
        return bytes(out), size, [self.pal[g] for g in local]


def parse_nbt(raw):
    """極簡 little-endian NBT 解析（驗證用）。int list 回 numpy。"""
    pos = 0
    def rd(fmt):
        nonlocal pos
        v = struct.unpack_from('<' + fmt, raw, pos); pos += struct.calcsize('<' + fmt); return v[0]
    def rs():
        nonlocal pos
        n = rd('H'); v = raw[pos:pos + n].decode('utf8'); pos += n; return v
    def payload(t):
        nonlocal pos
        if t == 1: return ('b', rd('b'))
        if t == 2: return rd('h')
        if t == 3: return rd('i')
        if t == 4: return rd('q')
        if t == 5: return rd('f')
        if t == 6: return rd('d')
        if t == 8: return rs()
        if t == 9:
            et = rd('B'); n = rd('i')
            if et == 3:
                v = np.frombuffer(raw, dtype='<i4', count=n, offset=pos); pos += 4 * n; return v
            return [payload(et) for _ in range(n)]
        if t == 10:
            d = {}
            while True:
                tt = rd('B')
                if tt == 0: return d
                k = rs(); d[k] = payload(tt)
        raise ValueError('tag %d' % t)
    t = rd('B'); assert t == 10; rs()
    root = payload(10)
    assert pos == len(raw), '尾端有多餘位元組'
    return root


# ---------- 形狀工具（回傳 (x,z) 集合） ----------
def disc(cx, cz, r2):
    r = int(r2 ** 0.5) + 1
    return {(cx + dx, cz + dz) for dx in range(-r, r + 1) for dz in range(-r, r + 1) if dx * dx + dz * dz <= r2}

R7, R9, R11, R5 = 12.5, 20.5, 30.5, 6.5      # 直徑 7 / 9 / 11 / 5 的圓盤半徑平方


def rect(x0, z0, x1, z1):
    return {(x, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)}


def dilate(cells, n=1, diag=False):
    out = set(cells)
    nb = [(1, 0), (-1, 0), (0, 1), (0, -1)] + ([(1, 1), (1, -1), (-1, 1), (-1, -1)] if diag else [])
    for _ in range(n):
        out |= {(x + dx, z + dz) for (x, z) in out for dx, dz in nb}
    return out


def edge(cells):
    """集合中有 4 鄰不在集合內的格"""
    return {(x, z) for (x, z) in cells if any((x + dx, z + dz) not in cells for dx, dz in DIRS.values())}


def toward(cell, inside):
    """ring 格朝向 inside 集合的方向字母（優先唯一 4 鄰；否則 None）"""
    x, z = cell
    ds = [d for d, (dx, dz) in DIRS.items() if (x + dx, z + dz) in inside]
    return ds[0] if len(ds) == 1 else (ds[0] if ds else None)


def toward_center(cell, cx, cz):
    dx, dz = cell[0] - cx, cell[1] - cz
    if abs(dx) >= abs(dz):
        return 'w' if dx > 0 else 'e'
    return 'n' if dz > 0 else 's'


def noise3(shape, scale, seed):
    """三維值雜訊 0..1（塊狀斑駁用）"""
    rs = np.random.RandomState(seed)
    g = rs.rand(*(int(s / scale) + 3 for s in shape))
    idx = [np.arange(s) / scale for s in shape]
    i0 = [i.astype(int) for i in idx]; f = [i - j for i, j in zip(idx, i0)]
    f = [t * t * (3 - 2 * t) for t in f]
    out = np.zeros(shape)
    for dx in (0, 1):
        wx = (f[0] if dx else 1 - f[0])[:, None, None]
        for dy in (0, 1):
            wy = (f[1] if dy else 1 - f[1])[None, :, None]
            for dz in (0, 1):
                wz = (f[2] if dz else 1 - f[2])[None, None, :]
                out += g[np.ix_(i0[0] + dx, i0[1] + dy, i0[2] + dz)] * wx * wy * wz
    return out


# ---------- 檢查 ----------
PASSABLE = ('air', 'short_grass', 'tall_grass', 'fern', 'carpet', 'ladder', '_door', 'dry_grass', 'sprouts', 'roots',
            'light_block', 'fungus', 'pressure_plate', 'candle', 'chain', 'rod')


def walk(W, start, extra_pass=()):
    """步行 BFS（可上 1 格、可下 3 格、梯子可攀）。回傳 seen 陣列（世界座標）。"""
    X, Y, Z = W.size
    names = W.names
    ps = np.array([n == 'air' or any(p in n for p in PASSABLE[1:] + tuple(extra_pass)) for n in names])
    stand = ~ps
    for i, n in enumerate(names):
        if n in ('water', 'lava', 'fire', 'magma') or 'pane' in n or n == 'iron_bars':
            stand[i] = False
            ps[i] = False
        if 'campfire' in n or 'candle' in n or 'chain' in n or n.endswith('_rod'):
            ps[i] = False; stand[i] = False
    lad = np.array(['ladder' in n for n in names])
    a = W.a
    P = ps[a]; S = stand[a]; L = lad[a]
    seen = np.zeros(a.shape, bool)
    def ok(x, y, z):
        return 0 <= x < X and 1 <= y < Y - 1 and 0 <= z < Z and P[x, y, z] and P[x, y + 1, z] and (S[x, y - 1, z] or L[x, y, z])
    assert ok(*start), ('起點不可站', start, names[a[start]], names[a[start[0], start[1] - 1, start[2]]])
    q = deque([start]); seen[start] = True
    while q:
        x, y, z = q.popleft()
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, nz = x + dx, z + dz
            if not (0 <= nx < X and 0 <= nz < Z):
                continue
            for dy in (0, 1, -1, -2, -3):
                ny = y + dy
                if ny < 1 or ny >= Y - 1:
                    continue
                if dy == 1 and not P[x, y + 2, z]:
                    continue
                if dy < 0 and not all(P[nx, ny + k, nz] for k in range(1, -dy + 2)):
                    continue
                if ok(nx, ny, nz):
                    if not seen[nx, ny, nz]:
                        seen[nx, ny, nz] = True; q.append((nx, ny, nz))
                    break
        if L[x, y, z] or (y + 1 < Y and L[x, y + 1, z]) or L[x, y - 1, z]:
            for dy in (1, -1):
                ny = y + dy
                if 1 <= ny < Y - 1 and P[x, ny, z] and P[x, ny + 1, z] and not seen[x, ny, z] and (L[x, ny, z] or L[x, y, z]):
                    seen[x, ny, z] = True; q.append((x, ny, z))
    return seen


def liquid_leaks(W, liquid='lava'):
    """靜止液體來源（depth 0）四周與下方若是可流入的空氣類就回報。落下柱（depth>=8）只檢查底部。"""
    X, Y, Z = W.size
    names = W.names
    a = W.a
    flow = np.array([n == 'air' or any(k in n for k in ('grass', 'fern', 'carpet', 'torch', 'sprouts', 'roots', 'fire', 'light_block')) and n != 'grass_block' for n in names])
    isl = np.array([n == liquid for n in names])
    depth = np.array([st.get('liquid_depth', 0) if n == liquid else -1 for (_, st), n in zip(W.pal, names)])
    bad = []
    xs, ys, zs = np.nonzero(isl[a])
    for x, y, z in zip(xs.tolist(), ys.tolist(), zs.tolist()):
        d = depth[a[x, y, z]]
        if y == 0:
            # 最底層的液體由放置處的原地形承接，只檢查四周
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, nz = x + dx, z + dz
                if not (0 <= nx < X and 0 <= nz < Z) or flow[a[nx, y, nz]]:
                    bad.append(((x, y, z), 'side', (nx, y, nz)))
            continue
        below = a[x, y - 1, z]
        if d >= 8:
            if flow[below]:
                bad.append(((x, y, z), 'fall-open'))
            elif not isl[below]:
                bad.append(((x, y, z), 'fall-on-solid:' + names[below]))
            continue
        if flow[below]:
            # 來源下方是空氣：只允許下方接著落下柱（由生成器預填），否則視為外流
            bad.append(((x, y, z), 'down'))
            continue
        if isl[below] and depth[below] >= 8:
            continue        # 簾幕頂端的來源：只往下流
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, nz = x + dx, z + dz
            if not (0 <= nx < X and 0 <= nz < Z) or flow[a[nx, y, nz]]:
                bad.append(((x, y, z), 'side', (nx, y, nz)))
    return bad
