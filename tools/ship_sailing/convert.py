"""船隻結構 → 航行實體素材轉換器。

讀 structures/<船>/<船>.mcpack 裡的 .mcstructure，輸出：
  RP/models/entity/<key>.geo.json      外觀模型（只留外面看得到的面，同材質合併成大片）
  RP/textures/entity/eason_ship/<key>.png  材質圖集（每種方塊貼圖 8×8 格重複鋪好）
  BP/scripts/ships_data.js             船體遮罩（哪些格子屬於船）、樞紐、探針方塊
  BP/structures/eason_ship/<key>.mcstructure  原始結構（第一次放船用）

座標約定見 work/航海船隻/build_plan.md：
  模型 x = -(lx + 0.5 - pivot_x) * 16（基岩版幾何的 X 與世界相反）
  模型 y = (ly - (water_y + 1)) * 16，模型 z = (lz + 0.5 - pivot_z) * 16（船首在 -Z＝實體前方）

方塊貼圖取自 Mojang/bedrock-samples（快取在 work/航海船隻/tex_cache，不提交）。
用法：python tools/ship_sailing/convert.py
"""
import io, json, re, sys, urllib.request, zipfile
from collections import Counter
from pathlib import Path

import amulet_nbt as nbt
import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8')
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BP, RP = HERE / 'BP', HERE / 'RP'
CACHE = ROOT / 'work' / '航海船隻' / 'tex_cache'
SAMPLES = 'https://raw.githubusercontent.com/Mojang/bedrock-samples/main/resource_pack/'

TILE = 16          # 每格貼圖像素
REP = 8            # 圖集每種貼圖鋪 8×8 格 → 合併面最大 8×8 格
REGION = TILE * REP
BG = (38, 30, 24)  # 透明處底色（玻璃、活板門的洞看起來是暗的船艙）


# ───────────── 讀結構 ─────────────

def read_structure(mcpack, inner):
    with zipfile.ZipFile(ROOT / mcpack) as z:
        raw = z.read(inner)
    root = nbt.load(raw, compressed=False, little_endian=True).compound
    size = [int(v) for v in root['size']]
    st = root['structure']
    pal = []
    for e in st['palette']['default']['block_palette']:
        name = str(e['name']).split(':', 1)[1]
        pal.append((name, dict(e['states'].items())))
    idx = np.array([int(v) for v in st['block_indices'][0]], dtype=np.int32).reshape(size)
    return raw, size, pal, idx


def norm_states(pal):
    """amulet 的 tag 轉成 Python 值（字串去掉引號、數字轉 int）。"""
    out = []
    for name, st in pal:
        d = {}
        for k, v in st.items():
            s = str(v)
            m = re.fullmatch(r'"(.*)"', s)
            if m:
                d[k] = m.group(1)
            else:
                m = re.fullmatch(r'(-?\d+)[bsLl]?', s)
                d[k] = int(m.group(1)) if m else s
        out.append((name, d))
    return out


# ───────────── 方塊形狀 ─────────────

NONE_KEYS = ('web', 'candle', 'lever', 'brewing_stand', 'campfire', 'button', 'torch', 'sign', 'banner', 'flower', 'grindstone')


def shape_of(name, st):
    if name in ('air', 'structure_void', 'water', 'flowing_water'):
        return 'air'
    if name.endswith('_trapdoor'):
        return 'none' if st.get('open_bit') else 'trap'
    if name.endswith('_slab'):
        return 'slab'
    if name.endswith('_carpet'):
        return 'carpet'
    if name.endswith('_fence'):
        return 'fence'
    if name == 'iron_bars':
        return 'pane'
    if name in ('iron_chain', 'chain'):
        return 'chain'
    if name.endswith('lantern'):
        return 'lantern'
    if name == 'bell':
        return 'bell'
    if name in ('decorated_pot', 'flower_pot'):
        return 'pot'
    if name == 'bed':
        return 'bed'
    if any(k in name for k in NONE_KEYS):
        return 'none'
    return 'full'   # 含樓梯、門、梯子、玻璃板（以不透明方塊表示）


# ───────────── 貼圖 ─────────────

def load_json_c(text):
    return json.loads(re.sub(r'//[^\n]*', '', text))


