#!/usr/bin/env python3
"""方塊貼圖庫：讓模型「看得到」方塊長什麼樣，並且用長相（不是名字）找方塊。

資料來源是 Mojang 官方 bedrock-samples 資源包（blocks.json → terrain_texture.json →
textures/blocks/*.png|tga）。貼圖只下載到快取資料夾，不放進倉庫、不打進行為包。

    # 依長相找方塊（條件可任意組合；--metadata 會把結果限制在官方方塊表內）
    python block_textures.py find --hue blue --pattern bold --shape full
    python block_textures.py find --holes 0.15 --shape trapdoor
    python block_textures.py find --light light --lines h --hue brown

    # 看圖：把候選方塊的貼圖放大排成一張比對圖，用 Read 打開看
    python block_textures.py sheet --out sheet.png glazed_terracotta
    python block_textures.py sheet --out sheet.png --rotations blue_glazed_terracotta lime_glazed_terracotta
    python block_textures.py sheet --out sheet.png --names birch_trapdoor bamboo_trapdoor scaffolding

    # 單一方塊的長相描述
    python block_textures.py describe chiseled_bookshelf

快取位置：--cache，或環境變數 MC_TEXTURE_CACHE，或系統暫存資料夾。
需要 numpy 與 Pillow。
"""
import argparse
import colorsys
import concurrent.futures as cf
import json
import os
import re
import sys
import tempfile
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

RAW = 'https://raw.githubusercontent.com/Mojang/bedrock-samples/{tag}/{path}'
DEFAULT_TAG = 'v1.26.60.5'
FACES = ('up', 'down', 'north', 'south', 'west', 'east')

GRASS, FOLIAGE, SPRUCE, BIRCH = (0x79, 0xC0, 0x5A), (0x48, 0xB5, 0x18), (0x61, 0x99, 0x61), (0x80, 0xA7, 0x55)
MANGROVE, WATER, LILY = (0x8D, 0xB1, 0x27), (0x3F, 0x76, 0xE4), (0x20, 0x80, 0x30)
TINT = {
    'grass_top': GRASS, 'tallgrass': GRASS, 'fern': GRASS, 'bush': GRASS,
    'double_plant_grass_top': GRASS, 'double_plant_grass_bottom': GRASS,
    'double_plant_fern_top': GRASS, 'double_plant_fern_bottom': GRASS,
    'leaves_oak': FOLIAGE, 'leaves_jungle': FOLIAGE, 'leaves_acacia': FOLIAGE, 'leaves_big_oak': FOLIAGE,
    'leaves_oak_opaque': FOLIAGE, 'leaves_jungle_opaque': FOLIAGE, 'leaves_acacia_opaque': FOLIAGE,
    'leaves_big_oak_opaque': FOLIAGE, 'vine': FOLIAGE, 'leaves_spruce': SPRUCE, 'leaves_spruce_opaque': SPRUCE,
    'leaves_birch': BIRCH, 'leaves_birch_opaque': BIRCH, 'mangrove_leaves': MANGROVE,
    'water_still_grey': WATER, 'water_flow_grey': WATER, 'waterlily': LILY,
}
# 官方方塊名稱 → blocks.json 的 key（兩邊不同名的）
ALIASES = {
    'grass_block': 'grass', 'sea_lantern': 'seaLantern', 'iron_chain': 'chain',
    'hard_glass': 'glass', 'hard_glass_pane': 'glass_pane',
}
SHAPE_SUFFIX = [
    ('_double_slab', 'full'), ('_pressure_plate', 'plate'), ('_fence_gate', 'fence_gate'), ('fence_gate', 'fence_gate'),
    ('_hanging_sign', 'sign'), ('_wall_sign', 'sign'), ('_standing_sign', 'sign'), ('_trapdoor', 'trapdoor'),
    ('trapdoor', 'trapdoor'), ('_stairs', 'stairs'), ('_slab', 'slab'), ('_wall', 'wall'), ('_fence', 'fence'),
    ('_door', 'door'), ('_button', 'button'), ('_glass_pane', 'pane'), ('glass_pane', 'pane'), ('_bars', 'pane'),
    ('_carpet', 'carpet'), ('_candle', 'candle'), ('candle', 'candle'), ('_lantern', 'lantern'), ('lantern', 'lantern'),
    ('_chain', 'chain'), ('_rod', 'rod'), ('_banner', 'banner'), ('_shelf', 'shelf'), ('_sapling', 'plant'),
    ('_torch', 'torch'), ('torch', 'torch'), ('_bed', 'bed'), ('_head', 'head'), ('_skull', 'head'),
]
PLANTS = re.compile(r'^(poppy|dandelion|blue_orchid|allium|azure_bluet|.*_tulip|oxeye_daisy|cornflower|'
                    r'lily_of_the_valley|wither_rose|torchflower|short_grass|fern|tall_grass|large_fern|deadbush|'
                    r'sunflower|lilac|rose_bush|peony|bush|firefly_bush|.*_fungus|.*_roots|.*_sprouts|reeds|'
                    r'brown_mushroom|red_mushroom|sweet_berry_bush|cactus_flower|.*_eyeblossom|short_dry_grass|'
                    r'tall_dry_grass|bamboo_sapling|mangrove_propagule|web|.*coral(_fan)?|seagrass|kelp)$')


