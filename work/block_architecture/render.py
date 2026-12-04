"""等角渲染（官方貼圖）。每個調色盤項目先做成小圖塊（方塊／半磚／樓梯／牆／玻璃板／十字植物…），
再依深度由遠到近貼上。貼圖來自 Mojang bedrock-samples 的 resource_pack（只在渲染時讀取，不進行為包）。"""
import json, os, re
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
# 材質來源：Mojang/bedrock-samples（tag v1.26.60.5）的 resource_pack；用環境變數 BS_RP 指到本機的副本
RP = Path(os.environ.get('BS_RP', str(Path(__file__).parent / 'bedrock-samples' / 'resource_pack')))
FONT = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
BG = (238, 236, 230)
SS = 3

WEIRDO_R = {0: 'e', 1: 'w', 2: 's', 3: 'n'}
OPP = {'n': 's', 's': 'n', 'e': 'w', 'w': 'e'}
CCW = {'n': 'w', 'w': 's', 's': 'e', 'e': 'n'}
CW = {v: k for k, v in CCW.items()}
RING = ['north', 'east', 'south', 'west']
SHORT = {'north': 'n', 'east': 'e', 'south': 's', 'west': 'w'}
# 視角 → (左面的世界方向, 右面的世界方向)
VIEW_FACES = {'se': ('south', 'east'), 'sw': ('west', 'south'), 'nw': ('north', 'west'), 'ne': ('east', 'north')}


def _loadj(p):
    return json.loads(re.sub(r'^\s*//.*$', '', p.read_text(encoding='utf8'), flags=re.M))

try:
    BLOCKS = _loadj(RP / 'blocks.json')
    TERRAIN = _loadj(RP / 'textures' / 'terrain_texture.json')['texture_data']
except FileNotFoundError:
    BLOCKS, TERRAIN = {}, {}

ALIAS = {'grass_block': 'grass', 'iron_chain': 'chain', 'sea_lantern': 'seaLantern', 'magma': 'magma', 'web': 'web',
         'stonecutter_block': 'stonecutter_block', 'short_grass': 'short_grass', 'light_block_15': None}
TINT = {'grass_top': (150, 172, 88), 'tallgrass': (150, 172, 88), 'fern': (150, 172, 88), 'double_plant_grass': (150, 172, 88),
        'water_still_grey': (63, 118, 228), 'water_flow_grey': (63, 118, 228), 'grass_side': None}
FLAT = {}          # 找不到貼圖時記錄
_texcache = {}


def _img(path):
    if path in _texcache:
        return _texcache[path]
    arr = None
    for ext in ('.png', '.tga'):
        f = RP / (path + ext)
        if f.exists():
            im = Image.open(f).convert('RGBA')
            w, h = im.size
            if h > w:
                im = im.crop((0, 0, w, w))
            if im.size != (16, 16):
                im = im.resize((16, 16), Image.NEAREST)
            arr = np.asarray(im).astype(np.float32)
            base = path.rsplit('/', 1)[-1]
            for k, t in TINT.items():
                if t and base == k:
                    arr = arr.copy(); arr[..., :3] = arr[..., :3] * np.array(t, np.float32) / 255.0
            break
    _texcache[path] = arr
    return arr


def _resolve(key):
    d = TERRAIN.get(key)
    if d is None:
        return None
    t = d['textures']
    if isinstance(t, list):
        t = t[0]
    if isinstance(t, dict):
        t = t.get('path')
    return _img(t)