def fetch(rel):
    """下載 bedrock-samples 的檔案到快取，回傳本機路徑；找不到回傳 None。"""
    for ext in ('', '.png', '.tga'):
        p = CACHE / (rel + ext)
        if p.exists() and p.stat().st_size:
            return p
    for ext in ('', '.png', '.tga') if not rel.endswith('.json') else ('',):
        url = SAMPLES + rel + ext
        try:
            data = urllib.request.urlopen(url, timeout=30).read()
        except Exception:
            continue
        p = CACHE / (rel + ext)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        return p
    return None


class Textures:
    def __init__(self):
        self.blocks = load_json_c(fetch('blocks.json').read_text(encoding='utf-8'))
        self.terrain = load_json_c(fetch('textures/terrain_texture.json').read_text(encoding='utf-8'))['texture_data']
        self.tiles = {}

    def path_of(self, key, variant=0):
        t = self.terrain.get(key, {}).get('textures')
        if isinstance(t, list):
            t = t[min(variant, len(t) - 1)]
        if isinstance(t, dict):
            t = t.get('path')
        return t

    def face_key(self, name, st, face):
        """face: up/down/side。回傳 terrain 路徑（textures/blocks/...）。"""
        if name in ('spruce_door', 'iron_door', 'oak_door', 'dark_oak_door'):
            kind = {'spruce_door': 'spruce', 'iron_door': 'iron', 'oak_door': 'wood', 'dark_oak_door': 'dark_oak'}[name]
            return f"textures/blocks/door_{kind}_{'upper' if st.get('upper_block_bit') else 'lower'}"
        if name == 'barrel':
            return 'textures/blocks/barrel_top' if face != 'side' else 'textures/blocks/barrel_side'
        if name == 'bed':
            return 'textures/blocks/wool_colored_red'
        if name in ('iron_chain', 'chain'):
            return 'textures/blocks/iron_block'
        if name == 'bell':
            return 'textures/blocks/gold_block'
        if name.endswith('lantern'):
            return 'textures/blocks/lantern'
        e = self.blocks.get(name, {})
        tx = e.get('textures')
        if isinstance(tx, dict):
            k = tx.get(face) or tx.get('east') or tx.get('side') or next(iter(tx.values()))
        else:
            k = tx
        p = self.path_of(k) if k else None
        return p or 'textures/blocks/planks_oak'

    def tile(self, path, rot=False):
        key = (path, rot)
        if key not in self.tiles:
            f = fetch('/'.join(path.split('/')))
            if f is None:
                print('  找不到貼圖', path, '→ 用橡木板')
                f = fetch('textures/blocks/planks_oak')
            im = Image.open(f).convert('RGBA')
            w, h = im.size
            if path.endswith('lantern'):
                im = im.crop((0, 2, 6, 9)).resize((16, 16), Image.NEAREST)   # 燈籠貼圖是零件拼圖，取燈身
            elif w != h:
                im = im.crop((0, 0, w, w))                                   # 動畫貼圖取第一格
            im = im.resize((TILE, TILE), Image.NEAREST)
            bg = Image.new('RGBA', im.size, BG + (255,))
            im = Image.alpha_composite(bg, im).convert('RGB')
            if rot:
                im = im.transpose(Image.ROTATE_90)
            self.tiles[key] = im
        return self.tiles[key]


# ───────────── 外部可見性 ─────────────

def exterior(shape, size):
    """從結構外框灌水：非 full、非 trap 的格子可通過。回傳可通過且連到外面的格子。"""
    X, Y, Z = size
    passable = ~np.isin(shape, ('full', 'trap'))
    ext = np.zeros((X, Y, Z), bool)
    stack = []
    for x in range(X):
        for y in range(Y):
            for z in range(Z):
                if (x in (0, X - 1) or y in (0, Y - 1) or z in (0, Z - 1)) and passable[x, y, z]:
                    ext[x, y, z] = True
                    stack.append((x, y, z))
    while stack:
        x, y, z = stack.pop()
        for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            a, b, c = x + dx, y + dy, z + dz
            if 0 <= a < X and 0 <= b < Y and 0 <= c < Z and passable[a, b, c] and not ext[a, b, c]:
                ext[a, b, c] = True
                stack.append((a, b, c))
    return ext


# ───────────── 主程式 ─────────────

DIRS = [  # 名稱、法線軸、正負
    ('px', 0, 1), ('nx', 0, -1), ('py', 1, 1), ('ny', 1, -1), ('pz', 2, 1), ('nz', 2, -1),
]
FACE_KEYS = {0: ('east', 'west'), 1: ('up', 'down'), 2: ('north', 'south')}