def shape_of(name):
    """依名稱判斷外型分類（full/slab/stairs/trapdoor/fence/...）。"""
    n = name.split(':')[-1]
    if PLANTS.match(n):
        return 'plant'
    if n in ('frame', 'glow_frame', 'ladder', 'vine', 'glow_lichen', 'scaffolding', 'bell', 'flower_pot',
             'decorated_pot', 'cauldron', 'hopper', 'anvil', 'chipped_anvil', 'damaged_anvil', 'lectern', 'brewing_stand',
             'snow_layer', 'waterlily', 'pink_petals', 'wildflowers', 'leaf_litter', 'moss_carpet',
             'pale_moss_carpet', 'sea_pickle', 'amethyst_cluster', 'pointed_dripstone', 'grindstone', 'chest',
             'trapped_chest', 'ender_chest', 'campfire', 'soul_campfire', 'enchanting_table', 'stonecutter_block',
             'daylight_detector', 'daylight_detector_inverted', 'composter', 'conduit', 'dragon_egg', 'rail', 'golden_rail',
             'detector_rail', 'activator_rail', 'redstone_wire', 'lever', 'tripwire_hook', 'water', 'lava',
             'flowing_water', 'flowing_lava', 'grass_path', 'farmland', 'cake', 'turtle_egg', 'sniffer_egg',
             'dried_ghast', 'heavy_core', 'azalea', 'flowering_azalea', 'big_dripleaf', 'spore_blossom',
             'chorus_plant', 'chorus_flower', 'bamboo', 'cactus', 'cocoa', 'sculk_vein', 'sculk_sensor',
             'calibrated_sculk_sensor', 'sculk_shrieker', 'unpowered_repeater', 'powered_repeater',
             'unpowered_comparator', 'powered_comparator', 'piston', 'sticky_piston', 'mob_spawner',
             'trial_spawner', 'vault', 'beacon', 'end_portal_frame', 'copper_golem_statue'):
        return 'special'
    for suf, shape in SHAPE_SUFFIX:
        if n.endswith(suf):
            return shape
    return 'full'


def _strip_comments(text):
    return '\n'.join(l for l in text.split('\n') if not l.strip().startswith('//'))


def _fetch(url):
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            return r.read()
    except Exception:
        return None