OVERRIDE = {  # 方塊 → 直接指定檔名（blocks.json 取到變體清單第一項不對時）
    'grass_block': {'up': 'textures/blocks/grass_top', 'side': 'textures/blocks/grass_side_carried'},
    'decorated_pot': {'up': 'textures/blocks/hardened_clay', 'side': 'textures/blocks/hardened_clay'},
    'campfire': {'up': 'textures/blocks/campfire_log_lit', 'side': 'textures/blocks/campfire_log_lit'},
    'fire': {'up': 'textures/blocks/fire_0', 'side': 'textures/blocks/fire_0'},
    'lava': {'up': 'textures/blocks/lava_still', 'side': 'textures/blocks/lava_still'},
    'water': {'up': 'textures/blocks/water_still_grey', 'side': 'textures/blocks/water_still_grey'},
    'iron_chain': {'up': 'textures/blocks/chain1', 'side': 'textures/blocks/chain1'},
    'enchanting_table': {'up': 'textures/blocks/enchanting_table_top', 'side': 'textures/blocks/enchanting_table_side'},
    'beacon': {'up': 'textures/blocks/beacon', 'side': 'textures/blocks/beacon'},
    'lantern': {'up': 'textures/blocks/lantern', 'side': 'textures/blocks/lantern'},
}
FALLBACK = [('lapis', (38, 67, 150)), ('diamond', (98, 219, 214)), ('red', (150, 40, 40)), ('deepslate', (74, 74, 80)),
            ('stone', (128, 128, 128)), ('spruce', (116, 86, 50)), ('bamboo', (196, 176, 80)), ('jungle', (160, 116, 80)),
            ('glass', (180, 214, 230)), ('quartz', (236, 232, 224)), ('lava', (220, 110, 20)), ('chain', (70, 76, 90)),
            ('rod', (220, 150, 120)), ('lantern', (200, 236, 226)), ('candle', (220, 60, 50))]


def faces_of(name, st):
    """回傳 {'up','north','east','south','west'} → 16×16×4 float 陣列"""
    spec = OVERRIDE.get(name)
    out = {}
    if spec:
        for k in ('up', 'north', 'east', 'south', 'west'):
            out[k] = _img(spec.get(k) or spec.get('side'))
    else:
        e = BLOCKS.get(ALIAS.get(name, name)) or BLOCKS.get(name)
        tx = e.get('textures') if e else None
        if isinstance(tx, str):
            t = _resolve(tx)
            out = {k: t for k in ('up', 'north', 'east', 'south', 'west')}
        elif isinstance(tx, dict):
            for k in ('up', 'north', 'east', 'south', 'west'):
                out[k] = _resolve(tx.get(k) or tx.get('side') or tx.get('up'))
    if not out or any(v is None for v in out.values()):
        guess = _img('textures/blocks/' + name) or _img('textures/blocks/deepslate/' + name)
        if guess is None:
            c = (150, 150, 150)
            for k, v in FALLBACK:
                if k in name:
                    c = v; break
            guess = np.zeros((16, 16, 4), np.float32); guess[..., :3] = c; guess[..., 3] = 255
            FLAT[name] = c
        out = {k: (out.get(k) if out.get(k) is not None else guess) for k in ('up', 'north', 'east', 'south', 'west')}
    d = st.get('minecraft:cardinal_direction')
    if d and name not in ('campfire', 'soul_campfire') and 'door' not in name and 'gate' not in name:
        sh = (RING.index(d) - RING.index('south')) % 4
        base = dict(out)
        for i, r in enumerate(RING):
            out[RING[(i + sh) % 4]] = base[r]
    return out


CROSS = ('short_grass', 'fern', 'tall_grass', 'short_dry_grass', 'tall_dry_grass', 'nether_sprouts', 'warped_roots', 'crimson_roots',
         'warped_fungus', 'crimson_fungus', 'amethyst_cluster', 'deadbush', 'web', 'poppy', 'dandelion', 'torchflower', 'bush', 'firefly_bush')
GLOW = ('lava', 'magma', 'fire', 'sea_lantern', 'glowstone', 'lantern', 'shroomlight', 'beacon', 'end_rod', 'froglight', 'candle', 'campfire')


def _half(d):
    return {'e': (.5, 0, 1, 1), 'w': (0, 0, .5, 1), 's': (0, .5, 1, 1), 'n': (0, 0, 1, .5)}[d]


def _isect(a, b):
    return (max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3]))