def log_axis(name, st):
    if ('_log' in name or name.endswith('basalt') or name == 'hay_block') and 'pillar_axis' in st:
        return 'xyz'.index(st['pillar_axis'])
    return None


def face_texture(T, name, st, axis_n):
    """法線軸 axis_n 的面要用哪張貼圖、要不要轉 90°。"""
    a = log_axis(name, st)
    if a is None:
        face = 'up' if axis_n == 1 else 'side'
        return T.face_key(name, st, face), False
    if axis_n == a:
        return T.face_key(name, st, 'up'), False
    side = T.face_key(name, st, 'side')
    v_axis = 1 if axis_n in (0, 2) else 2       # 側面的貼圖縱向＝y；上下面的縱向＝z
    return side, a != v_axis


class Atlas:
    def __init__(self, T):
        self.T = T
        self.regions = {}

    def region(self, path, rot):
        key = (path, rot)
        if key not in self.regions:
            self.regions[key] = len(self.regions)
        return self.regions[key]

    def build(self):
        n = len(self.regions)
        cols = 8
        rows = (n + cols - 1) // cols
        hpx = 1 << max(0, (rows * REGION - 1).bit_length())   # 高度補到 2 的次方
        img = Image.new('RGB', (cols * REGION, hpx), BG)
        for (path, rot), i in self.regions.items():
            t = self.T.tile(path, rot)
            ox, oy = (i % cols) * REGION, (i // cols) * REGION
            for a in range(REP):
                for b in range(REP):
                    img.paste(t, (ox + a * TILE, oy + b * TILE))
        self.cols = cols
        return img

    def uv(self, idx):
        return (idx % 8) * REGION, (idx // 8) * REGION


def convert(cfg):
    key = cfg['key']
    print(f'== {key}: {cfg["mcpack"]}')
    raw, size, pal, idx = read_structure(cfg['mcpack'], cfg['inner'])
    pal = norm_states(pal)
    X, Y, Z = size
    names = [p[0] for p in pal]
    shapes = np.array([shape_of(n, s) for n, s in pal] + ['air'])
    shape = shapes[idx]                       # idx -1 → 最後一個 'air'
    void = idx < 0
    ext = exterior(shape, size)

    T = Textures()
    atlas = Atlas(T)
    water_y = cfg['water_y']
    px, pz = cfg['pivot']
    base_y = water_y + 1
    pxc, pzc = px + 0.5, pz + 0.5

    def model_box(x0, x1, y0, y1, z0, z1):
        """結構座標（格，可含小數）→ 模型 origin/size（像素）。"""
        mx0, mx1 = -(x1 - pxc) * 16, -(x0 - pxc) * 16
        o = [mx0, (y0 - base_y) * 16, (z0 - pzc) * 16]
        s = [mx1 - mx0, (y1 - y0) * 16, (z1 - z0) * 16]
        return [round(v, 3) for v in o], [round(v, 3) for v in s]

    cubes = []

    # 1) 完整方塊：朝外的面，同貼圖合併成 ≤8×8 的平面
    for dname, axn, sgn in DIRS:
        u_ax, v_ax = [a for a in (0, 1, 2) if a != axn]
        planes = {}
        it = np.argwhere(shape == 'full')
        for x, y, z in it:
            c = [x, y, z]
            nb = c.copy(); nb[axn] += sgn
            inside = 0 <= nb[0] < X and 0 <= nb[1] < Y and 0 <= nb[2] < Z
            if inside and not ext[nb[0], nb[1], nb[2]]:
                continue
            nm, st = pal[idx[x, y, z]]
            tex = face_texture(T, nm, st, axn)
            plane = c[axn] + (1 if sgn > 0 else 0)
            planes.setdefault(plane, {})[(c[u_ax], c[v_ax])] = tex
        for plane, cells in planes.items():
            used = set()
            for (u, v) in sorted(cells):
                if (u, v) in used:
                    continue
                tex = cells[(u, v)]
                w = 1
                while w < REP and cells.get((u + w, v)) == tex and (u + w, v) not in used:
                    w += 1
                h = 1
                while h < REP and all(cells.get((u + i, v + h)) == tex and (u + i, v + h) not in used for i in range(w)):
                    h += 1
                for i in range(w):
                    for j in range(h):
                        used.add((u + i, v + j))
                lo = [0, 0, 0]; hi = [0, 0, 0]
                lo[axn] = hi[axn] = plane
                lo[u_ax], hi[u_ax] = u, u + w
                lo[v_ax], hi[v_ax] = v, v + h
                o, s = model_box(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])
                ri = atlas.region(*tex)
                uu, vv = atlas.uv(ri)
                fk = FACE_KEYS[axn]
                dims = {0: (s[2], s[1]), 1: (s[0], s[2]), 2: (s[0], s[1])}[axn]
                face = {'uv': [uu, vv], 'uv_size': [abs(dims[0]), abs(dims[1])]}
                cubes.append({'origin': o, 'size': s, 'uv': {fk[0]: face, fk[1]: dict(face)}})
    n_faces = len(cubes)

    # 2) 小物件：欄杆、鐵欄、鎖鏈、燈籠、鐘、陶罐、床、半磚、地毯、活板門
    def solidish(x, y, z):
        if not (0 <= x < X and 0 <= y < Y and 0 <= z < Z):
            return False
        return shape[x, y, z] in ('full', 'fence', 'pane')

    def small(x, y, z, b, tex):
        """b = (x0,x1,y0,y1,z0,z1) 以 1/16 格為單位。"""
        x0, x1, y0, y1, z0, z1 = b
        o, s = model_box(x + x0 / 16, x + x1 / 16, y + y0 / 16, y + y1 / 16, z + z0 / 16, z + z1 / 16)
        ri = atlas.region(tex, False)
        uu, vv = atlas.uv(ri)
        sx, sy, sz = (abs(v) for v in s)
        f = lambda a, b_: {'uv': [uu, vv], 'uv_size': [a, b_]}
        cubes.append({'origin': o, 'size': s, 'uv': {
            'east': f(sz, sy), 'west': f(sz, sy), 'north': f(sx, sy), 'south': f(sx, sy), 'up': f(sx, sz), 'down': f(sx, sz)}})

    for x, y, z in np.argwhere(ext & ~np.isin(shape, ('air', 'none', 'full'))):
        nm, st = pal[idx[x, y, z]]
        sh = shape[x, y, z]
        tex = T.face_key(nm, st, 'side')
        if sh == 'fence':
            small(x, y, z, (6, 10, 0, 16, 6, 10), tex)
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if solidish(x + dx, y, z + dz):
                    for (b0, b1) in ((6, 9), (12, 15)):
                        if dx:
                            xa, xb = (10, 16) if dx > 0 else (0, 6)
                            small(x, y, z, (xa, xb, b0, b1, 7, 9), tex)
                        else:
                            za, zb = (10, 16) if dz > 0 else (0, 6)
                            small(x, y, z, (7, 9, b0, b1, za, zb), tex)
        elif sh == 'pane':
            small(x, y, z, (7, 9, 0, 16, 7, 9), tex)
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if solidish(x + dx, y, z + dz):
                    if dx:
                        small(x, y, z, ((9, 16) if dx > 0 else (0, 7)) + (0, 16, 7, 9), tex)
                    else:
                        small(x, y, z, (7, 9, 0, 16) + ((9, 16) if dz > 0 else (0, 7)), tex)
        elif sh == 'chain':
            ax = st.get('pillar_axis', 'y')
            b = {'y': (7, 9, 0, 16, 7, 9), 'x': (0, 16, 7, 9, 7, 9), 'z': (7, 9, 7, 9, 0, 16)}.get(ax, (7, 9, 0, 16, 7, 9))
            small(x, y, z, b, tex)
        elif sh == 'lantern':
            small(x, y, z, (5, 11, 1, 8, 5, 11), tex)
            if st.get('hanging'):
                small(x, y, z, (7, 9, 8, 16, 7, 9), 'textures/blocks/iron_block')
        elif sh == 'bell':
            small(x, y, z, (4, 12, 3, 12, 4, 12), tex)
        elif sh == 'pot':
            small(x, y, z, (3, 13, 0, 13, 3, 13), tex)
        elif sh == 'bed':
            small(x, y, z, (0, 16, 0, 9, 0, 16), tex)
        elif sh == 'slab':
            top = st.get('minecraft:vertical_half') == 'top'
            small(x, y, z, (0, 16, 8, 16, 0, 16) if top else (0, 16, 0, 8, 0, 16), tex)
        elif sh == 'carpet':
            small(x, y, z, (0, 16, 0, 1, 0, 16), tex)
        elif sh == 'trap':
            top = st.get('upside_down_bit')
            small(x, y, z, (0, 16, 13, 16, 0, 16) if top else (0, 16, 0, 3, 0, 16), tex)
    # 關著的活板門不在 ext 裡（擋水），要另外補：上方或下方連到外面的才畫
    for x, y, z in np.argwhere(shape == 'trap'):
        if (y + 1 < Y and ext[x, y + 1, z]) or (y > 0 and ext[x, y - 1, z]):
            nm, st = pal[idx[x, y, z]]
            top = st.get('upside_down_bit')
            small(x, y, z, (0, 16, 13, 16, 0, 16) if top else (0, 16, 0, 3, 0, 16), T.face_key(nm, st, 'side'))
    n_small = len(cubes) - n_faces

    img = atlas.build()
    tex_dir = RP / 'textures' / 'entity' / 'eason_ship'
    tex_dir.mkdir(parents=True, exist_ok=True)
    img.save(tex_dir / f'{key}.png', optimize=True)

    ys = [c['origin'][1] for c in cubes] + [c['origin'][1] + c['size'][1] for c in cubes]
    geo = {
        'format_version': '1.12.0',
        'minecraft:geometry': [{
            'description': {
                'identifier': f'geometry.eason_ship.{key}',
                'texture_width': img.width, 'texture_height': img.height,
                'visible_bounds_width': max(X, Z) + 8,
                'visible_bounds_height': Y + 8,
                'visible_bounds_offset': [0, (min(ys) + max(ys)) / 32, 0],
            },
            'bones': [
                {'name': 'root', 'pivot': [0, 0, 0]},
                {'name': 'ship', 'parent': 'root', 'pivot': [0, 0, 0], 'cubes': cubes},
            ],
        }],
    }
    mdir = RP / 'models' / 'entity'
    mdir.mkdir(parents=True, exist_ok=True)
    (mdir / f'{key}.geo.json').write_text(json.dumps(geo, separators=(',', ':'), default=lambda o: o.item()), encoding='utf-8')

    # 3) 腳本資料：船體遮罩（非空位格）的 z 向連續段
    runs = []
    for x in range(X):
        for y in range(Y):
            col = ~void[x, y, :]
            z = 0
            while z < Z:
                if col[z]:
                    z0 = z
                    while z < Z and col[z]:
                        z += 1
                    runs += [x, y, z0, z - 1]
                else:
                    z += 1
    cnt = Counter(names[i] for i in idx[~void].ravel() if names[i] != 'air')
    uniq = sorted(n for n, c in cnt.items() if c == 1)
    probes = []
    for n in uniq:
        p = np.argwhere(np.array([names[i] == n if i >= 0 else False for i in idx.ravel()]).reshape(idx.shape))[0]
        probes.append([int(p[0]), int(p[1]), int(p[2]), 'minecraft:' + n])
    deck = cfg['deck_y']
    assert shape[px, deck, pz] == 'air' and shape[px, deck + 1, pz] == 'air', '樞紐上方甲板要是空氣'
    data = {
        'name': cfg['name'], 'entity': f'eason:sailing_{key}', 'structure': f'eason_ship:{key}',
        'size': size, 'waterY': water_y, 'pivot': [px, pz], 'deckY': deck,
        'probes': probes[:3], 'runs': runs, 'cells': int((~void).sum()),
    }
    sdir = BP / 'structures' / 'eason_ship'
    sdir.mkdir(parents=True, exist_ok=True)
    (sdir / f'{key}.mcstructure').write_bytes(raw)
    print(f'  尺寸 {size}，船體 {data["cells"]} 格，{len(runs) // 4} 段；外露面 {n_faces} 片、小物件 {n_small} 個；'
          f'圖集 {img.size}（{len(atlas.regions)} 種貼圖）；探針 {probes[:3]}')
    return key, data


def main():
    cfgs = json.loads((HERE / 'ships.json').read_text(encoding='utf-8'))
    out = {}
    for cfg in cfgs:
        k, d = convert(cfg)
        out[k] = d
    js = ('// 由 tools/ship_sailing/convert.py 自動產生，請勿手改。\n'
          '// runs: [x, y, z0, z1, ...] 船體格（結構本地座標，非空位）沿 z 的連續段\n'
          'export const SHIPS = ' + json.dumps(out, ensure_ascii=False, separators=(',', ':'), default=lambda o: o.item()) + ';\n')
    (BP / 'scripts' / 'ships_data.js').parent.mkdir(parents=True, exist_ok=True)
    (BP / 'scripts' / 'ships_data.js').write_text(js, encoding='utf-8')


if __name__ == '__main__':
    main()