class TextureLibrary:
    """官方貼圖的查詢介面。face(block, 'north') 回傳 RGBA uint8 陣列（通常 16×16）。"""

    def __init__(self, cache=None, tag=DEFAULT_TAG):
        root = cache or os.environ.get('MC_TEXTURE_CACHE') or Path(tempfile.gettempdir()) / 'mc-bedrock-textures'
        self.cache = Path(root) / tag
        (self.cache / 'tex').mkdir(parents=True, exist_ok=True)
        self.tag = tag
        self.blocks = self._json('resource_pack/blocks.json')
        self.terrain = self._json('resource_pack/textures/terrain_texture.json')['texture_data']
        self._img, self._desc, self.missing = {}, {}, set()

    # ---------------------------------------------------------------- 下載
    def _json(self, path):
        f = self.cache / path.replace('/', '_')
        if not f.exists() or f.stat().st_size == 0:
            data = _fetch(RAW.format(tag=self.tag, path=path))
            if data is None:
                raise SystemExit(f'無法下載 {path}（需要能連到 raw.githubusercontent.com，或先把檔案放進 {self.cache}）')
            f.write_bytes(data)
        return json.loads(_strip_comments(f.read_text(encoding='utf-8')))

    def _file(self, path):
        base = self.cache / 'tex' / path.replace('/', '_')
        for ext in ('.png', '.tga'):
            p = Path(str(base) + ext)
            if p.exists() and p.stat().st_size > 0:
                return p
        for ext in ('.png', '.tga'):
            data = _fetch(RAW.format(tag=self.tag, path=f'resource_pack/{path}{ext}'))
            if data:
                p = Path(str(base) + ext)
                p.write_bytes(data)
                return p
        return None

    def prefetch(self, names=None):
        """一次平行下載一批方塊（預設全部）的貼圖，之後查詢就不用再連線。"""
        paths = set()
        for n in (names or self.block_names()):
            for key in set(self.keys_for(n).values()):
                p = self._path(key, n)
                if p:
                    paths.add(p)
        todo = [p for p in paths if not any(Path(str(self.cache / 'tex' / p.replace('/', '_')) + e).exists()
                                            for e in ('.png', '.tga'))]
        if todo:
            print(f'下載 {len(todo)} 張貼圖到 {self.cache} …', file=sys.stderr)
            with cf.ThreadPoolExecutor(24) as ex:
                list(ex.map(self._file, todo))

    # ---------------------------------------------------------------- 解析
    def block_names(self):
        return sorted(k for k in self.blocks if k != 'format_version' and isinstance(self.blocks[k], dict)
                      and 'textures' in self.blocks[k])

    def _entry(self, block):
        n = block.split(':')[-1]
        return self.blocks.get(n) or self.blocks.get(ALIASES.get(n, ''))

    def keys_for(self, block):
        """方塊六個面各自的貼圖 key。"""
        ent = self._entry(block)
        if not ent or 'textures' not in ent:
            return {}
        t = ent['textures']
        if isinstance(t, str):
            return {f: t for f in FACES}
        side = t.get('side')
        out = {}
        for f in FACES:
            k = t.get(f, side if f not in ('up', 'down') else None)
            if k is None:
                k = side or t.get('up') or next(iter(t.values()))
            out[f] = k
        return out

    def _path(self, key, block):
        ent = self.terrain.get(key)
        if ent is None:
            return None
        tx = ent['textures']
        if isinstance(tx, list):
            toks = block.split(':')[-1].split('_')
            def score(e):
                b = os.path.basename(e if isinstance(e, str) else e.get('path', ''))
                return sum(len(t) for t in toks if t in b) - (1 if b.endswith(('_opaque', '_carried')) else 0)
            tx = max(tx, key=score)
        if isinstance(tx, dict):
            if 'variations' in tx and 'path' not in tx:
                tx = tx['variations'][0]
            tx = tx.get('path')
        return tx

    def image(self, key, block='', variant=None):
        """貼圖 key → RGBA 陣列（動畫貼圖取第一格，草葉水套用染色）。找不到回傳 None。

        variant：貼圖是清單時直接指定第幾張（例如蠟燭 0=未點燃 1=點燃、雕紋書架 0=空 1=放滿）。
        """
        is_list = isinstance(self.terrain.get(key, {}).get('textures'), list)
        ck = (key, block if is_list else '', variant if is_list else None)
        if ck in self._img:
            return self._img[ck]
        path = self._path(key, block)
        if is_list and variant is not None:
            tx = self.terrain[key]['textures']
            e = tx[min(variant, len(tx) - 1)]
            path = e if isinstance(e, str) else e.get('path')
        f = self._file(path) if path else None
        if f is None:
            self._img[ck] = None
            return None
        a = np.asarray(Image.open(f).convert('RGBA')).copy()
        h, w = a.shape[:2]
        if h > w and h % w == 0:        # 動畫貼圖：取第一格
            a = a[:w]
        base = os.path.basename(path)
        if base == 'grass_side':        # alpha 是染色遮罩，不是透明度
            m = a[..., 3] > 127
            a[..., :3][m] = np.clip(a[..., :3][m].astype(float) * np.array(GRASS) / 255 * 1.35, 0, 255).astype(np.uint8)
            a[..., 3] = 255
        elif base in TINT:
            a[..., :3] = np.clip(a[..., :3].astype(float) * np.array(TINT[base]) / 255, 0, 255).astype(np.uint8)
        self._img[ck] = a
        return a

    def face(self, block, face):
        k = self.keys_for(block).get(face)
        img = self.image(k, block) if k else None
        if img is None:
            self.missing.add(block.split(':')[-1])
        return img

    # ---------------------------------------------------------------- 長相描述
    def describe(self, block, face='north'):
        """把一張貼圖轉成可比較的視覺屬性；找不到貼圖回傳 None。"""
        ck = (block, face)
        if ck in self._desc:
            return self._desc[ck]
        img = self.face(block, face)
        if img is None:
            self._desc[ck] = None
            return None
        a = img.astype(float) / 255
        al = a[..., 3]
        cover = float((al > 0.5).mean())
        w = al.sum()
        if w < 1e-6:
            self._desc[ck] = None
            return None
        rgb = (a[..., :3] * al[..., None]).sum((0, 1)) / w
        h, l, s = colorsys.rgb_to_hls(*rgb)
        lum = a[..., :3] @ np.array([0.299, 0.587, 0.114])
        m = al > 0.5
        contrast = float(lum[m].std()) if m.any() else 0.0
        # 色彩種類：把不透明像素量化後數有幾群明顯不同的顏色
        q = (a[..., :3][m] * 5).round().astype(int)
        uniq, cnt = np.unique(q, axis=0, return_counts=True)
        colours = int((cnt >= max(2, 0.04 * m.sum())).sum())
        gx = np.abs(np.diff(lum, axis=1)).mean()    # 左右相鄰差 → 直線條
        gy = np.abs(np.diff(lum, axis=0)).mean()    # 上下相鄰差 → 橫線條
        lines = 'none'
        if max(gx, gy) > 0.03:
            if gy > gx * 1.6:
                lines = 'h'
            elif gx > gy * 1.6:
                lines = 'v'
        full = np.concatenate([a[..., :3] * al[..., None], al[..., None]], axis=2)
        err = lambda b: float(np.abs(full - b).mean())
        tol = 0.03 + contrast * 0.25
        sym = []
        if err(full[:, ::-1]) < tol:
            sym.append('lr')
        if err(full[::-1]) < tol:
            sym.append('ud')
        if full.shape[0] == full.shape[1] and err(np.rot90(full)) < tol:
            sym.append('rot')
        # 外框：最外一圈與內部的亮度差
        ring = np.ones(lum.shape, bool)
        ring[1:-1, 1:-1] = False
        frame = bool(m[ring].mean() > 0.9 and abs(lum[ring & m].mean() - lum[~ring & m].mean()) > 0.08) if (m & ~ring).any() else False
        if s < 0.12 or (l < 0.08) or (l > 0.93):
            hue = 'neutral'
        else:
            d = h * 360
            hue = ('red' if d < 15 or d >= 345 else 'orange' if d < 40 else 'yellow' if d < 68 else 'green' if d < 160
                   else 'cyan' if d < 200 else 'blue' if d < 255 else 'purple' if d < 290 else 'pink')
            if hue in ('orange', 'red', 'yellow') and s < 0.5 and l < 0.55:
                hue = 'brown'
        out = {
            'rgb': tuple(int(round(v * 255)) for v in rgb), 'hue': hue,
            'light': 'dark' if l < 0.3 else 'light' if l > 0.62 else 'mid', 'lightness': round(l, 2),
            'holes': round(1 - cover, 2), 'contrast': round(contrast, 3),
            'pattern': 'flat' if contrast < 0.035 else 'fine' if contrast < 0.09 else 'bold',
            'colours': colours, 'lines': lines, 'sym': sym, 'frame': frame,
        }
        self._desc[ck] = out
        return out