def model(name, st):
    """回傳 (kind, boxes)。kind: none/cube/boxes/cross"""
    n = name
    if n == 'air' or n.startswith('light_block') or n in ('barrier', 'structure_void'):
        return 'none', []
    if n in CROSS:
        return 'cross', []
    if n.endswith('_double_slab'):
        return 'cube', []
    if n.endswith('_slab'):
        top = st.get('minecraft:vertical_half') == 'top'
        return 'boxes', [(0, .5, 0, 1, 1, 1) if top else (0, 0, 0, 1, .5, 1)]
    if n.endswith('_stairs'):
        f = WEIRDO_R[st['weirdo_direction']]; up = st['upside_down_bit']; c = st.get('minecraft:corner', 'none')
        ya, yb = (0, .5) if up else (.5, 1)
        boxes = [(0, .5, 0, 1, 1, 1) if up else (0, 0, 0, 1, .5, 1)]
        hf = _half(f)
        if c.startswith('outer'):
            side = CCW[f] if c.endswith('left') else CW[f]
            q = _isect(hf, _half(side)); boxes.append((q[0], ya, q[1], q[2], yb, q[3]))
        else:
            boxes.append((hf[0], ya, hf[1], hf[2], yb, hf[3]))
            if c.startswith('inner'):
                side = CCW[f] if c.endswith('left') else CW[f]
                q = _isect(_half(OPP[f]), _half(side)); boxes.append((q[0], ya, q[1], q[2], yb, q[3]))
        return 'boxes', boxes
    if n.endswith('_wall'):
        boxes = []
        if st.get('wall_post_bit', True):
            boxes.append((.25, 0, .25, .75, 1, .75))
        for d, b in (('north', (.3125, 0, .6875, .5)), ('south', (.3125, .5, .6875, 1)), ('west', (0, .3125, .5, .6875)), ('east', (.5, .3125, 1, .6875))):
            v = st.get('wall_connection_type_' + d, 'none')
            if v != 'none':
                boxes.append((b[0], 0, b[1], b[2], 1 if v == 'tall' else .8125, b[3]))
        return 'boxes', boxes or [(.25, 0, .25, .75, 1, .75)]
    if n.endswith('_fence'):
        boxes = [(.375, 0, .375, .625, 1, .625)]
        for d, b in (('north', (.4375, 0, .5625, .375)), ('south', (.4375, .625, .5625, 1)), ('west', (0, .4375, .375, .5625)), ('east', (.625, .4375, 1, .5625))):
            if st.get('minecraft:connection_' + d):
                boxes.append((b[0], .375, b[1], b[2], .9375, b[3]))
        return 'boxes', boxes
    if n.endswith('_fence_gate'):
        d = st.get('minecraft:cardinal_direction', 'south')
        return 'boxes', [(0, .3125, .4375, 1, 1, .5625) if d in ('north', 'south') else (.4375, .3125, 0, .5625, 1, 1)]
    if n.endswith('_pane') or n == 'iron_bars':
        boxes = []
        for d, b in (('north', (.4375, 0, .5625, .5)), ('south', (.4375, .5, .5625, 1)), ('west', (0, .4375, .5, .5625)), ('east', (.5, .4375, 1, .5625))):
            if st.get('minecraft:connection_' + d):
                boxes.append((b[0], 0, b[1], b[2], 1, b[3]))
        return 'boxes', boxes or [(.4375, 0, .4375, .5625, 1, .5625)]
    if n.endswith('chain'):
        ax = st.get('pillar_axis', 'y')
        return 'boxes', [{'y': (.41, 0, .41, .59, 1, .59), 'x': (0, .41, .41, 1, .59, .59), 'z': (.41, .41, 0, .59, .59, 1)}[ax]]
    if n == 'end_rod' or n.endswith('lightning_rod'):
        fd = st.get('facing_direction', 1)
        t = .0625 if n == 'end_rod' else .07
        if fd in (0, 1): return 'boxes', [(.5 - t, 0, .5 - t, .5 + t, 1, .5 + t)]
        if fd in (2, 3): return 'boxes', [(.5 - t, .5 - t, 0, .5 + t, .5 + t, 1)]
        return 'boxes', [(0, .5 - t, .5 - t, 1, .5 + t, .5 + t)]
    if n.endswith('carpet'):
        return 'boxes', [(0, 0, 0, 1, .0625, 1)]
    if n.endswith('pressure_plate'):
        return 'boxes', [(.0625, 0, .0625, .9375, .0625, .9375)]
    if n.endswith('trapdoor'):
        if not st.get('open_bit'):
            return 'boxes', [(0, .8125, 0, 1, 1, 1) if st.get('upside_down_bit') else (0, 0, 0, 1, .1875, 1)]
        f = {0: 'e', 1: 'w', 2: 's', 3: 'n'}[st.get('direction', 0)]
        return 'boxes', [{'e': (0, 0, 0, .1875, 1, 1), 'w': (.8125, 0, 0, 1, 1, 1), 's': (0, 0, 0, 1, 1, .1875), 'n': (0, 0, .8125, 1, 1, 1)}[f]]
    if n.endswith('_door'):
        f = {'east': 's', 'south': 'w', 'west': 'n', 'north': 'e'}[st.get('minecraft:cardinal_direction', 'south')]
        return 'boxes', [{'e': (0, 0, 0, .1875, 1, 1), 'w': (.8125, 0, 0, 1, 1, 1), 's': (0, 0, 0, 1, 1, .1875), 'n': (0, 0, .8125, 1, 1, 1)}[f]]
    if n.endswith('candle'):
        k = st.get('candles', 0) + 1
        pts = [(.5, .5), (.3, .6), (.65, .35), (.4, .3)][:k]
        return 'boxes', [(x - .07, 0, z - .07, x + .07, .4, z + .07) for x, z in pts]
    if n.endswith('lantern') and n != 'sea_lantern':
        return 'boxes', ([(.3125, .1, .3125, .6875, .6, .6875), (.45, .6, .45, .55, 1, .55)] if st.get('hanging') else [(.3125, 0, .3125, .6875, .5, .6875)])
    if n.endswith('campfire'):
        return 'boxes', [(0, 0, 0, 1, .4375, 1)]
    if n == 'enchanting_table':
        return 'boxes', [(0, 0, 0, 1, .75, 1)]
    if n == 'decorated_pot':
        return 'boxes', [(.0625, 0, .0625, .9375, .8125, .9375), (.3125, .8125, .3125, .6875, 1, .6875)]
    if n == 'ladder':
        fd = st.get('facing_direction', 3)
        return 'boxes', [{2: (0, 0, .875, 1, 1, 1), 3: (0, 0, 0, 1, 1, .125), 4: (.875, 0, 0, 1, 1, 1), 5: (0, 0, 0, .125, 1, 1)}.get(fd, (0, 0, 0, 1, 1, .125))]
    if n == 'fire':
        return 'boxes', [(.15, 0, .15, .85, .9, .85)]
    if n in ('lava', 'water', 'flowing_lava'):
        return ('cube', []) if st.get('liquid_depth', 0) >= 8 else ('boxes', [(0, 0, 0, 1, .875, 1)])
    if n == 'chest':
        return 'boxes', [(.0625, 0, .0625, .9375, .875, .9375)]
    if n == 'anvil':
        return 'boxes', [(.125, 0, .125, .875, .25, .875), (.3125, .25, .3125, .6875, .625, .6875), (.1875, .625, 0, .8125, 1, 1)]
    if n == 'grindstone':
        return 'boxes', [(.25, .25, .125, .75, 1, .875), (.375, 0, .375, .625, .25, .625)]
    if n == 'lectern':
        return 'boxes', [(0, 0, 0, 1, .125, 1), (.25, .125, .25, .75, .875, .75), (0, .875, 0, 1, 1, 1)]
    if n == 'cauldron':
        return 'boxes', [(0, 0, 0, 1, .9, 1)]
    if n == 'stonecutter_block':
        return 'boxes', [(0, 0, 0, 1, .5625, 1)]
    if n == 'brewing_stand':
        return 'boxes', [(.0625, 0, .0625, .9375, .125, .9375), (.4375, .125, .4375, .5625, .875, .5625)]
    return 'cube', []


