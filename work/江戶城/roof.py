"""高度場屋頂：寄棟／入母屋／切妻＋千鳥破風。

每一格存「屋面高度」（半格為單位，h2）。h2 偶數放下半磚、奇數放樓梯（高側朝更高的鄰格）；
局部最高（屋脊）放整塊＋屋脊蓋。屋面下方在「牆內範圍」填實（看起來是屋頂厚度，也擋光）；
出挑範圍只放一層殼。多個構件（主屋頂、千鳥破風、入母屋的妻）各自算高度，取最大值合成。

斜率輪廓：簷口附近 2:1（每格升半格），往上轉 1:1——江戶城郭屋頂「下緩上陡」的反り。
"""
import numpy as np

from core import *

TILE = [('deepslate_tile', 8), ('cobbled_deepslate', 1.2), ('polished_deepslate', 1.0)]
MOSS = [('mossy_cobblestone', 3), ('cobbled_deepslate', 1)]
COPPER = 'waxed_oxidized_cut_copper'
HIP_STYLE = {'v': 'tip'}        # 'copper' 全銅隅棟／'tip' 只有簷端一段銅、其餘黑色隆起脊／'dark' 全黑隆起脊


def hip_k(d):
    st = HIP_STYLE['v']
    if st == 'copper':
        return 1
    if st == 'tip':
        return np.where(d <= 2, 1, 3)
    return 3


def prof(d, flat=4):
    """離簷口 d 格的屋面高度（半格）。"""
    return np.where(d < flat, d, 2 * d - (flat - 1))