# -------------------------------------------------------------------- 方向（貼圖在各面怎麼轉）
def oriented_faces(name, states):
    """回傳 {世界面: (取哪個面的貼圖, 順時針旋轉度數)}，處理原木軸向與帶釉陶瓦朝向。

    帶釉陶瓦的對照取自 Java 版模型（template_glazed_terracotta：north 90、south 270、
    west 0、east 180；facing south=0°、west=90°、north=180°、east=270°），並假設基岩版
    facing_direction 2/3/4/5 = 北/南/西/東 且外觀一致——這一點尚未在基岩版遊戲內實測。
    """
    n = name.split(':')[-1]
    out = {f: (f, 0) for f in FACES}
    axis = states.get('pillar_axis')
    if axis == 'x':
        out = {'east': ('up', 0), 'west': ('down', 0), 'up': ('north', 90), 'down': ('north', 90),
               'north': ('north', 90), 'south': ('north', 90)}
    elif axis == 'z':
        out = {'south': ('up', 0), 'north': ('down', 0), 'up': ('north', 0), 'down': ('north', 0),
               'east': ('north', 90), 'west': ('north', 90)}
    if n.endswith('glazed_terracotta'):
        turns = {3: 0, 4: 1, 2: 2, 5: 3}.get(int(states.get('facing_direction', 3)), 0)   # 模型繞 Y 順時針轉幾個 90°
        model = {'north': 90, 'south': 270, 'west': 0, 'east': 180}
        ring = ['north', 'east', 'south', 'west']            # 順時針（從上往下看）
        out = {}
        for i, wf in enumerate(ring):
            mf = ring[(i - turns) % 4]                         # 世界面 wf 顯示的是模型的 mf 面
            out[wf] = ('north', model[mf])
        out['up'] = ('up', 90 * turns)
        out['down'] = ('down', (-90 * turns) % 360)
    return out