def _rot_box(b, k):
    x0, y0, z0, x1, y1, z1 = b
    for _ in range(k):       # (x,z) → (z, 1-x)
        x0, z0, x1, z1 = z0, 1 - x1, z1, 1 - x0
    return (x0, y0, z0, x1, y1, z1)


class Sprites:
    def __init__(self, pal, U, view):
        self.pal = pal; self.U = U; self.view = view
        self.k = {'se': 0, 'sw': 1, 'nw': 2, 'ne': 3}[view]
        self.cache = {}
        self.kind = []; self.opaque = []; self.glow = []
        self._models = []
        for full, st in pal:
            n = full[10:]
            kind, boxes = model(n, st)
            self._models.append((kind, [_rot_box(b, self.k) for b in boxes]))
            self.kind.append(kind)
            tr = ('glass' in n) or n in ('water', 'ice', 'fire', 'web') or 'leaves' in n
            self.opaque.append(kind == 'cube' and not tr)
            self.glow.append(any(g in n for g in GLOW))

    def _proj(self, x, y, z):
        U = self.U * SS
        return ((x - z) * U + U, (x + z) * U / 2 + (1 - y) * U)

    def _draw_face(self, dr, tex, face, b, shade):
        x0, y0, z0, x1, y1, z1 = b
        P = self._proj
        if face == 't':
            for i in range(int(x0 * 16), int(np.ceil(x1 * 16))):
                xa, xb = max(i / 16, x0), min((i + 1) / 16, x1)
                for j in range(int(z0 * 16), int(np.ceil(z1 * 16))):
                    c = tex[min(j, 15), min(i, 15)]
                    if c[3] < 8: continue
                    za, zb = max(j / 16, z0), min((j + 1) / 16, z1)
                    dr.polygon([P(xa, y1, za), P(xb, y1, za), P(xb, y1, zb), P(xa, y1, zb)],
                               fill=(int(c[0] * shade), int(c[1] * shade), int(c[2] * shade), int(c[3])))
        elif face == 'l':     # +z 面
            for i in range(int(x0 * 16), int(np.ceil(x1 * 16))):
                xa, xb = max(i / 16, x0), min((i + 1) / 16, x1)
                for j in range(int((1 - y1) * 16), int(np.ceil((1 - y0) * 16))):
                    c = tex[min(j, 15), min(i, 15)]
                    if c[3] < 8: continue
                    ya, yb = min(1 - j / 16, y1), max(1 - (j + 1) / 16, y0)
                    dr.polygon([P(xa, ya, z1), P(xb, ya, z1), P(xb, yb, z1), P(xa, yb, z1)],
                               fill=(int(c[0] * shade), int(c[1] * shade), int(c[2] * shade), int(c[3])))
        else:                 # +x 面
            for i in range(int((1 - z1) * 16), int(np.ceil((1 - z0) * 16))):
                za, zb = min(1 - i / 16, z1), max(1 - (i + 1) / 16, z0)
                for j in range(int((1 - y1) * 16), int(np.ceil((1 - y0) * 16))):
                    c = tex[min(j, 15), min(i, 15)]
                    if c[3] < 8: continue
                    ya, yb = min(1 - j / 16, y1), max(1 - (j + 1) / 16, y0)
                    dr.polygon([P(x1, ya, za), P(x1, ya, zb), P(x1, yb, zb), P(x1, yb, za)],
                               fill=(int(c[0] * shade), int(c[1] * shade), int(c[2] * shade), int(c[3])))

    def get(self, idx, mask, dark):
        """mask: bit0 頂、bit1 左(+z)、bit2 右(+x)；dark: 同位元表示該面在陰影中。非 cube 一律整塊。"""
        key = (idx, mask, dark)
        if key in self.cache:
            return self.cache[key]
        full, st = self.pal[idx]; n = full[10:]
        kind, boxes = self._models[idx]
        U = self.U; S = U * SS * 2
        im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        glow = self.glow[idx]
        fc = faces_of(n, st)
        lf, rf = VIEW_FACES[self.view]
        sh = [1.0, 0.86, 0.70]
        dk = 1.0 if glow else 0.80
        if glow:
            sh = [1.0, 0.92, 0.84]
        if kind == 'cross':
            t = fc['south']
            U3 = U * SS
            for i in range(16):
                for j in range(16):
                    c = t[j, i]
                    if c[3] < 8: continue
                    f = dk if dark else 1.0
                    dr.rectangle([i / 16 * 2 * U3, U3 * 0.5 + j / 16 * U3, (i + 1) / 16 * 2 * U3, U3 * 0.5 + (j + 1) / 16 * U3],
                                 fill=(int(c[0] * f), int(c[1] * f), int(c[2] * f), int(c[3])))
        else:
            bl = [(0, 0, 0, 1, 1, 1)] if kind == 'cube' else sorted(boxes, key=lambda b: (b[1] + b[4]) + (b[0] + b[3]) + (b[2] + b[5]))
            for b in bl:
                if mask & 2: self._draw_face(dr, fc[lf], 'l', b, sh[1] * (dk if dark & 2 else 1))
                if mask & 4: self._draw_face(dr, fc[rf], 'r', b, sh[2] * (dk if dark & 4 else 1))
                if mask & 1: self._draw_face(dr, fc['up'], 't', b, sh[0] * (dk if dark & 1 else 1))
        im = im.resize((U * 2, U * 2), Image.BOX)
        self.cache[key] = im
        return im


