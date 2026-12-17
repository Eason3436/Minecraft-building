"""快速正投影預覽（側視／俯視／橫剖面），用貼圖平均色＋簡單明暗，幾秒內出圖，用來檢查線型與量體。

細節的好壞仍要用 closeup_render 的玩家視角看；這裡只看輪廓。
"""
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / '.claude/skills/minecraft-bedrock-structure/scripts'))
os.environ.setdefault('MC_TEXTURE_CACHE', str(ROOT / 'work' / '_mc_cache'))
from block_textures import TextureLibrary, shape_of  # noqa: E402

_lib = None
_cache = {}


def lib():
    global _lib
    if _lib is None:
        _lib = TextureLibrary()
    return _lib


def colour(name, face):
    key = (name, face)
    if key not in _cache:
        try:
            img = lib().face(name, face).astype(float)
            a = img[..., 3] > 40
            c = img[..., :3][a].mean(0) if a.any() else np.array([200, 0, 200.0])
        except Exception:
            c = np.array([200, 0, 200.0])
        _cache[key] = c
    return _cache[key]


def palette_colours(M, face):
    out = np.zeros((len(M.palette) + 1, 3))
    for k, p in enumerate(M.palette):
        n = str(p['name'])[10:]
        out[k] = (0, 0, 0) if n == 'air' or n.startswith('light_block') else colour(n, face)
    return out


def _thin(M):
    """細小方塊（欄杆、鏈、桿）在正投影裡畫淡一點。"""
    t = np.zeros(len(M.palette) + 1, bool)
    for k, p in enumerate(M.palette):
        n = str(p['name'])[10:]
        t[k] = shape_of(n) in ('pane', 'fence', 'rod', 'chain', 'wall', 'plant') or n.endswith(('_bars', 'chain', '_rod', 'ladder'))
    return t


def side(M, scale=5, from_east=True, zr=None, yr=None, bg=(214, 228, 240)):
    """側視：從右舷（東）或左舷看；艦艏在右（從東看）或左。"""
    A = M.blocks
    Xn, Yn, Zn = A.shape
    solid = A > 0
    for k, p in enumerate(M.palette):
        if str(p['name'])[10:].startswith('light_block'):
            solid &= A != k
    order = np.arange(Xn - 1, -1, -1) if from_east else np.arange(Xn)
    S = solid[order]
    first = S.argmax(0)                     # [Y,Z]
    any_ = S.any(0)
    xs = order[first]
    idx = A[xs, np.arange(Yn)[:, None], np.arange(Zn)[None, :]]
    col = palette_colours(M, 'east' if from_east else 'west')[idx]
    depth = first / max(Xn - 1, 1)
    col = col * (1.0 - 0.45 * depth[..., None])
    col[~any_] = bg
    img = col[::-1]                         # y 往上
    if from_east:
        img = img[:, ::-1]                  # 從東看：北（艦艏）在右
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGB')
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST)


def top(M, scale=5, ymax=None, bg=(214, 228, 240)):
    """俯視：艦艏在右（與從東看的側視對齊），右舷在下。"""
    A = M.blocks if ymax is None else M.blocks[:, :ymax + 1, :]
    Xn, Yn, Zn = A.shape
    solid = A > 0
    for k, p in enumerate(M.palette):
        if str(p['name'])[10:].startswith('light_block'):
            solid &= A != k
    S = solid[:, ::-1, :]
    first = S.argmax(1)                     # [X,Z]
    any_ = S.any(1)
    ys = Yn - 1 - first
    idx = A[np.arange(Xn)[:, None], ys, np.arange(Zn)[None, :]]
    col = palette_colours(M, 'up')[idx]
    col = col * (0.55 + 0.45 * (ys / max(Yn - 1, 1)))[..., None]
    col[~any_] = bg
    img = col[:, ::-1]                      # 艦艏在右；列＝x（東在下）
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGB')
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST)


def section(M, z, scale=8, bg=(214, 228, 240)):
    """z 處的橫剖面（從艦尾往艦艏看：右舷在右）。"""
    A = M.blocks[:, :, z]
    col = palette_colours(M, 'south')[A]
    col[A <= 0] = bg
    img = np.transpose(col, (1, 0, 2))[::-1]
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGB')
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST)


def sheet(M, out, scale=5, sections=(), ymax=None, title=None):
    s, t = side(M, scale), top(M, scale, ymax)
    secs = [section(M, z, scale) for z in sections]
    w = max(s.width, t.width, sum(i.width + 8 for i in secs))
    h = s.height + t.height + (max(i.height for i in secs) + 30 if secs else 0) + 40
    im = Image.new('RGB', (w + 20, h + 20), (245, 247, 250))
    d = ImageDraw.Draw(im)
    y = 10
    if title:
        d.text((10, y), title, fill=(20, 30, 40))
    y += 16
    im.paste(s, (10, y)); y += s.height + 8
    im.paste(t, (10, y)); y += t.height + 8
    x = 10
    for z, i in zip(sections, secs):
        d.text((x, y), f'z={z}', fill=(20, 30, 40))
        im.paste(i, (x, y + 14)); x += i.width + 8
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    im.save(out)
    return im
