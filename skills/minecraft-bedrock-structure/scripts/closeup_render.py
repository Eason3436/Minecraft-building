#!/usr/bin/env python3
"""真貼圖透視渲染：從玩家視角看 .mcstructure（或建模中的 StructureBuilder）。

色塊等角圖看不出「貼圖和形狀怎麼被利用」：帶釉陶瓦的花紋、活板門的鏤空、
半磚與樓梯的陰影、藏在縫隙後面的光。這支程式用官方貼圖、實際的方塊外型、
類似遊戲的天光／方塊光與平滑光照，畫出接近玩家站在那裡看到的畫面，
讓細節的好壞可以被「看見」再決定。

    python closeup_render.py --structure a.mcstructure --out a.png \
        --eye 31,9,52 --target 31,14,34 --fov 60 --title "正面簷下"

    # 一次畫多個視角（JSON：[{"name":…, "eye":[x,y,z], "target":[x,y,z], "fov":60}, …]）
    python closeup_render.py --structure a.mcstructure --views views.json --out-dir shots/

    # 剖視：隱藏 y >= 20 的方塊；夜景：--time night
    python closeup_render.py --structure a.mcstructure --out cut.png --hide-above 20 --eye … --target …

座標就是結構內的方塊座標（X 東、Y 上、Z 南），eye 是相機位置；玩家眼高約為腳下方塊頂面 +1.6。

在生成器裡直接用（不必先存檔）：
    from closeup_render import Scene, Camera, render
    scene = Scene.from_builder(model, lib)            # model 是 StructureBuilder
    render(scene, Camera(eye, target, fov=60), 'shot.png', title='簷下試片 A')

限制：不是遊戲截圖。告示牌文字、旗幟圖案、方塊實體內容不畫；少數特殊外型
（鐵砧、講台、釀造台等）以整塊近似，執行後會列出被近似的方塊。帶釉陶瓦的
朝向對照取自 Java 版模型，基岩版尚未實測（見 block_textures.oriented_faces）。
需要 numpy 與 Pillow。
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mini_nbt  # noqa: E402
from block_textures import FACES, TextureLibrary, _font, oriented_faces, shape_of  # noqa: E402

NORMAL = {'up': (0, 1, 0), 'down': (0, -1, 0), 'north': (0, 0, -1), 'south': (0, 0, 1), 'west': (-1, 0, 0), 'east': (1, 0, 0)}
FACE_ID = {f: i for i, f in enumerate(FACES)}          # up down north south west east
SHADE = np.array([1.0, 0.5, 0.8, 0.8, 0.62, 0.62, 0.85])   # 最後一個給斜面（十字植物）
F_EMISSIVE, F_DOUBLE, F_TRANSLUCENT = 1, 2, 4

EMIT = {
    'glowstone': 15, 'sea_lantern': 15, 'shroomlight': 15, 'ochre_froglight': 15, 'verdant_froglight': 15,
    'pearlescent_froglight': 15, 'lantern': 15, 'soul_lantern': 10, 'lit_pumpkin': 15, 'beacon': 15, 'conduit': 15,
    'end_rod': 14, 'torch': 14, 'soul_torch': 10, 'copper_torch': 14, 'campfire': 15, 'soul_campfire': 10,
    'lava': 15, 'flowing_lava': 15, 'fire': 15, 'magma': 3, 'crying_obsidian': 10, 'glow_lichen': 7,
    'amethyst_cluster': 5, 'sea_pickle': 6, 'lit_redstone_lamp': 15, 'enchanting_table': 7, 'ender_chest': 7,
    'redstone_torch': 7, 'glow_frame': 0, 'lit_furnace': 13, 'lit_smoker': 13, 'lit_blast_furnace': 13,
}
# 這些方塊本身畫成全亮（不受環境光影響）
GLOWING = {'glowstone', 'sea_lantern', 'shroomlight', 'ochre_froglight', 'verdant_froglight', 'pearlescent_froglight',
           'lantern', 'soul_lantern', 'lit_pumpkin', 'beacon', 'end_rod', 'lava', 'flowing_lava', 'fire',
           'lit_redstone_lamp', 'magma'}
EMPTY = {'air', 'barrier', 'structure_void', 'moving_block', 'bubble_column', 'light_block'}
CUTOUT_CUBES = ('leaves', 'glass', 'copper_grate', 'mob_spawner', 'trial_spawner', 'ice', 'slime', 'honey_block', 'azalea')


RING = ['north', 'east', 'south', 'west']
PART_HEIGHT = {'enchanting_table': 12, 'stonecutter_block': 9, 'daylight_detector': 6, 'daylight_detector_inverted': 6,
               'end_portal_frame': 13, 'sculk_sensor': 8, 'calibrated_sculk_sensor': 8, 'sculk_shrieker': 8}
FULLISH = {'piston', 'sticky_piston', 'mob_spawner', 'trial_spawner', 'vault', 'beacon', 'lava', 'flowing_lava'}
HEAD_RGB = {'skeleton_skull': (196, 196, 196), 'wither_skeleton_skull': (44, 44, 46), 'zombie_head': (78, 124, 62),
            'creeper_head': (92, 168, 78), 'player_head': (160, 118, 92), 'dragon_head': (28, 28, 34),
            'piglin_head': (226, 160, 118)}


def _rot_y(b, turns):
    """方塊內座標（0–16）繞中心軸順時針轉 turns 個 90°（北→東→南→西）。"""
    x0, y0, z0, x1, y1, z1 = b
    for _ in range(turns % 4):
        x0, z0, x1, z1 = 16 - z1, x0, 16 - z0, x1
    return (x0, y0, z0, x1, y1, z1)


def _flip_y(b):
    return (b[0], 16 - b[4], b[2], b[3], 16 - b[1], b[5])


def _to_wall(b):
    """原本坐在地上（貼 y=0）的零件改成貼在北側牆上（貼 z=0）。"""
    return (b[0], 16 - b[5], b[1], b[3], 16 - b[2], b[4])


def emission(name, states):
    if name.startswith('light_block_'):
        return int(name.rsplit('_', 1)[1])
    if name.endswith('candle') and states.get('lit'):
        return 3 * (int(states.get('candles', 0)) + 1)
    if 'copper_bulb' in name and states.get('lit'):
        return 4 if 'oxidized' in name else 8 if 'weathered' in name else 12 if 'exposed' in name else 15
    if 'copper_lantern' in name:
        return 15
    return EMIT.get(name, 0)


def _py(v):
    """NBT tag（mini_nbt 或 amulet）→ Python 值。"""
    t = type(v).__name__
    if 'Byte' in t:
        return bool(int(v))
    if 'String' in t:
        return str(v)
    if 'Int' in t or 'Short' in t or 'Long' in t:
        return int(v)
    return getattr(v, 'py_data', v)


def load_structure(path):
    """讀 .mcstructure → (blocks[X,Y,Z] int32, palette [(name, states)])；-1（結構空位）當成空氣。"""
    root = mini_nbt.load(path).compound
    size = [int(v) for v in root['size']]
    st = root['structure']
    blocks = np.array(st['block_indices'][0], dtype=np.int32).reshape(size)
    palette = [(str(p['name']).split(':')[-1], {k: _py(v) for k, v in p['states'].items()})
               for p in st['palette']['default']['block_palette']]
    return blocks, palette


class Camera:
    """透視相機。eye／target 用結構座標；fov 是垂直視角（度）。"""

    def __init__(self, eye, target, fov=60.0):
        self.eye = np.array(eye, float)
        f = np.array(target, float) - self.eye
        self.f = f / np.linalg.norm(f)
        up = np.array([0.0, 1.0, 0.0])
        r = np.cross(self.f, up)                      # 面向北（−Z）時右手邊是東（+X）
        if np.linalg.norm(r) < 1e-6:
            r = np.array([1.0, 0.0, 0.0])
        self.r = r / np.linalg.norm(r)
        self.u = np.cross(self.r, self.f)
        self.fov = fov


class Scene:
    """把方塊陣列轉成帶貼圖的四邊形清單，並算好每格的天光／方塊光。"""

    def __init__(self, blocks, palette, lib, *, hidden=None, light_with_hidden=False):
        self.lib = lib
        self.palette = list(palette) + [('air', {})]
        A = np.array(blocks, dtype=np.int32)
        A[(A < 0) | (A >= len(palette))] = len(palette)
        self.full = A.copy()
        if hidden is not None:
            A = A.copy()
            A[hidden] = len(palette)
        self.A = A
        self.textures, self._tex_id, self._models, self._ctx = [], {}, {}, {}
        self._rec, self.boxes = None, {}          # boxes[k]：[(x0,y0,z0,x1,y1,z1,是否為無厚度的面)]，座標 0–16
        self.approx = set()
        n = len(self.palette)
        self.kind = np.zeros(n, np.int8)          # 0 空 1 不透明整塊 2 其他
        self.lightstop = np.zeros(n, bool)
        self.emit = np.zeros(n, np.int8)
        self.used = np.unique(self.full)
        for k in self.used:
            name, st = self.palette[k]
            self.emit[k] = emission(name, st)
            if name in EMPTY or name.startswith('light_block'):
                continue
            sh = shape_of(name)
            if sh == 'full' and not any(c in name for c in CUTOUT_CUBES) and self._opaque_textures(name, st):
                self.kind[k] = 1
                self.lightstop[k] = True
            else:
                self.kind[k] = 2
                self.lightstop[k] = sh in ('slab', 'stairs') or name in ('grass_path', 'farmland')
        self._light(self.full if light_with_hidden else self.A)
        self._build()

    @classmethod
    def from_file(cls, path, lib, **kw):
        blocks, palette = load_structure(path)
        return cls(blocks, palette, lib, **kw)

    @classmethod
    def from_builder(cls, model, lib, **kw):
        palette = [(str(p['name']).split(':')[-1], {k: _py(v) for k, v in p['states'].items()}) for p in model.palette]
        return cls(model.blocks, palette, lib, **kw)

    # ------------------------------------------------------------ 貼圖
    def _tex(self, img, key=None):
        key = key if key is not None else id(img)
        if key not in self._tex_id:
            a = img[..., 3]
            trans = float(((a > 20) & (a < 235)).mean()) > 0.3
            self._tex_id[key] = len(self.textures)
            self.textures.append((np.ascontiguousarray(img), trans))
        return self._tex_id[key]

    def _flat(self, name, face='north'):
        """整張取平均色的 1×1 貼圖（給貼圖是圖集、無法直接鋪的細小方塊用）。"""
        key = ('flat', name, face)
        if key not in self._tex_id:
            d = self.lib.describe(name, face)
            rgb = d['rgb'] if d else (150, 150, 150)
            self._tex(np.array([[[rgb[0], rgb[1], rgb[2], 255]]], np.uint8), key)
        return self._tex_id[key]

    def _missing(self):
        key = ('missing',)
        if key not in self._tex_id:
            img = np.zeros((16, 16, 4), np.uint8)
            img[..., 3] = 255
            img[..., :3] = (150, 150, 160)
            img[::4, :, :3] = (120, 120, 135)
            self._tex(img, key)
        return self._tex_id[key]

    def _opaque_textures(self, name, st):
        for f in ('north', 'up'):
            img = self.lib.face(name, f)
            if img is not None and (img[..., 3] < 250).mean() > 0.01:
                return False
        return True

    def _face_tex(self, name, st):
        """{世界面: (tex id, 旋轉次數)}：處理軸向、帶釉陶瓦、有正面的方塊、貼圖變體。"""
        lib, keys = self.lib, self.lib.keys_for(name)
        variant = None
        if name == 'chiseled_bookshelf':
            variant = 1 if int(st.get('books_stored', 0)) else 0
        elif name.endswith('candle'):
            variant = 1 if st.get('lit') else 0
        if not keys:
            lib.missing.add(name)
            return {f: (self._missing(), 0) for f in FACES}
        of = oriented_faces(name, st)
        ring = ['north', 'east', 'south', 'west']
        if name == 'barrel':
            fd = int(st.get('facing_direction', 1))
            front = ['down', 'up', 'north', 'south', 'west', 'east'][fd]
            back = {'down': 'up', 'up': 'down', 'north': 'south', 'south': 'north', 'west': 'east', 'east': 'west'}[front]
            of = {f: ('north' if f == front else 'south' if f == back else 'up', 0) for f in FACES}
        elif not st.get('pillar_axis') and not name.endswith('glazed_terracotta'):
            sk = [keys[f] for f in ring]
            uniq = [f for f in ring if sk.count(keys[f]) == 1]
            target = None
            cd = st.get('minecraft:cardinal_direction')
            if cd in ring:
                target = cd
            elif 'direction' in st and isinstance(st['direction'], int):
                target = ['south', 'west', 'north', 'east'][st['direction'] % 4]
            elif st.get('facing_direction') in (2, 3, 4, 5):
                target = {2: 'north', 3: 'south', 4: 'west', 5: 'east'}[st['facing_direction']]
            if len(uniq) == 1 and target:
                turns = (ring.index(target) - ring.index(uniq[0])) % 4
                of = dict(of)
                for i, wf in enumerate(ring):
                    of[wf] = (ring[(i - turns) % 4], 0)
                of['up'] = ('up', 90 * turns)
        out = {}
        for f in FACES:
            src, rot = of[f]
            k = keys.get(src)
            img = lib.image(k, name, variant) if k else None
            if img is None:
                lib.missing.add(name)
                out[f] = (self._missing(), 0)
            else:
                out[f] = (self._tex(img), (rot // 90) % 4)
        return out

    # ------------------------------------------------------------ 光照
    def _light(self, A):
        X, Y, Z = A.shape
        stop = self.lightstop[A]
        full = self.kind[A] == 1
        sky = np.zeros(A.shape, np.int8)
        open_ = np.ones((X, Z), bool)
        for y in range(Y - 1, -1, -1):
            open_ &= ~stop[:, y, :]
            sky[:, y, :][open_] = 15

        def spread(L, pad):
            for _ in range(15):
                P = np.pad(L, 1, constant_values=pad)
                P[:, 0, :] = 0
                m = np.maximum.reduce([P[2:, 1:-1, 1:-1], P[:-2, 1:-1, 1:-1], P[1:-1, 2:, 1:-1],
                                       P[1:-1, :-2, 1:-1], P[1:-1, 1:-1, 2:], P[1:-1, 1:-1, :-2]]) - 1
                new = np.where(stop, L, np.maximum(L, m))
                if (new == L).all():
                    break
                L = new
            # 半磚、樓梯會擋光但自己不是整塊：表面亮度取鄰格最大值，避免它們的內側面全黑
            P = np.pad(L, 1, constant_values=pad)
            P[:, 0, :] = 0
            m = np.maximum.reduce([P[2:, 1:-1, 1:-1], P[:-2, 1:-1, 1:-1], P[1:-1, 2:, 1:-1],
                                   P[1:-1, :-2, 1:-1], P[1:-1, 1:-1, 2:], P[1:-1, 1:-1, :-2]])
            return np.where(stop & ~full, np.maximum(L, m), L)

        blk = spread(self.emit[A].astype(np.int8), 0)
        sky = spread(sky, 15)
        self.sky = np.pad(sky, 1, constant_values=15).astype(np.float32)
        self.sky[:, 0, :] = 0
        self.blk = np.pad(blk, 1, constant_values=0).astype(np.float32)
        self.solid = np.pad(full, 1, constant_values=False)

    # ------------------------------------------------------------ 幾何
    @staticmethod
    def _face_geom(f, b):
        x0, y0, z0, x1, y1, z1 = b
        if f == 'north':
            return (x1, y1, z0), (x0 - x1, 0, 0), (0, y0 - y1, 0), (16 - x1, 16 - y1, 16 - x0, 16 - y0), z0 == 0
        if f == 'south':
            return (x0, y1, z1), (x1 - x0, 0, 0), (0, y0 - y1, 0), (x0, 16 - y1, x1, 16 - y0), z1 == 16
        if f == 'west':
            return (x0, y1, z0), (0, 0, z1 - z0), (0, y0 - y1, 0), (z0, 16 - y1, z1, 16 - y0), x0 == 0
        if f == 'east':
            return (x1, y1, z1), (0, 0, z0 - z1), (0, y0 - y1, 0), (16 - z1, 16 - y1, 16 - z0, 16 - y0), x1 == 16
        if f == 'up':
            return (x0, y1, z0), (x1 - x0, 0, 0), (0, 0, z1 - z0), (x0, z0, x1, z1), y1 == 16
        return (x0, y0, z1), (x1 - x0, 0, 0), (0, 0, z0 - z1), (x0, 16 - z1, x1, 16 - z0), y0 == 0

    def _box(self, Q, b, T, flags=0, uv=None, faces=FACES):
        """加一個長方體（座標 0–16）。T：{面: (tex, rot)}；uv：{面: (u0,v0,u1,v1)} 覆寫自動 UV。"""
        if self._rec is not None:
            self._rec.append(tuple(float(v) for v in b) + (0.0,))
        for f in faces:
            if f not in T:
                continue
            P0, U, V, auto, boundary = self._face_geom(f, b)
            tex, rot = T[f]
            Q.append((FACE_ID[f], P0, U, V, tex, (uv or {}).get(f, auto), rot, flags, f if boundary else None))

    def _plane(self, Q, P0, U, V, tex, uv=(0, 0, 16, 16), flags=F_DOUBLE):
        if self._rec is not None:
            pts = np.array([P0, np.add(P0, U), np.add(P0, V), np.add(np.add(P0, U), V)], float)
            self._rec.append(tuple(pts.min(0)) + tuple(pts.max(0)) + (1.0,))     # 最後一欄 1 = 沒有厚度的面
        Q.append((6, P0, U, V, tex, uv, 0, flags, None))

    def _tk(self, name, key, flat=False):
        """用貼圖鍵取貼圖 → (tex id, 0)；flat=True 取不透明像素的平均色（細小零件用）。"""
        img = self.lib.image(key, name)
        if img is None:
            return (self._missing(), 0)
        if not flat:
            return (self._tex(img), 0)
        fk = ('flatk', key)
        if fk not in self._tex_id:
            m = img[..., 3] > 40
            rgb = img[..., :3][m].mean(0) if m.any() else np.array([150, 150, 150])
            self._tex(np.array([[[int(rgb[0]), int(rgb[1]), int(rgb[2]), 255]]], np.uint8), fk)
        return (self._tex_id[fk], 0)

    def _rgb(self, rgb):
        key = ('rgb',) + tuple(rgb)
        if key not in self._tex_id:
            self._tex(np.array([[[rgb[0], rgb[1], rgb[2], 255]]], np.uint8), key)
        return (self._tex_id[key], 0)

    def _model(self, k):
        if k in self._models:
            return self._models[k]
        self._rec = []
        out = self._model_build(k)
        self.boxes[k], self._rec = self._rec, None
        return out

    def _model_build(self, k):
        name, st = self.palette[k]
        sh = shape_of(name)
        Q = []
        ctx = None
        T = self._face_tex(name, st)
        glow = F_EMISSIVE if name in GLOWING or 'froglight' in name else 0
        flat = {f: (self._flat(name), 0) for f in FACES}
        A6 = {f: (0, 0, 16, 16) for f in FACES}
        U = lambda t: {f: t for f in FACES}

        def put(parts, turns=0, flip=False, wall=False, flags=0):
            """一組 (長方體, 各面貼圖)；可上下翻、改貼牆、繞垂直軸轉，貼圖跟著轉。"""
            for b, TT in parts:
                TT = dict(TT)
                if flip:
                    b = _flip_y(b)
                    TT['up'], TT['down'] = TT.get('down'), TT.get('up')
                if wall:
                    b = _to_wall(b)
                    TT = {'north': TT.get('down'), 'south': TT.get('up'), 'up': TT.get('north'), 'down': TT.get('south'),
                          'west': TT.get('west'), 'east': TT.get('east')}
                if turns % 4:
                    b = _rot_y(b, turns)
                    TT = {**TT, **{RING[(i + turns) % 4]: TT.get(RING[i]) for i in range(4)}}
                self._box(Q, b, {f: t for f, t in TT.items() if t}, flags)
        if self.kind[k] == 0:
            pass
        elif sh == 'full' or name in ('grass_path', 'farmland') or sh == 'shelf':
            self._box(Q, (0, 0, 0, 16, 15 if name in ('grass_path', 'farmland') else 16, 16), T, glow)
            if sh == 'shelf':
                self.approx.add(name)
        elif sh == 'slab':
            top = st.get('minecraft:vertical_half') == 'top'
            self._box(Q, (0, 8, 0, 16, 16, 16) if top else (0, 0, 0, 16, 8, 16), T)
        elif sh == 'stairs':
            ctx = 'stairs'
        elif sh == 'fence':
            ctx = 'fence'
        elif sh == 'pane':
            ctx = 'pane'
        elif sh == 'wall':
            ctx = 'wall'
        elif sh == 'trapdoor':
            d = int(st.get('direction', 0))
            if st.get('open_bit'):
                b = {0: (0, 0, 0, 3, 16, 16), 1: (13, 0, 0, 16, 16, 16), 2: (0, 0, 0, 16, 16, 3), 3: (0, 0, 13, 16, 16, 16)}[d]
                uv = {f: A6[f] for f in (('west', 'east') if d < 2 else ('north', 'south'))}
            else:
                b = (0, 13, 0, 16, 16, 16) if st.get('upside_down_bit') else (0, 0, 0, 16, 3, 16)
                uv = None
            self._box(Q, b, T, uv=uv)
        elif sh == 'door':
            cd = st.get('minecraft:cardinal_direction', 'south')
            b = {'south': (0, 0, 0, 3, 16, 16), 'west': (0, 0, 0, 16, 16, 3), 'north': (13, 0, 0, 16, 16, 16),
                 'east': (0, 0, 13, 16, 16, 16)}[cd]
            if st.get('open_bit'):
                b = {'south': (0, 0, 0, 16, 16, 3), 'west': (13, 0, 0, 16, 16, 16), 'north': (0, 0, 13, 16, 16, 16),
                     'east': (0, 0, 0, 3, 16, 16)}[cd]
            keys = self.lib.keys_for(name)
            img = self.lib.image(keys['north' if st.get('upper_block_bit') else 'down'], name)
            t = self._tex(img) if img is not None else self._missing()
            self._box(Q, b, {f: (t, 0) for f in FACES})
        elif sh == 'fence_gate':
            cd = st.get('minecraft:cardinal_direction') or ['south', 'west', 'north', 'east'][int(st.get('direction', 0)) % 4]
            dy = -3 if st.get('in_wall_bit') else 0
            parts = [(0, 5, 7, 2, 16, 9), (14, 5, 7, 16, 16, 9)]
            if st.get('open_bit'):
                z0, z1 = (9, 15) if cd in ('south', 'east') else (1, 7)
                parts += [(0, 6, z0, 2, 9, z1), (0, 12, z0, 2, 15, z1), (14, 6, z0, 16, 9, z1), (14, 12, z0, 16, 15, z1)]
            else:
                parts += [(2, 6, 7, 14, 9, 9), (2, 12, 7, 14, 15, 9), (6, 9, 7, 10, 12, 9)]
            for x0, y0, z0, x1, y1, z1 in parts:
                b = (x0, y0 + dy, z0, x1, y1 + dy, z1)
                if cd in ('east', 'west'):
                    b = (b[2], b[1], b[0], b[5], b[4], b[3])
                self._box(Q, b, T)
        elif sh == 'carpet' or name in ('moss_carpet', 'pale_moss_carpet'):
            self._box(Q, (0, 0, 0, 16, 1, 16), T)
        elif sh == 'plate':
            self._box(Q, (1, 0, 1, 15, 1, 15), T)
        elif name == 'snow_layer':
            self._box(Q, (0, 0, 0, 16, 2 * (int(st.get('height', 0)) + 1), 16), T)
        elif sh == 'button' or name in ('frame', 'glow_frame'):
            fd = int(st.get('facing_direction', 1))
            w, t = (6, 2) if sh == 'button' else (12, 1)
            a, b2 = 8 - w / 2, 8 + w / 2
            h0, h1 = (6, 10) if sh == 'button' else (2, 14)
            b = {0: (a, 16 - t, h0, b2, 16, h1), 1: (a, 0, h0, b2, t, h1), 2: (a, h0, 16 - t, b2, h1, 16),
                 3: (a, h0, 0, b2, h1, t), 4: (16 - t, h0, a, 16, h1, b2), 5: (0, h0, a, t, h1, b2)}[fd]
            self._box(Q, b, T, uv=A6 if sh != 'button' else None)
        elif sh == 'lantern':
            t = T['north'][0]
            body = {f: (0, 2, 6, 9) for f in ('north', 'south', 'west', 'east')}
            body.update(up=(0, 9, 6, 15), down=(0, 9, 6, 15))
            cap = {f: (1, 0, 5, 2) for f in ('north', 'south', 'west', 'east')}
            cap.update(up=(1, 10, 5, 14), down=(1, 10, 5, 14))
            y = 1 if st.get('hanging') else 0
            TT = {f: (t, 0) for f in FACES}
            self._box(Q, (5, y, 5, 11, y + 7, 11), TT, F_EMISSIVE, uv=body)
            self._box(Q, (6, y + 7, 6, 10, y + 9, 10), TT, 0, uv=cap)
            if st.get('hanging'):
                self._box(Q, (7, 10, 7, 9, 16, 9), flat)
        elif sh == 'chain':
            ax = st.get('pillar_axis', 'y')
            t1, t2 = T['north'][0], T['up'][0]
            if ax == 'y':
                self._plane(Q, (6.5, 16, 8), (3, 0, 0), (0, -16, 0), t1, (0, 0, 3, 16))
                self._plane(Q, (8, 16, 6.5), (0, 0, 3), (0, -16, 0), t1, (3, 0, 6, 16))
            elif ax == 'x':
                self._plane(Q, (0, 9.5, 8), (0, -3, 0), (16, 0, 0), t1, (0, 0, 3, 16))
                self._plane(Q, (0, 8, 6.5), (0, 0, 3), (16, 0, 0), t1, (3, 0, 6, 16))
            else:
                self._plane(Q, (8, 9.5, 0), (0, -3, 0), (0, 0, 16), t1, (0, 0, 3, 16))
                self._plane(Q, (6.5, 8, 0), (3, 0, 0), (0, 0, 16), t1, (3, 0, 6, 16))
        elif sh == 'rod' or sh == 'torch':
            fd = int(st.get('facing_direction', 1)) if sh == 'rod' else 1
            long = (0, 16) if sh == 'rod' else (0, 10)
            ax = {0: 1, 1: 1, 2: 2, 3: 2, 4: 0, 5: 0}[fd]
            b = [7, 7, 7, 9, 9, 9]
            b[ax], b[ax + 3] = long
            self._box(Q, tuple(b), flat, F_EMISSIVE if name in ('end_rod', 'torch', 'soul_torch', 'copper_torch') else 0)
            if name.endswith('lightning_rod'):
                h = [6, 6, 6, 10, 10, 10]
                h[ax], h[ax + 3] = (12, 16) if fd in (1, 3, 5) else (0, 4)
                self._box(Q, tuple(h), flat)
        elif sh == 'candle':
            pos = [(7, 7)], [(5, 7), (9, 8)], [(5, 6), (9, 6), (7, 10)], [(5, 5), (9, 5), (5, 9), (9, 10)]
            for i, (x, z) in enumerate(pos[min(3, int(st.get('candles', 0)))]):
                self._box(Q, (x, 0, z, x + 2, 6 - (i % 2), z + 2), flat)
                if st.get('lit'):
                    self._box(Q, (x + 0.5, 6 - (i % 2), z + 0.5, x + 1.5, 8 - (i % 2), z + 1.5),
                              {f: (self._tex(np.array([[[255, 214, 120, 255]]], np.uint8), ('flame',)), 0) for f in FACES}, F_EMISSIVE)
        elif sh == 'plant' or name in ('amethyst_cluster', 'cocoa', 'spore_blossom', 'chorus_flower'):
            t = T['north'][0]
            self._plane(Q, (1, 16, 1), (14, 0, 14), (0, -16, 0), t)
            self._plane(Q, (15, 16, 1), (-14, 0, 14), (0, -16, 0), t)
        elif name in ('waterlily', 'pink_petals', 'wildflowers', 'leaf_litter', 'rail', 'golden_rail', 'detector_rail',
                      'activator_rail', 'redstone_wire', 'sculk_vein', 'unpowered_repeater', 'powered_repeater',
                      'unpowered_comparator', 'powered_comparator'):
            self._plane(Q, (0, 0.4, 0), (16, 0, 0), (0, 0, 16), T['up'][0])
        elif name in ('ladder', 'vine', 'glow_lichen'):
            fd = int(st.get('facing_direction', 3))
            t = T['north'][0]
            if fd == 2:
                self._plane(Q, (16, 16, 15.2), (-16, 0, 0), (0, -16, 0), t)
            elif fd == 4:
                self._plane(Q, (15.2, 16, 0), (0, 0, 16), (0, -16, 0), t)
            elif fd == 5:
                self._plane(Q, (0.8, 16, 16), (0, 0, -16), (0, -16, 0), t)
            else:
                self._plane(Q, (0, 16, 0.8), (16, 0, 0), (0, -16, 0), t)
        elif name == 'scaffolding':
            side = {f: T['north'] for f in ('north', 'south', 'west', 'east')}
            self._box(Q, (0, 14, 0, 16, 16, 16), dict(side, up=T['up'], down=T['up']))
            for x, z in ((0, 0), (14, 0), (0, 14), (14, 14)):
                self._box(Q, (x, 0, z, x + 2, 14, z + 2), side, faces=('north', 'south', 'west', 'east'))
        elif name in ('water', 'flowing_water'):
            self._box(Q, (0, 0, 0, 16, 14, 16), T, F_TRANSLUCENT)
        elif sh == 'sign':
            fd = int(st.get('facing_direction', 3))
            pl = {f: (self._flat(name), 0) for f in FACES}
            if name.endswith('wall_sign'):
                b = {2: (0, 4, 14, 16, 12, 16), 3: (0, 4, 0, 16, 12, 2), 4: (14, 4, 0, 16, 12, 16), 5: (0, 4, 0, 2, 12, 16)}.get(fd, (0, 4, 0, 16, 12, 2))
                self._box(Q, b, pl)
            elif name.endswith('hanging_sign'):
                self._box(Q, (1, 0, 7, 15, 10, 9), pl)
                self._box(Q, (3, 10, 7.5, 4, 16, 8.5), pl)
                self._box(Q, (12, 10, 7.5, 13, 16, 8.5), pl)
            else:
                self._box(Q, (0, 8, 7, 16, 16, 9), pl)
                self._box(Q, (7, 0, 7, 9, 8, 9), pl)
            self.approx.add(name)
        elif sh == 'bed':
            self._box(Q, (0, 0, 0, 16, 9, 16), flat)
            self.approx.add(name)
        elif sh == 'head':
            fd = int(st.get('facing_direction', 1))
            col = U(self._rgb(HEAD_RGB.get(name, (150, 150, 150))))
            if fd in (2, 3, 4, 5):
                put([((4, 4, 0, 12, 12, 8), col)], {3: 0, 4: 1, 2: 2, 5: 3}[fd])
            else:
                put([((4, 0, 4, 12, 8, 12), col)])
            self.approx.add(name)
        elif name == 'flower_pot':
            self._box(Q, (5, 0, 5, 11, 6, 11), flat)
        elif name == 'decorated_pot':
            self._box(Q, (1, 0, 1, 15, 13, 15), T, uv=A6)
            self._box(Q, (5, 13, 5, 11, 16, 11), flat)
        elif name in ('chest', 'trapped_chest', 'ender_chest', 'copper_chest'):
            self._box(Q, (1, 0, 1, 15, 14, 15), T, uv=A6)
        elif name in ('azalea', 'flowering_azalea'):
            self._box(Q, (0, 8, 0, 16, 16, 16), {f: T['north'] for f in ('north', 'south', 'west', 'east')} | {'up': T['up']})
            self._plane(Q, (1, 16, 1), (14, 0, 14), (0, -16, 0), T['east'][0])
            self._plane(Q, (15, 16, 1), (-14, 0, 14), (0, -16, 0), T['east'][0])
        elif name in PART_HEIGHT:
            self._box(Q, (0, 0, 0, 16, PART_HEIGHT[name], 16), T)
        elif name in ('cactus',):
            self._box(Q, (1, 0, 1, 15, 16, 15), T)
        elif name == 'cake':
            self._box(Q, (1 + 2 * int(st.get('bite_counter', 0)), 0, 1, 15, 8, 15), T)
        elif name in ('heavy_core', 'conduit', 'dried_ghast', 'sniffer_egg'):
            b = {'heavy_core': (4, 0, 4, 12, 8, 12), 'conduit': (5, 5, 5, 11, 11, 11), 'dried_ghast': (3, 0, 3, 13, 10, 13),
                 'sniffer_egg': (1, 0, 2, 15, 16, 14)}[name]
            self._box(Q, b, T if name != 'conduit' else flat)
        elif name == 'dragon_egg':
            for b in ((3, 0, 3, 13, 2, 13), (1, 2, 1, 15, 8, 15), (2, 8, 2, 14, 11, 14), (4, 11, 4, 12, 14, 12), (6, 14, 6, 10, 16, 10)):
                self._box(Q, b, T)
        elif name.endswith('anvil'):
            turns = 1 if st.get('minecraft:cardinal_direction') in ('east', 'west') else 0
            put([(b, T) for b in ((2, 0, 2, 14, 4, 14), (4, 4, 3, 12, 5, 13), (6, 5, 4, 10, 10, 12), (3, 10, 0, 13, 16, 16))], turns)
        elif name == 'grindstone':
            leg, piv, rnd, side = (self._tk(name, 'grindstone_' + s, True) for s in ('leg', 'pivot', 'round', 'side'))
            wheel = {f: (side if f in ('west', 'east') else rnd) for f in FACES}
            parts = [((2, 0, 6, 4, 7, 10), U(leg)), ((12, 0, 6, 14, 7, 10), U(leg)), ((2, 7, 5, 4, 13, 11), U(piv)),
                     ((12, 7, 5, 14, 13, 11), U(piv)), ((4, 4, 2, 12, 16, 14), wheel)]
            att, d = st.get('attachment', 'standing'), int(st.get('direction', 0))
            if att in ('side', 'multiple'):
                put(parts, d, wall=True)
            else:
                put(parts, d % 2, flip=att == 'hanging')
        elif name == 'lectern':
            put([((0, 0, 0, 16, 2, 16), T), ((4, 2, 4, 12, 13, 12), T), ((0, 12, 1, 16, 16, 15), T)])
        elif name == 'bell':
            gold, stone, wood = (self._tk(name, key, True) for key in ('bell_side', 'bell_stone', 'dark_oak_planks'))
            att, d = st.get('attachment', 'standing'), int(st.get('direction', 0))
            put([((5, 6, 5, 11, 13, 11), U(gold)), ((4, 4, 4, 12, 6, 12), U(gold))])
            if att == 'hanging':
                put([((7, 13, 7, 9, 16, 9), U(wood))])
            elif att == 'standing':
                put([((2, 13, 7, 14, 15, 9), U(wood)), ((0, 0, 6, 2, 16, 10), U(stone)), ((14, 0, 6, 16, 16, 10), U(stone))], d % 2)
            elif att == 'side':
                put([((7, 13, 0, 9, 15, 13), U(wood))], d)
            else:
                put([((7, 13, 0, 9, 15, 16), U(wood))], d % 2)
        elif name in ('campfire', 'soul_campfire'):
            lit = not st.get('extinguished')
            keys = self.lib.keys_for(name) or {}
            ks = set(keys.values())
            log = self._tk(name, next((x for x in ks if x.endswith('log')), 'campfire_log'), True)
            ember = self._tk(name, next((x for x in ks if x.endswith('log_lit')), 'campfire_log_lit'), True)
            turns = 1 if st.get('minecraft:cardinal_direction') in ('east', 'west') else 0
            put([((1, 0, 0, 5, 4, 16), U(log)), ((11, 0, 0, 15, 4, 16), U(log)), ((0, 3, 1, 16, 7, 5), U(log)),
                 ((0, 3, 11, 16, 7, 15), U(log))], turns)
            put([((5, 0, 0, 11, 1, 16), U(ember if lit else log))], turns, flags=F_EMISSIVE if lit else 0)
            if lit:
                fire = self._tk(name, next((x for x in ks if x.endswith('fire')), 'campfire_fire'))[0]
                self._plane(Q, (2, 17, 2), (12, 0, 12), (0, -16, 0), fire, flags=F_DOUBLE | F_EMISSIVE)
                self._plane(Q, (14, 17, 2), (-12, 0, 12), (0, -16, 0), fire, flags=F_DOUBLE | F_EMISSIVE)
        elif name in ('cauldron', 'composter'):
            y0 = 3 if name == 'cauldron' else 0
            if name == 'cauldron':            # blocks.json 給的面對應含水的貼圖，這裡直接指定
                sd, tp, bt = (self._tk(name, 'cauldron_' + x) for x in ('side', 'top', 'bottom'))
                T = {f: sd for f in RING} | {'up': tp, 'down': bt}
                put([(b, T) for b in ((0, 0, 0, 4, 3, 4), (12, 0, 0, 16, 3, 4), (0, 0, 12, 4, 3, 16), (12, 0, 12, 16, 3, 16))])
            put([(b, T) for b in ((0, y0, 0, 2, 16, 16), (14, y0, 0, 16, 16, 16), (2, y0, 0, 14, 16, 2), (2, y0, 14, 14, 16, 16),
                                  (2, y0, 2, 14, y0 + 2, 14))])
            lvl = int(st.get('fill_level', st.get('composter_fill_level', 0)))
            if lvl:
                liquid = st.get('cauldron_liquid', 'compost')
                rgb = {'water': (58, 104, 204), 'lava': (232, 112, 28), 'powder_snow': (244, 250, 252)}.get(liquid, (104, 78, 42))
                top = min(15, y0 + 2 + lvl * (2 if name == 'cauldron' else 1.5))
                self._box(Q, (2, y0 + 2, 2, 14, top, 14), U(self._rgb(rgb)), F_EMISSIVE if liquid == 'lava' else 0, faces=('up',))
        elif name == 'hopper':
            fd = int(st.get('facing_direction', 0))
            put([(b, T) for b in ((0, 10, 0, 16, 11, 16), (0, 11, 0, 2, 16, 16), (14, 11, 0, 16, 16, 16), (2, 11, 0, 14, 16, 2),
                                  (2, 11, 14, 14, 16, 16), (4, 4, 4, 12, 10, 12))])
            spout = {2: (6, 4, 0, 10, 8, 4), 3: (6, 4, 12, 10, 8, 16), 4: (0, 4, 6, 4, 8, 10), 5: (12, 4, 6, 16, 8, 10)}.get(fd, (6, 0, 6, 10, 4, 10))
            put([(spout, T)])
        elif name == 'brewing_stand':
            rod, base = self._tk(name, 'brewing_stand', True), self._tk(name, 'brewing_stand_base', True)
            put([((7, 0, 7, 9, 14, 9), U(rod)), ((9, 0, 5, 15, 2, 11), U(base)), ((1, 0, 1, 7, 2, 7), U(base)), ((1, 0, 9, 7, 2, 15), U(base))])
        elif name == 'lever':
            ld = st.get('lever_direction', 'up_north_south')
            parts = [((5, 0, 4, 11, 3, 12), U(self._rgb((122, 122, 122)))), ((7, 3, 9, 9, 10, 11), U(self._rgb((112, 86, 50))))]
            if ld.startswith(('up', 'down')):
                put(parts, 1 if ld.endswith('east_west') else 0, flip=ld.startswith('down'))
            else:
                put(parts, {'south': 0, 'west': 1, 'north': 2, 'east': 3}.get(ld, 0), wall=True)
        elif name == 'tripwire_hook':
            g = U(self._rgb((120, 104, 82)))
            put([((6, 2, 0, 10, 10, 2), g), ((7, 4, 2, 9, 6, 8), g)], int(st.get('direction', 0)))
        elif name == 'bamboo':
            w = 1.5 if st.get('bamboo_stalk_thickness') == 'thick' else 1
            put([((8 - w, 0, 8 - w, 8 + w, 16, 8 + w), U(self._tk(name, 'bamboo_stem', True)))])
            leaf = st.get('bamboo_leaf_size', 'no_leaves')
            if leaf != 'no_leaves':
                t = self._tk(name, 'bamboo_small_leaf' if leaf == 'small_leaves' else 'bamboo_leaf')[0]
                self._plane(Q, (0, 16, 8), (16, 0, 0), (0, -16, 0), t)
                self._plane(Q, (8, 16, 0), (0, 0, 16), (0, -16, 0), t)
        elif name == 'pointed_dripstone':
            th = st.get('dripstone_thickness', 'tip')
            t = self._tk(name, 'pointed_dripstone_' + th)[0]
            v = (0, 0, 16, 16) if not st.get('hanging') else (0, 16, 16, 0)
            self._plane(Q, (1, 16, 1), (14, 0, 14), (0, -16, 0), t, v)
            self._plane(Q, (15, 16, 1), (-14, 0, 14), (0, -16, 0), t, v)
        elif name == 'big_dripleaf':
            stem = self._tk(name, 'big_dripleaf_stem')[0]
            self._plane(Q, (3, 16, 3), (10, 0, 10), (0, -16, 0), stem)
            self._plane(Q, (13, 16, 3), (-10, 0, 10), (0, -16, 0), stem)
            if st.get('big_dripleaf_head', True):
                top = self._tk(name, 'big_dripleaf_top')
                self._box(Q, (0, 13, 0, 16, 15, 16), {'up': top, 'down': top})
        elif name in ('sea_pickle', 'turtle_egg'):
            n = int(st.get('cluster_count', 0)) if name == 'sea_pickle' else ['one_egg', 'two_egg', 'three_egg', 'four_egg'].index(st.get('turtle_egg_count', 'one_egg'))
            g = U(self._tk(name, name, True))
            for i, (x, z) in enumerate([(6, 6), (2, 9), (9, 2), (10, 10)][:n + 1]):
                self._box(Q, (x, 0, z, x + 4, 6 - i % 2, z + 4), g)
        else:
            self._box(Q, (0, 0, 0, 16, 16, 16), T, glow)
            if sh != 'full' and name not in FULLISH:
                self.approx.add(name)
        self._models[k] = (Q, ctx)
        return self._models[k]

    def _ctx_model(self, k, ctx, key):
        ck = (k, key)
        if ck in self._ctx:
            return self._ctx[ck]
        self._rec = []
        Q = self._ctx_build(k, ctx, key)
        self.boxes[ck], self._rec = self._rec, None
        self._ctx[ck] = Q
        return Q

    def _ctx_build(self, k, ctx, key):
        name, st = self.palette[k]
        T = self._face_tex(name, st)
        Q = []
        if ctx == 'stairs':
            d = int(st.get('weirdo_direction', 0))
            up = bool(st.get('upside_down_bit'))
            by, sy = ((8, 16), (0, 8)) if up else ((0, 8), (8, 16))
            self._box(Q, (0, by[0], 0, 16, by[1], 16), T)
            fx, fz = [(1, 0), (-1, 0), (0, 1), (0, -1)][d]            # 高側方向
            lx, lz = fz, -fx                                          # 高側的左手邊（逆時針）
            def quad(sx, sz):                                         # sx/sz ∈ {-1,+1} → 該象限的 XZ 範圍
                return (8 if sx > 0 else 0, sy[0], 8 if sz > 0 else 0, 16 if sx > 0 else 8, sy[1], 16 if sz > 0 else 8)
            def q(front, left):                                       # front=+1 高側、left=+1 左側
                return quad(front * fx + left * lx, front * fz + left * lz)
            parts = {'straight': [q(1, 1), q(1, -1)], 'outer_left': [q(1, 1)], 'outer_right': [q(1, -1)],
                     'inner_left': [q(1, 1), q(1, -1), q(-1, 1)], 'inner_right': [q(1, 1), q(1, -1), q(-1, -1)]}[key]
            for b in parts:
                self._box(Q, b, T)
        elif ctx == 'fence':
            self._box(Q, (6, 0, 6, 10, 16, 10), T)
            for bit, rails in ((1, [(7, 12, 0, 9, 15, 6), (7, 6, 0, 9, 9, 6)]), (2, [(10, 12, 7, 16, 15, 9), (10, 6, 7, 16, 9, 9)]),
                               (4, [(7, 12, 10, 9, 15, 16), (7, 6, 10, 9, 9, 16)]), (8, [(0, 12, 7, 6, 15, 9), (0, 6, 7, 6, 9, 9)])):
                if key & bit:
                    for b in rails:
                        self._box(Q, b, T)
        elif ctx == 'pane':
            self._box(Q, (7, 0, 7, 9, 16, 9), T)
            for bit, b in ((1, (7, 0, 0, 9, 16, 7)), (2, (9, 0, 7, 16, 16, 9)), (4, (7, 0, 9, 9, 16, 16)), (8, (0, 0, 7, 7, 16, 9))):
                if key & bit:
                    self._box(Q, b, T)
        elif ctx == 'wall':
            mask, tall, post = key
            if post:
                self._box(Q, (4, 0, 4, 12, 16, 12), T)
            for bit, b in ((1, (5, 0, 0, 11, 14, 8)), (2, (8, 0, 5, 16, 14, 11)), (4, (5, 0, 8, 11, 14, 16)), (8, (0, 0, 5, 8, 14, 11))):
                if mask & bit:
                    b = list(b)
                    if tall & bit:
                        b[4] = 16
                    self._box(Q, tuple(b), T)
        return Q

    def _stair_shape(self, x, y, z, k):
        """依鄰接樓梯推斷轉角形狀（遊戲載入後也會這樣重算）。"""
        A, pal = self.A, self.palette
        st = pal[k][1]
        d = int(st.get('weirdo_direction', 0))
        up = bool(st.get('upside_down_bit'))
        vec = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        fx, fz = vec[d]
        lx, lz = fz, -fx

        def stair_at(dx, dz):
            nx, nz = x + dx, z + dz
            if not (0 <= nx < A.shape[0] and 0 <= nz < A.shape[2]):
                return None
            nk = int(A[nx, y, nz])
            nn, ns = pal[nk]
            if shape_of(nn) != 'stairs' or bool(ns.get('upside_down_bit')) != up:
                return None
            return vec[int(ns.get('weirdo_direction', 0))]

        b = stair_at(fx, fz)                       # 高側那格
        if b and b[0] * fx + b[1] * fz == 0:       # 垂直
            if stair_at(-b[0], -b[1]) != (fx, fz):
                return 'outer_left' if b == (lx, lz) else 'outer_right'
        f = stair_at(-fx, -fz)                     # 低側那格
        if f and f[0] * fx + f[1] * fz == 0:
            if stair_at(f[0], f[1]) != (fx, fz):
                return 'inner_left' if f == (lx, lz) else 'inner_right'
        return 'straight'

    def _build(self):
        A = self.A
        X, Y, Z = A.shape
        kind, pal = self.kind, self.palette
        K = kind[A]
        P = np.pad(K, 1, constant_values=0)
        opq = P == 1
        # 六個方向的鄰居是不是不透明整塊（用來剔除看不到的面）
        hid = {'up': opq[1:-1, 2:, 1:-1], 'down': opq[1:-1, :-2, 1:-1], 'north': opq[1:-1, 1:-1, :-2],
               'south': opq[1:-1, 1:-1, 2:], 'west': opq[:-2, 1:-1, 1:-1], 'east': opq[2:, 1:-1, 1:-1]}
        rows = []
        xs, ys, zs = np.nonzero(K)
        conn = {'north': (0, -1, 1), 'east': (1, 0, 2), 'south': (0, 1, 4), 'west': (-1, 0, 8)}
        shapes = {int(k): shape_of(pal[int(k)][0]) for k in np.unique(A)}
        for x, y, z in zip(xs.tolist(), ys.tolist(), zs.tolist()):
            k = int(A[x, y, z])
            Q, ctx = self._model(k)
            name, st = pal[k]
            if ctx == 'stairs':
                Q = self._ctx_model(k, ctx, self._stair_shape(x, y, z, k))
            elif ctx in ('fence', 'pane', 'wall'):
                mask = tall = 0
                has_state = any(s.startswith(('minecraft:connection_', 'wall_connection_type_')) for s in st)
                state_on = any(st.get(s) not in (False, 'none', None) for s in st
                               if s.startswith(('minecraft:connection_', 'wall_connection_type_')))
                for dname, (dx, dz, bit) in conn.items():
                    if has_state and state_on:
                        v = st.get('minecraft:connection_' + dname, st.get('wall_connection_type_' + dname))
                        if v not in (False, 'none', None):
                            mask |= bit
                            if v == 'tall':
                                tall |= bit
                    else:
                        nx, nz = x + dx, z + dz
                        if 0 <= nx < X and 0 <= nz < Z:
                            nk = int(A[nx, y, nz])
                            ns = shapes[nk]
                            if kind[nk] == 1 or (ctx == 'fence' and ns in ('fence', 'fence_gate')) or \
                                    (ctx != 'fence' and ns in ('pane', 'wall')):
                                mask |= bit
                if ctx == 'wall':
                    post = bool(st.get('wall_post_bit', True)) if (has_state and state_on) else not (mask in (5, 10))
                    key = (mask, tall, post or mask == 0)
                else:
                    key = mask
                Q = self._ctx_model(k, ctx, key)
            same_cull = kind[k] == 2 and (('glass' in name and shape_of(name) == 'full') or name in ('water', 'flowing_water', 'ice'))
            for (fid, P0, U, V, tex, uv, rot, flags, boundary) in Q:
                if boundary:
                    if hid[boundary][x, y, z]:
                        continue
                    if same_cull:
                        dx, dy, dz = NORMAL[boundary]
                        nx, ny, nz = x + dx, y + dy, z + dz
                        if 0 <= nx < X and 0 <= ny < Y and 0 <= nz < Z and pal[int(A[nx, ny, nz])][0] == name:
                            continue
                rows.append((x, y, z, fid, *P0, *U, *V, tex, *uv, rot, flags))
        if not rows:
            raise SystemExit('沒有可畫的方塊')
        R = np.array(rows, dtype=np.float64)
        cell = R[:, 0:3]
        self.q_face = R[:, 3].astype(np.int8)
        self.q_P0 = cell + R[:, 4:7] / 16.0
        self.q_U = R[:, 7:10] / 16.0
        self.q_V = R[:, 10:13] / 16.0
        self.q_tex = R[:, 13].astype(np.int32)
        self.q_uv = R[:, 14:18]
        self.q_rot = R[:, 18].astype(np.int8)
        self.q_flags = R[:, 19].astype(np.int8)
        self.q_cell = cell.astype(np.int32)
        self._corner_light()

    def _corner_light(self):
        """每個四邊形四個角的天光、方塊光、環境遮蔽（仿遊戲的平滑光照）。"""
        N = len(self.q_face)
        C = np.stack([self.q_P0, self.q_P0 + self.q_U, self.q_P0 + self.q_V, self.q_P0 + self.q_U + self.q_V], axis=1)  # N,4,3
        sky = np.zeros((N, 4), np.float32)
        blk = np.zeros((N, 4), np.float32)
        ao = np.ones((N, 4), np.float32)
        dims = np.array(self.A.shape)
        axis_of = np.array([1, 1, 2, 2, 0, 0, -1])[self.q_face]
        sign_of = np.array([1, -1, -1, 1, -1, 1, 0])[self.q_face]
        for a in range(3):
            sel = np.nonzero(axis_of == a)[0]
            if not len(sel):
                continue
            b, c = [i for i in range(3) if i != a]
            Cs = C[sel]
            layer = np.floor(Cs[:, :, a] + sign_of[sel][:, None] * 0.01).astype(int)
            gb = np.rint(Cs[:, :, b]).astype(int)
            gc = np.rint(Cs[:, :, c]).astype(int)
            s_sum = np.zeros(layer.shape, np.float32)
            b_sum = np.zeros(layer.shape, np.float32)
            n_open = np.zeros(layer.shape, np.float32)
            for ob in (-1, 0):
                for oc in (-1, 0):
                    idx = [None, None, None]
                    idx[a] = np.clip(layer, -1, dims[a]) + 1
                    idx[b] = np.clip(gb + ob, -1, dims[b]) + 1
                    idx[c] = np.clip(gc + oc, -1, dims[c]) + 1
                    op = ~self.solid[idx[0], idx[1], idx[2]]
                    s_sum += self.sky[idx[0], idx[1], idx[2]] * op
                    b_sum += self.blk[idx[0], idx[1], idx[2]] * op
                    n_open += op
            n = np.maximum(n_open, 1)
            sky[sel] = s_sum / n
            blk[sel] = b_sum / n
            ao[sel] = np.array([0.45, 0.5, 0.66, 0.84, 1.0], np.float32)[n_open.astype(int)]
        sel = np.nonzero(axis_of < 0)[0]
        if len(sel):
            cx, cy, cz = (self.q_cell[sel] + 1).T
            sky[sel] = self.sky[cx, cy, cz][:, None]
            blk[sel] = self.blk[cx, cy, cz][:, None]
        self.q_sky, self.q_blk, self.q_ao = sky, blk, ao


TIMES = {   # 天光強度、天光顏色、天空上/下顏色、環境底光
    'day': (1.0, (1.0, 1.0, 1.0), (118, 164, 240), (196, 222, 250), 0.055),
    'dusk': (0.42, (1.0, 0.86, 0.74), (70, 86, 140), (236, 170, 120), 0.05),
    'night': (0.13, (0.62, 0.72, 1.0), (10, 14, 30), (28, 36, 62), 0.035),
}
WARM = np.array([1.0, 0.86, 0.62], np.float32)


def _curve(level):
    f = np.clip(level / 15.0, 0, 1)
    return f / (4.0 - 3.0 * f)


def render(scene, cam, out=None, *, size=(1600, 900), ss=2, time='day', title=None, note=True, bloom=True):
    """畫一張圖。回傳 PIL Image；給 out 就存檔。ss 是超取樣倍數（2 已足夠平滑）。"""
    W, H = size[0] * ss, size[1] * ss
    day, skycol, top, bottom, ambient = TIMES[time]
    skycol = np.array(skycol, np.float32)
    focal = (H / 2) / math.tan(math.radians(cam.fov) / 2)
    near = 0.08
    g = np.linspace(0, 1, H)[:, None, None]
    img = (np.array(top, np.float32) * (1 - g) + np.array(bottom, np.float32) * g) * np.ones((1, W, 1), np.float32)
    zbuf = np.full((H, W), np.inf, np.float32)
    glow = np.zeros((H, W), np.float32)
    DX = (np.arange(W) + 0.5 - W / 2).astype(np.float64)
    DY = (np.arange(H) + 0.5 - H / 2).astype(np.float64)

    P0, U, V = scene.q_P0, scene.q_U, scene.q_V
    nrm = np.array([NORMAL[f] for f in FACES] + [(0, 0, 0)], float)[scene.q_face]
    diag = scene.q_face == 6
    if diag.any():
        nd = np.cross(U[diag], V[diag])
        nrm[diag] = nd / np.linalg.norm(nd, axis=1, keepdims=True)
    rel = P0 - cam.eye
    centre = rel + (U + V) / 2
    facing = (nrm * centre).sum(1) < 0
    keep = facing | ((scene.q_flags & F_DOUBLE) > 0)
    C = np.stack([rel, rel + U, rel + V, rel + U + V], axis=1)
    zc = C @ cam.f
    xc = C @ cam.r
    yc = C @ cam.u
    keep &= (zc > near).any(1)
    zs = np.maximum(zc, 1e-6)
    sx = W / 2 + focal * xc / zs
    sy = H / 2 - focal * yc / zs
    clipped = (zc <= near).any(1)
    x0 = np.where(clipped, 0, np.floor(sx.min(1))).clip(0, W).astype(int)
    x1 = np.where(clipped, W, np.ceil(sx.max(1)) + 1).clip(0, W).astype(int)
    y0 = np.where(clipped, 0, np.floor(sy.min(1))).clip(0, H).astype(int)
    y1 = np.where(clipped, H, np.ceil(sy.max(1)) + 1).clip(0, H).astype(int)
    keep &= (x1 > x0) & (y1 > y0)
    # 預先算好每個四邊形的射線求交係數
    nP = (nrm * rel).sum(1)
    nr, nu, nf = nrm @ cam.r, nrm @ cam.u, nrm @ cam.f
    Uh = U / (U * U).sum(1, keepdims=True)
    Vh = V / (V * V).sum(1, keepdims=True)
    eU, eV = -(rel * Uh).sum(1), -(rel * Vh).sum(1)
    Ur, Uu, Uf = Uh @ cam.r, Uh @ cam.u, Uh @ cam.f
    Vr, Vu, Vf = Vh @ cam.r, Vh @ cam.u, Vh @ cam.f
    translucent = np.array([scene.textures[t][1] for t in scene.q_tex]) | ((scene.q_flags & F_TRANSLUCENT) > 0)
    depth = zc.mean(1)
    order = np.nonzero(keep & ~translucent)[0]
    order = order[np.argsort(depth[order])]
    order_t = np.nonzero(keep & translucent)[0]
    order_t = order_t[np.argsort(-depth[order_t])]
    tmin = near / focal
    shade = SHADE[scene.q_face]
    q_sky, q_blk, q_ao = scene.q_sky, scene.q_blk, scene.q_ao
    q_uv, q_rot, q_flags, q_tex = scene.q_uv, scene.q_rot, scene.q_flags, scene.q_tex

    for blend, idxs in ((False, order), (True, order_t)):
        for i in idxs:
            ax0, ax1, ay0, ay1 = x0[i], x1[i], y0[i], y1[i]
            dx = DX[ax0:ax1][None, :]
            dy = DY[ay0:ay1][:, None]
            den = nf[i] * focal + nr[i] * dx - nu[i] * dy
            with np.errstate(divide='ignore', invalid='ignore'):
                t = nP[i] / den
            u = eU[i] + t * (Uf[i] * focal + Ur[i] * dx - Uu[i] * dy)
            v = eV[i] + t * (Vf[i] * focal + Vr[i] * dx - Vu[i] * dy)
            zb = zbuf[ay0:ay1, ax0:ax1]
            m = (u >= 0) & (u < 1) & (v >= 0) & (v < 1) & (t > tmin) & (t < zb)
            if not m.any():
                continue
            iy, ix = np.nonzero(m)
            uu, vv, tt = u[iy, ix], v[iy, ix], t[iy, ix]
            r = q_rot[i]
            if r == 1:
                ru, rv = vv, 1 - uu
            elif r == 2:
                ru, rv = 1 - uu, 1 - vv
            elif r == 3:
                ru, rv = 1 - vv, uu
            else:
                ru, rv = uu, vv
            tex = scene.textures[q_tex[i]][0]
            th, tw = tex.shape[:2]
            ua, va, ub, vb = q_uv[i]
            tx = np.clip(((ua + ru * (ub - ua)) / 16.0 * tw).astype(int), 0, tw - 1)
            ty = np.clip(((va + rv * (vb - va)) / 16.0 * th).astype(int), 0, th - 1)
            px = tex[ty, tx]
            a = px[:, 3]
            if blend or (q_flags[i] & F_TRANSLUCENT):
                sel = a > 8
            else:
                sel = a >= 128
            if not sel.any():
                continue
            if not sel.all():
                iy, ix, uu, vv, tt, px, a = iy[sel], ix[sel], uu[sel], vv[sel], tt[sel], px[sel], a[sel]
            col = px[:, :3].astype(np.float32)
            if q_flags[i] & F_EMISSIVE:
                lit = np.float32(1.12)
                col = col * lit
            else:
                s4, b4, a4 = q_sky[i], q_blk[i], q_ao[i]
                bil = lambda c: c[0] + (c[1] - c[0]) * uu + (c[2] - c[0]) * vv + (c[0] - c[1] - c[2] + c[3]) * uu * vv
                ls = _curve(bil(s4)) * day
                lb = _curve(bil(b4))
                light = np.maximum(ls[:, None] * skycol[None, :], lb[:, None] * WARM[None, :])
                light = ambient + (1 - ambient) * light
                col = col * light * (bil(a4) * shade[i])[:, None]
            yy, xx = iy + ay0, ix + ax0
            if blend or (q_flags[i] & F_TRANSLUCENT):
                al = (a.astype(np.float32) / 255.0)[:, None]
                if q_flags[i] & F_TRANSLUCENT:
                    al = np.full_like(al, 0.62)
                img[yy, xx] = img[yy, xx] * (1 - al) + col * al
            else:
                img[yy, xx] = col
                zbuf[yy, xx] = tt
                if q_flags[i] & F_EMISSIVE:
                    glow[yy, xx] = 1.0
                else:
                    glow[yy, xx] = 0.0
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGB')
    if bloom and glow.any():
        gl = Image.fromarray((glow * 255).astype(np.uint8), 'L')
        halo = np.asarray(gl.filter(ImageFilter.GaussianBlur(7 * ss)), np.float32) / 255.0
        wide = np.asarray(gl.filter(ImageFilter.GaussianBlur(22 * ss)), np.float32) / 255.0
        k = (0.42 if time == 'day' else 0.75)
        arr = np.asarray(im, np.float32) + (halo[..., None] * 0.6 + wide[..., None] * 0.5) * k * np.array([255, 200, 120], np.float32)
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB')
    if ss > 1:
        im = im.resize(size, Image.LANCZOS)
    if title or note:
        d = ImageDraw.Draw(im, 'RGBA')
        fs = max(14, size[1] // 42)
        if title:
            f = _font(int(fs * 1.5))
            box = d.textbbox((0, 0), title, font=f)
            d.rectangle([0, 0, box[2] + 36, box[3] + 26], fill=(0, 0, 0, 120))
            d.text((18, 10), title, font=f, fill=(255, 255, 255, 255))
        if note:
            msg = '依方塊資料與官方貼圖繪製的透視圖，非遊戲截圖；方塊實體內容與少數特殊外型已簡化。'
            f = _font(fs)
            box = d.textbbox((0, 0), msg, font=f)
            d.rectangle([0, size[1] - box[3] - 18, box[2] + 28, size[1]], fill=(0, 0, 0, 120))
            d.text((14, size[1] - box[3] - 12), msg, font=f, fill=(235, 235, 235, 255))
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        im.save(out)
    return im


def montage(images, out, *, columns=2, gap=10, background=(24, 26, 32)):
    """把幾張圖並排成一張（試片比較用）。"""
    w, h = images[0].size
    rows = -(-len(images) // columns)
    im = Image.new('RGB', (columns * w + (columns + 1) * gap, rows * h + (rows + 1) * gap), background)
    for i, t in enumerate(images):
        im.paste(t, (gap + (i % columns) * (w + gap), gap + (i // columns) * (h + gap)))
    im.save(out)
    return im


def _vec(s):
    v = [float(p) for p in s.split(',')]
    if len(v) != 3:
        raise argparse.ArgumentTypeError('要 x,y,z 三個數')
    return v


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--structure', required=True, help='.mcstructure 檔')
    ap.add_argument('--cache', help='貼圖快取資料夾（預設看 MC_TEXTURE_CACHE 或系統暫存）')
    ap.add_argument('--eye', type=_vec, help='相機位置 x,y,z')
    ap.add_argument('--target', type=_vec, help='看向 x,y,z')
    ap.add_argument('--fov', type=float, default=60)
    ap.add_argument('--out', help='輸出 PNG（單一視角）')
    ap.add_argument('--views', help='多視角 JSON 檔')
    ap.add_argument('--out-dir', help='多視角輸出資料夾')
    ap.add_argument('--size', default='1600x900')
    ap.add_argument('--ss', type=int, default=2, help='超取樣倍數')
    ap.add_argument('--time', choices=list(TIMES), default='day')
    ap.add_argument('--title')
    ap.add_argument('--hide-above', type=int, help='隱藏 y >= 這個值的方塊（剖視）')
    ap.add_argument('--keep-light', action='store_true', help='剖視時光照仍當作被隱藏的方塊存在')
    a = ap.parse_args()
    size = tuple(int(v) for v in a.size.lower().split('x'))
    lib = TextureLibrary(a.cache)
    blocks, palette = load_structure(a.structure)
    hidden = None
    if a.hide_above is not None:
        hidden = np.zeros(blocks.shape, bool)
        hidden[:, a.hide_above:, :] = True
    lib.prefetch(sorted({n for n, _ in palette}))
    scene = Scene(blocks, palette, lib, hidden=hidden, light_with_hidden=a.keep_light)
    views = []
    if a.views:
        views = json.loads(Path(a.views).read_text(encoding='utf8'))
    elif a.eye and a.target:
        views = [{'name': Path(a.out or 'view').stem, 'eye': a.eye, 'target': a.target, 'fov': a.fov, 'title': a.title}]
    else:
        X, Y, Z = blocks.shape
        views = [{'name': 'overview', 'eye': [X * 1.25, Y * 1.1, Z * 1.6], 'target': [X / 2, Y * 0.35, Z / 2], 'fov': 45, 'title': a.title}]
    for v in views:
        out = a.out if (a.out and len(views) == 1) else str(Path(a.out_dir or '.') / (v['name'] + '.png'))
        render(scene, Camera(v['eye'], v['target'], v.get('fov', a.fov)), out, size=size, ss=a.ss,
               time=v.get('time', a.time), title=v.get('title'))
        print('已輸出', out)
    if scene.approx:
        print('以整塊或簡化外型近似的方塊：', ', '.join(sorted(scene.approx)))
    if lib.missing:
        print('找不到貼圖（畫成灰色條紋）：', ', '.join(sorted(lib.missing)))


if __name__ == '__main__':
    main()