def render(a, pal, path=None, view='se', U=16, title='', notes='', cut=None, floor_y=0, bg=BG, shadows=True, crop_pad=24):
    """a: [x,y,z] 調色盤索引；pal: [(full_name, states)]。cut: 函式 (a)->a 先行裁切。回傳 PIL 圖。"""
    a = a.copy()
    if cut is not None:
        a = cut(a)
    if floor_y:
        a[:, :floor_y, :] = 0
    k = {'se': 0, 'sw': 1, 'nw': 2, 'ne': 3}[view]
    for _ in range(k):                      # x' = z, z' = X-1-x
        a = np.ascontiguousarray(np.transpose(a, (2, 1, 0))[:, :, ::-1])
    X, Y, Z = a.shape
    sp = Sprites(pal, U, view)
    kind = np.array([{'none': 0, 'cube': 1, 'boxes': 2, 'cross': 3}[x] for x in sp.kind] + [0] * 8)
    opq = np.array(sp.opaque + [False] * 8)
    K = kind[a]; O = opq[a]
    pad = np.zeros((X + 1, Y + 1, Z + 1), bool); pad[:X, :Y, :Z] = O
    ida = np.zeros((X + 1, Y + 1, Z + 1), a.dtype); ida[:X, :Y, :Z] = a
    same_t = ida[:X, 1:, :Z] == a; same_x = ida[1:, :Y, :Z] == a; same_z = ida[:X, :Y, 1:] == a
    vt = ~pad[:X, 1:, :Z]; vx = ~pad[1:, :Y, :Z]; vz = ~pad[:X, :Y, 1:]
    cube = K == 1
    tr_cube = cube & ~O
    vt_c = vt & ~(tr_cube & same_t); vx_c = vx & ~(tr_cube & same_x); vz_c = vz & ~(tr_cube & same_z)
    mask = np.where(cube, vt_c * 1 + vz_c * 2 + vx_c * 4, np.where((K >= 2) & (vt | vx | vz), 7, 0)).astype(np.uint8)
    # 陰影：正上方（或面前那一欄上方）有不透光方塊
    cov = np.zeros((X + 1, Y + 1, Z + 1), bool)
    if shadows:
        # 只看上方 REACH 格內的遮蔽，避免塔冠外擴把整面塔身都算成陰影
        REACH = 3
        for y in range(Y):
            c = np.zeros((X, Z), bool)
            for yy in range(y + 1, min(y + 1 + REACH, Y)):
                c |= O[:, yy, :]
            cov[:X, y, :Z] = c
    dark = (cov[:X, :Y, :Z] * 1 + cov[:X, :Y, 1:] * 2 + cov[1:, :Y, :Z] * 4).astype(np.uint8)
    xs, ys, zs = np.nonzero(mask)
    order = np.argsort(xs + ys + zs, kind='stable')
    Wd = (X + Z) * U + 2 * U; Ht = (X + Z) * U // 2 + Y * U + 2 * U
    img = Image.new('RGBA', (Wd, Ht), bg + (255,))
    for i in order.tolist():
        x, y, z = int(xs[i]), int(ys[i]), int(zs[i])
        idx = int(a[x, y, z]); m = int(mask[x, y, z]); d = int(dark[x, y, z]) & m
        if kind[idx] != 1:
            d = 7 if (dark[x, y, z] & 1) else 0
        s = sp.get(idx, m, d)
        px = (x - z + Z) * U; py = (x + z) * U // 2 + (Y - 1 - y) * U + U // 2
        img.alpha_composite(s, (px, py))
    img = img.convert('RGB')
    arr = np.asarray(img); mm = np.any(np.abs(arr.astype(int) - np.array(bg)) > 3, axis=2)
    yy, xx = np.nonzero(mm)
    if len(xx):
        img = img.crop((max(xx.min() - crop_pad, 0), max(yy.min() - crop_pad, 0), min(xx.max() + crop_pad, Wd), min(yy.max() + crop_pad, Ht)))
    if title or notes:
        img = caption(img, title, notes, bg)
    if path:
        img.save(path)
    return img