def rotate_image(img, deg):
    """把貼圖順時針轉 deg 度（0/90/180/270）。"""
    return np.rot90(img, k=-(deg // 90) % 4)


# -------------------------------------------------------------------- 比對圖
def _font(size):
    for f in ('C:/Windows/Fonts/msjh.ttc', '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
              '/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc', '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',
              '/System/Library/Fonts/PingFang.ttc'):
        if Path(f).exists():
            return ImageFont.truetype(f, size)
    return ImageFont.load_default(size=size)


def _tile(img, scale):
    im = Image.fromarray(img, 'RGBA').resize((img.shape[1] * scale, img.shape[0] * scale), Image.NEAREST)
    bg = Image.new('RGBA', im.size, (255, 255, 255, 255))
    d = ImageDraw.Draw(bg)
    for y in range(0, im.size[1], scale):            # 棋盤底：透空處一眼可見
        for x in range(0, im.size[0], scale):
            if (x // scale + y // scale) % 2:
                d.rectangle([x, y, x + scale - 1, y + scale - 1], fill=(214, 214, 222, 255))
    bg.alpha_composite(im)
    return bg.convert('RGB')


def contact_sheet(lib, names, out, *, rotations=False, scale=6, columns=None):
    """把方塊貼圖排成比對圖。rotations=True 時改畫帶釉陶瓦四個朝向在牆面與地面的樣子與拼法。"""
    names = [n for n in names if lib.keys_for(n)]
    if not names:
        raise SystemExit('沒有可畫的方塊')
    font, small = _font(15), _font(12)
    cell = 16 * scale
    tiles = []
    if rotations:
        for n in names:
            row = []
            for fd, label in ((2, 'fd=2 北'), (3, 'fd=3 南'), (4, 'fd=4 西'), (5, 'fd=5 東')):
                of = oriented_faces(n, {'facing_direction': fd})
                wall = rotate_image(lib.face(n, of['south'][0]), of['south'][1])
                floor = rotate_image(lib.face(n, of['up'][0]), of['up'][1])
                row.append((label, wall, floor))
            tiles.append((n, row))
        W = 150 + 4 * (cell * 2 + 26) + 2 * (cell * 2 + 30) + 20
        H = 40 + len(tiles) * (cell + 46) + 30
        im = Image.new('RGB', (W, H), (245, 245, 248))
        d = ImageDraw.Draw(im)
        d.text((10, 8), '帶釉陶瓦朝向：每組左＝朝南牆面看到的樣子、右＝地面（上北）。最右兩塊是 2×2 拼法（牆面／地面）。', font=font, fill=(30, 30, 40))
        y = 40
        for n, row in tiles:
            d.text((10, y + cell // 2 - 8), n.replace('_glazed_terracotta', ''), font=font, fill=(30, 30, 40))
            x = 150
            for label, wall, floor in row:
                im.paste(_tile(wall, scale), (x, y))
                im.paste(_tile(floor, scale), (x + cell + 4, y))
                d.text((x, y + cell + 2), label, font=small, fill=(70, 70, 90))
                x += cell * 2 + 26
            # 2×2 拼花：牆面（南面）與地面各一組，朝向取 2,5 / 4,3（順時針一圈）
            for which in ('south', 'up'):
                half = max(1, scale // 2)
                order = [[2, 5], [4, 3]]
                for r in range(2):
                    for c in range(2):
                        of = oriented_faces(n, {'facing_direction': order[r][c]})
                        t = rotate_image(lib.face(n, of[which][0]), of[which][1])
                        im.paste(_tile(t, half), (x + c * 16 * half, y + r * 16 * half))
                d.text((x, y + cell + 2), '2×2 牆 [2,5/4,3]' if which == 'south' else '2×2 地', font=small, fill=(70, 70, 90))
                x += cell * 2 + 30
            y += cell + 46
        im.save(out)
        return out
    for n in names:
        keys = lib.keys_for(n)
        faces = []
        seen = []
        for f in ('north', 'up', 'south', 'east', 'down'):
            k = keys.get(f)
            if k in seen:
                continue
            seen.append(k)
            img = lib.image(k, n)
            if img is not None:
                faces.append((f, img))
        if faces:
            tiles.append((n, faces[:3]))
    per = max(len(f) for _, f in tiles)
    tw = per * (cell + 4) + 14
    th = cell + 58
    cols = columns or max(1, min(len(tiles), 1900 // tw))
    rows = -(-len(tiles) // cols)
    im = Image.new('RGB', (cols * tw + 10, rows * th + 34), (245, 245, 248))
    d = ImageDraw.Draw(im)
    d.text((10, 6), '貼圖比對（放大、棋盤格＝透空）；每格依序為 側面 / 頂面 / 其他不同的面；下方是長相屬性', font=font, fill=(30, 30, 40))
    for i, (n, faces) in enumerate(tiles):
        x0, y0 = 10 + (i % cols) * tw, 34 + (i // cols) * th
        for j, (f, img) in enumerate(faces):
            if img.shape[0] != 16 or img.shape[1] != 16:
                img = np.asarray(Image.fromarray(img, 'RGBA').resize((16, 16), Image.NEAREST))
            im.paste(_tile(img, scale), (x0 + j * (cell + 4), y0))
        ds = lib.describe(n) or {}
        d.text((x0, y0 + cell + 2), n[:int(tw / 7.4)], font=small, fill=(20, 20, 30))
        info = f"{ds.get('hue', '?')} {ds.get('light', '')} {ds.get('pattern', '')}" + (f" 透{ds['holes']}" if ds.get('holes', 0) > 0.02 else '')
        d.text((x0, y0 + cell + 18), info[:int(tw / 6.6)], font=small, fill=(100, 100, 120))
    im.save(out)
    return out


# -------------------------------------------------------------------- CLI
def _valid_names(lib, metadata):
    names = lib.block_names()
    if metadata:
        meta = json.loads(Path(metadata).read_text(encoding='utf8'))
        official = {v['name'].split(':')[-1] for v in meta['data_items']}
        inv = {v: k for k, v in ALIASES.items()}
        names = sorted({inv.get(n, n) for n in names if inv.get(n, n) in official})
    return names


def cmd_find(lib, a):
    names = _valid_names(lib, a.metadata)
    if a.keywords:
        names = [n for n in names if all(k.lower() in n for k in a.keywords)]
    if a.shape:
        names = [n for n in names if shape_of(n) in a.shape]
    lib.prefetch(names)
    rows = []
    for n in names:
        d = lib.describe(n, a.face)
        if d is None:
            continue
        if a.hue and d['hue'] not in a.hue:
            continue
        if a.light and d['light'] not in a.light:
            continue
        if a.pattern and d['pattern'] not in a.pattern:
            continue
        if a.lines and d['lines'] not in a.lines:
            continue
        if a.holes is not None and d['holes'] < a.holes:
            continue
        if a.solid and d['holes'] > 0.02:
            continue
        if a.sym and not all(s in d['sym'] for s in a.sym):
            continue
        if a.frame and not d['frame']:
            continue
        if a.near:
            dist = sum((x - y) ** 2 for x, y in zip(d['rgb'], a.near)) ** 0.5
            if dist > a.tolerance:
                continue
            d = dict(d, dist=round(dist))
        rows.append((n, d))
    if a.near:
        rows.sort(key=lambda r: r[1]['dist'])
    print(f"{'方塊':44s} {'外型':10s} {'色相':8s} {'明度':6s} {'花紋':5s} {'線條':4s} {'透空':5s} {'色數':3s} 對稱/框   平均色")
    for n, d in rows[:a.limit]:
        print(f"{n:44s} {shape_of(n):10s} {d['hue']:8s} {d['light']:6s} {d['pattern']:5s} {d['lines']:4s} "
              f"{d['holes']:<5} {d['colours']:<3} {'+'.join(d['sym']) or '-'}{' 框' if d['frame'] else ''}   "
              f"#{d['rgb'][0]:02x}{d['rgb'][1]:02x}{d['rgb'][2]:02x}")
    print(f'-- {len(rows)} 個符合' + (f'（只列前 {a.limit}）' if len(rows) > a.limit else ''))
    if a.sheet and rows:
        contact_sheet(lib, [n for n, _ in rows[:a.limit]], a.sheet)
        print('比對圖：', a.sheet)


def cmd_sheet(lib, a):
    names = _valid_names(lib, a.metadata)
    picked = []
    for q in a.queries:
        hit = [q] if (a.names and lib.keys_for(q)) else [n for n in names if q.lower() in n]
        picked += [n for n in hit if n not in picked]
    lib.prefetch(picked)
    contact_sheet(lib, picked[:a.limit], a.out, rotations=a.rotations, scale=a.scale)
    print(f'{len(picked[:a.limit])} 個方塊 → {a.out}')


def cmd_describe(lib, a):
    for n in a.names:
        keys = lib.keys_for(n)
        if not keys:
            print(n, '：blocks.json 沒有這個方塊')
            continue
        print(f'{n}（外型 {shape_of(n)}）')
        shown = set()
        for f in ('north', 'up', 'down', 'south', 'east', 'west'):
            if keys[f] in shown:
                continue
            shown.add(keys[f])
            print(f'  {f:6s} {keys[f]:34s} {lib.describe(n, f)}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--cache', help='貼圖快取資料夾')
    ap.add_argument('--tag', default=DEFAULT_TAG, help='bedrock-samples 的 tag')
    ap.add_argument('--metadata', help='mojang-blocks.json；給了就只列官方方塊表內的方塊')
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('find', help='依長相找方塊')
    s.add_argument('keywords', nargs='*')
    s.add_argument('--face', default='north', choices=FACES, help='看哪一面（預設側面）')
    s.add_argument('--hue', nargs='+', choices=['red', 'orange', 'yellow', 'green', 'cyan', 'blue', 'purple', 'pink', 'brown', 'neutral'])
    s.add_argument('--light', nargs='+', choices=['dark', 'mid', 'light'])
    s.add_argument('--pattern', nargs='+', choices=['flat', 'fine', 'bold'], help='花紋強度')
    s.add_argument('--lines', nargs='+', choices=['h', 'v', 'none'], help='線條方向：h 橫紋、v 直紋')
    s.add_argument('--holes', type=float, help='透空比例至少多少（0–1）')
    s.add_argument('--solid', action='store_true', help='只要完全不透空的')
    s.add_argument('--sym', nargs='+', choices=['lr', 'ud', 'rot'], help='要求的對稱性')
    s.add_argument('--frame', action='store_true', help='貼圖有外框')
    s.add_argument('--shape', nargs='+', help='外型分類：full slab stairs trapdoor fence fence_gate wall door pane …')
    s.add_argument('--near', type=lambda v: tuple(int(v.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)), help='接近某個顏色，例如 #c8a040')
    s.add_argument('--tolerance', type=float, default=45)
    s.add_argument('--limit', type=int, default=60)
    s.add_argument('--sheet', help='同時輸出比對圖 PNG')
    s = sub.add_parser('sheet', help='輸出貼圖比對圖')
    s.add_argument('queries', nargs='+', help='關鍵字（或配合 --names 給完整方塊名）')
    s.add_argument('--out', required=True)
    s.add_argument('--names', action='store_true', help='queries 是完整方塊名，不做關鍵字比對')
    s.add_argument('--rotations', action='store_true', help='畫帶釉陶瓦四個朝向與 2×2 拼法')
    s.add_argument('--scale', type=int, default=6)
    s.add_argument('--limit', type=int, default=80)
    s = sub.add_parser('describe', help='列出單一方塊各面的貼圖與屬性')
    s.add_argument('names', nargs='+')
    sub.add_parser('fetch', help='預先下載全部方塊貼圖')
    a = ap.parse_args()
    lib = TextureLibrary(a.cache, a.tag)
    if a.cmd == 'find':
        cmd_find(lib, a)
    elif a.cmd == 'sheet':
        cmd_sheet(lib, a)
    elif a.cmd == 'describe':
        cmd_describe(lib, a)
    else:
        lib.prefetch()
        print('完成，快取在', lib.cache)


if __name__ == '__main__':
    main()