class Roof:
    def __init__(self, x0, z0, x1, z1, base, *, wall=None, hole=None, flat=4, tag=0, moss=0.08):
        """(x0,z0)-(x1,z1)：屋頂外緣（含出挑）。base：簷口那一層的 y。
        wall：(x0,z0,x1,z1) 牆內範圍（填實）；hole：上一層牆內，不蓋屋頂。"""
        self.x0, self.z0, self.x1, self.z1, self.base = x0, z0, x1, z1, base
        self.flat, self.tag, self.moss = flat, tag, moss
        nx, nz = x1 - x0 + 1, z1 - z0 + 1
        self.h = np.full((nx, nz), -1, int)      # 屋面高度（半格）
        self.f = np.full((nx, nz), -1, int)      # 填實到的高度（半格）
        self.k = np.zeros((nx, nz), int)         # 0 瓦、1 銅（隅棟、破風邊）、2 妻面（不放屋面，只填）
        self.face = {}                           # (x,z) → 妻面材質覆寫
        xs, zs = np.meshgrid(np.arange(x0, x1 + 1), np.arange(z0, z1 + 1), indexing='ij')
        self.xs, self.zs = xs, zs
        self.wall = wall
        self.kind = 'hip'
        self.inwall = np.zeros((nx, nz), bool)
        if wall:
            wx0, wz0, wx1, wz1 = wall
            self.inwall = (xs >= wx0) & (xs <= wx1) & (zs >= wz0) & (zs <= wz1)
        self.hole = np.zeros((nx, nz), bool)
        if hole:
            hx0, hz0, hx1, hz1 = hole
            self.hole = (xs >= hx0) & (xs <= hx1) & (zs >= hz0) & (zs <= hz1)

    # ------------------------------------------------------------ 構件
    def _merge(self, h, f, k, mask):
        better = mask & (h > self.h)
        self.h[better] = h[better]
        self.k[better] = k[better] if isinstance(k, np.ndarray) else k
        ff = np.where(mask, f, -1)
        self.f = np.maximum(self.f, np.where(better | (mask & (h >= self.h)), ff, -1))

    def hip(self, copper_hips=True):
        """寄棟（四坡）。"""
        dx = np.minimum(self.xs - self.x0, self.x1 - self.xs)
        dz = np.minimum(self.zs - self.z0, self.z1 - self.zs)
        d = np.minimum(dx, dz)
        h = prof(d, self.flat)
        k = np.where((dx == dz) & copper_hips & (d >= 1), hip_k(d), 0)
        f = np.where(self.inwall, h, -1)
        self._merge(h, f, k, np.ones_like(h, bool))
        return self

    def irimoya(self, gable_in, axis='x', copper_hips=True):
        """入母屋：下段四坡、上段切妻。axis＝屋脊方向；gable_in＝妻面離端部簷口幾格。"""
        dx = np.minimum(self.xs - self.x0, self.x1 - self.xs)
        dz = np.minimum(self.zs - self.z0, self.z1 - self.zs)
        along, across = (dx, dz) if axis == 'x' else (dz, dx)
        G = gable_in
        hip = prof(np.minimum(along, across), self.flat)
        gab = prof(across, self.flat)
        h = np.where(along >= G - 1, np.maximum(gab, hip), hip)
        k = np.where((along == across) & (along < G - 1) & copper_hips & (along >= 1), hip_k(along), 0)
        k = np.where((along == G - 1) & (gab > hip), 1, k)          # 破風板（妻的屋面邊）用銅
        # 填實：妻面（along==G）以內填到屋面；破風板那一排只填到四坡的高度（往外出挑一格）
        f = np.where(self.inwall, np.where(along >= G, h, hip), -1)
        self._merge(h, f, k, np.ones_like(h, bool))
        self.gable_plane = (G, axis)
        amax = int(across.max())
        for i, j in zip(*np.nonzero((along == G) & self.inwall & (gab > hip))):
            self.face[(int(self.xs[i, j]), int(self.zs[i, j]))] = amax - int(across[i, j])
        return self

    def gable(self, axis='x'):
        """切妻（兩坡）：屋脊沿 axis。兩端的妻面是牆內範圍的端面。"""
        dx = np.minimum(self.xs - self.x0, self.x1 - self.xs)
        dz = np.minimum(self.zs - self.z0, self.z1 - self.zs)
        across = dz if axis == 'x' else dx
        along = dx if axis == 'x' else dz
        h = prof(across, self.flat)
        k = np.where(along == 0, 1, 0) * 0
        self.kind = 'gable'
        f = np.where(self.inwall, h, -1)
        self._merge(h, f, k, np.ones_like(h, bool))
        return self

    def chidori(self, side, c, half, lift=1, depth=None):
        """千鳥破風：在 side 面（'n','s','e','w'）中心 c、半寬 half 的三角破風。
        破風的屋脊垂直於牆面，前緣在主屋頂簷口往內 1 格；lift＝破風簷口比主簷口高幾個半格。"""
        if side in 'ns':
            t = self.xs - c                                   # 沿牆
            front = self.z1 if side == 's' else self.z0
            inward = (front - self.zs) if side == 's' else (self.zs - front)
        else:
            t = self.zs - c
            front = self.x1 if side == 'e' else self.x0
            inward = (front - self.xs) if side == 'e' else (self.xs - front)
        across = half - np.abs(t)
        span = (self.z1 - self.z0) if side in 'ns' else (self.x1 - self.x0)
        depth = depth or span // 2 + 1                   # 只到屋頂中線：不要從對面穿出來蓋住這一面的妻
        m = (across >= 0) & (inward >= 1) & (inward <= depth)
        h = prof(across, self.flat) + lift
        k = np.where(across == 0, 1, 0)                       # 破風板（兩側邊緣）用銅
        k = np.where((inward == 1), 1, k) * (across == 0) + np.where(across == 0, 1, 0) * 0
        k = np.where((across == 0) | (inward == 1), 1, 0)       # 破風板：外框一排銅綠
        f = np.where(m & (inward >= 2), h, -1)                # 前緣一排出挑，後面填實（妻面）
        mm = m & (h > self.h)
        self._merge(np.where(m, h, -1), f, k, m)
        for i, j in zip(*np.nonzero(mm & (inward == 2))):
            self.face[(int(self.xs[i, j]), int(self.zs[i, j]))] = int(abs(t[i, j]))
        return self

    # ------------------------------------------------------------ 放方塊
    def build(self, fill='dark_oak_planks', face='dark_oak_planks', ridge_cap=True, copper=COPPER, tile=None,
              eave_white=True):
        tile = tile or TILE
        h = np.where(self.hole, -1, self.h)
        f = np.where(self.hole, -1, self.f)
        nx, nz = h.shape
        y0 = self.base
        hp = np.pad(h, 1, constant_values=-9)
        for i in range(nx):
            for j in range(nz):
                v = h[i, j]
                if v < 0:
                    continue
                x, z = int(self.xs[i, j]), int(self.zs[i, j])
                L = y0 + v // 2
                nb = {'w': hp[i, j + 1], 'e': hp[i + 2, j + 1], 'n': hp[i + 1, j], 's': hp[i + 1, j + 2]}
                up = max(nb, key=lambda d: nb[d])
                cop = self.k[i, j] == 1
                if self.k[i, j] == 3:                                  # 黑色隆起的隅棟
                    put(x, L, z, B('polished_blackstone_bricks') if v % 2 else stair('polished_blackstone_brick', up))
                    if v % 2 == 0:
                        put(x, L, z, B('polished_blackstone_bricks'))
                    fv = f[i, j]
                    if fv >= 0:
                        for y in range(y0, L):
                            put(x, y, z, B(fill))
                    continue
                if cop:
                    mat = copper
                elif hrand(x // 3, z // 3, self.tag, 7) < self.moss:
                    mat = pick(MOSS, x, z, L)
                else:
                    mat = pick(tile, x, z, L, self.tag)
                # 填實
                fv = f[i, j]
                if fv >= 0:
                    top = min(y0 + fv // 2 - (0 if fv % 2 else 1), L - 1)
                    if (x, z) in self.face:
                        self._face_column(x, z, y0, top, self.face[(x, z)], face)
                    else:
                        fb = B(fill)
                        for y in range(y0, top + 1):
                            put(x, y, z, fb)
                if nb[up] <= v:                                        # 屋脊（局部最高）
                    if v % 2:
                        put(x, L, z, B(copper if cop else 'deepslate_tiles'))
                        if ridge_cap:
                            put(x, L + 1, z, slab(copper if cop else 'deepslate_tile'))
                    else:
                        put(x, L, z, slab(copper if cop else 'deepslate_tile'))
                    continue
                if v % 2:
                    put(x, L, z, stair(mat, up))
                else:
                    put(x, L, z, slab(mat))
        if self.kind != 'gable':
            self._eave_details()
        return self

    def _face_column(self, x, z, y0, top, t, face):
        """破風（妻）面：木連格子（直條）、底邊白色破風腰、頂點金色懸魚。"""
        st = VAR.get('hafu', 'lattice')
        for y in range(y0, top + 1):
            if st == 'plain':
                b = B(face)
            elif y == y0:
                b = B('smooth_quartz')
            elif t % 2 == 0:
                b = log('stripped_spruce_log', 'y')
            else:
                b = B('dark_oak_planks')
            put(x, y, z, b)
        if st == 'lattice' and t == 0 and top - y0 >= 2:
            put(x, top, z, B('gold_block'))
            put(x, top - 1, z, B('raw_gold_block') if top - y0 >= 4 else B('gold_block'))

    def _eave_details(self):
        """簷下：白色軒裏＋最外一排椽頭（黑白交錯）；四角翹起（銅綠鬼瓦）。"""
        y = self.base - 1
        dx = np.minimum(self.xs - self.x0, self.x1 - self.xs)
        dz = np.minimum(self.zs - self.z0, self.z1 - self.zs)
        d = np.minimum(dx, dz)
        nx, nz = d.shape
        if VAR.get('eave') == 'rafter':
            for i in range(nx):
                for j in range(nz):
                    if self.inwall[i, j] or self.hole[i, j] or self.h[i, j] < 0 or d[i, j] > 1:
                        continue
                    x, z = int(self.xs[i, j]), int(self.zs[i, j])
                    if get(x, y, z) != 0:
                        continue
                    if d[i, j] == 0:
                        along = x if dz[i, j] == 0 else z
                        b = slab('dark_oak', top=True) if along % 2 else slab('smooth_quartz', top=True)
                    else:
                        b = slab('smooth_quartz', top=True)
                    put(x, y, z, b)
        if VAR.get('corner') == 'up':
            yb = self.base
            for cx, cz, ox, oz in ((self.x0, self.z0, 'w', 'n'), (self.x1, self.z0, 'e', 'n'),
                                   (self.x0, self.z1, 'w', 's'), (self.x1, self.z1, 'e', 's')):
                put(cx, yb, cz, B('deepslate_tiles'))
                put(cx, yb + 1, cz, stair(COPPER, ox))
                # 角旁兩格：樓梯高側朝角，簷線往角落翹
                sx = 1 if ox == 'w' else -1
                sz = 1 if oz == 'n' else -1
                put(cx + sx, yb, cz, stair('deepslate_tile', ox))
                put(cx, yb, cz + sz, stair('deepslate_tile', oz))


def eave_band(x0, z0, x1, z1, y, mat='smooth_quartz_slab'):
    """軒裏白線：牆外一圈、簷下一格的上半磚（從下往上看是白色的軒裏）。"""
    b = B(mat, **{'minecraft:vertical_half': 'top'})
    for x in range(x0 - 1, x1 + 2):
        for z in (z0 - 1, z1 + 1):
            put(x, y, z, b, keep=True)
    for z in range(z0, z1 + 1):
        for x in (x0 - 1, x1 + 1):
            put(x, y, z, b, keep=True)