def caption(img, title, notes, bg=BG, min_w=1000):
    f1 = ImageFont.truetype(FONT, 38); f2 = ImageFont.truetype(FONT, 21)
    w, h = img.size
    W2 = max(w, min_w)
    canvas = Image.new('RGB', (W2, h + 80 + (44 if notes else 0)), bg)
    canvas.paste(img, ((W2 - w) // 2, 76))
    dr = ImageDraw.Draw(canvas)
    dr.text((26, 16), title, fill=(40, 40, 48), font=f1)
    if notes:
        dr.text((26, h + 84), notes, fill=(90, 90, 96), font=f2)
    return canvas


def montage(panels, path, title, notes, cols=2, cell=(1400, 1000), bg=BG):
    """panels: [(PIL 圖, 說明)]"""
    f1 = ImageFont.truetype(FONT, 40); f2 = ImageFont.truetype(FONT, 26); f3 = ImageFont.truetype(FONT, 21)
    rows = (len(panels) + cols - 1) // cols
    Wd, Ht = cols * cell[0], rows * (cell[1] + 50) + 150
    im = Image.new('RGB', (Wd, Ht), bg); dr = ImageDraw.Draw(im)
    dr.text((30, 16), title, fill=(40, 40, 48), font=f1)
    for i, (p, cap) in enumerate(panels):
        r, c = divmod(i, cols)
        p = p.copy(); p.thumbnail((cell[0] - 40, cell[1] - 20), Image.LANCZOS)
        x = c * cell[0] + (cell[0] - p.width) // 2; y = 80 + r * (cell[1] + 50) + 44 + (cell[1] - 20 - p.height) // 2
        dr.text((c * cell[0] + 30, 80 + r * (cell[1] + 50) + 6), cap, fill=(60, 60, 80), font=f2)
        im.paste(p, (x, y))
    dr.text((30, Ht - 54), notes, fill=(90, 90, 96), font=f3)
    im.save(path)
    return im.size
