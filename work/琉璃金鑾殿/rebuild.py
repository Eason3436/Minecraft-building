"""琉璃金鑾殿 v2／v3：載入原結構，只重做「簷下細節帶」、匾額與（v3）月台陳設，量體、屋頂、室內不動。

    python rebuild.py                 → out/jinluan_hall.mcstructure
    python rebuild.py --variant 名稱  → 換一組參數（試片用，見 VARIANTS）

細節全部寫成沿牆座標（Frame：a 沿牆、h 高度、o 向外），四個立面與上下兩層簷共用同一段程式，
差異只靠參數（開間寬度、層別），不是複製貼上。設計取捨的來龍去脈在 build_plan.md。

來源 src/ 是 1.1 版行為包的解壓內容（work/ 不進版控；需要時從 git 歷史的
structures/琉璃金鑾殿/琉璃金鑾殿.mcpack 1.1.1 版解壓到 src/）。方塊表是 work/mojang-blocks.json（1.26.60）。
第三輪（形狀與狀態的語彙）：corner_r3.py 翼角試片、terrace_r3.py 月台陳設試片，定案由這裡匯入套用。
schemes.py＋swatch.py 是第一輪試片（A/B/C/D），views.py／final_shots.py 出近景圖，package.py 打包。
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SK = HERE.parents[1] / '.claude/skills/minecraft-bedrock-structure/scripts'
sys.path.insert(0, str(SK))
from structure_builder import StructureBuilder, Frame
from corner_r3 import corner_extra
from terrace_r3 import install as install_terrace

SRC = HERE / 'src/structures/liuli_261201/jinluan_hall.mcstructure'
META = HERE.parent / 'mojang-blocks.json'
OUT = HERE / 'out/jinluan_hall.mcstructure'

# 柱位（沿牆座標）。南北面以 x=31 對稱、東西面以 z=24 對稱，所以北面／東面用反向的 Frame 仍是同一組數字。
FRONT, SIDE = [12, 16, 20, 24, 28, 34, 38, 42, 46, 50], [13, 17, 22, 26, 31, 35]
UFRONT, USIDE = [16, 20, 24, 28, 34, 38, 42, 46], [17, 22, 26, 31]
STAIR_DIR = ['east', 'west', 'south', 'north']

GREEN, BLUE = 'waxed_oxidized_cut_copper', 'blue_concrete'

VARIANTS = {
    # 定案
    'final': dict(queti='hang', upper_eye='lantern', plaque='flat'),
    # 試片：雀替三種、上簷拱眼兩種、匾額兩種
    'q_stair': dict(queti='stair', upper_eye='cloud', plaque='tilt'),
    'q_overlay': dict(queti='overlay', upper_eye='lantern', plaque='lattice'),
}


def roles(cols):
    """沿牆每一格的角色：C 柱頭、B 柱間斗拱、g 拱眼。回傳 {a: (role, bay, i, w)}。

    開間寬 3 放一攢、寬 5 放兩攢、寬 4 放一攢雙倍寬的（側面因此和正面節奏不同）。
    """
    out = {}
    for bi, (c0, c1) in enumerate(zip(cols[:-1], cols[1:])):
        out[c0] = ('C', bi, 0, 0)
        w = c1 - c0 - 1
        pat = {3: 'gBg', 4: 'gBBg', 5: 'gBgBg'}[w]
        for i in range(w):
            out[c0 + 1 + i] = (pat[i], bi, i, w)
    out[cols[-1]] = ('C', len(cols) - 1, 0, 0)
    return out


class Detail:
    def __init__(self, M, F, opt, tier):
        self.M, self.F, self.opt, self.tier = M, F, opt, tier
        self.b = M.block
        self.air = M.block('air')

    # ---- 小工具
    def td(self, name, on='in'):
        return self.b(name, open_bit=True, direction=self.F.trapdoor(on))

    def st(self, colour, high='in'):
        return self.b(colour + '_stairs', upside_down_bit=True, weirdo_direction=self.F.stairs(high))

    def glazed(self, colour, toward):
        return self.b(colour + '_glazed_terracotta', facing_direction=self.F.facing_direction(toward))

    def top_slab(self, name='warped_slab'):
        return self.b(name, **{'minecraft:vertical_half': 'top'})

    def soft(self, a, h, o, block):
        """只在空格放（疊在前面的薄片不可以吃掉既有構件，例如匾額）。"""
        if self.F.get(a, h, o) == self.air:
            self.F.put(a, h, o, block)

    # ---- 額枋：箍頭／找頭／枋心，相鄰兩間青綠互換
    def beam(self, a, bay, i, w):
        F, b = self.F, self.b
        ends = i in (0, w - 1)
        centre = i in (w // 2, (w - 1) // 2)
        left_half = i < w / 2
        swap = bay % 2 == 1
        if ends:        # 箍頭：實色底＋貼在前面的鏤空板，上下兩層底色與格紋對調
            top = ('lapis_block', 'bamboo_trapdoor')
            bot = ('raw_gold_block', 'waxed_oxidized_copper_trapdoor')
            if swap:
                top, bot = bot, top
            F.put(a, 14, 0, b(top[0])); self.soft(a, 14, 1, self.td(top[1]))
            F.put(a, 13, 0, b(bot[0])); self.soft(a, 13, 1, self.td(bot[1]))
        elif centre:    # 枋心：紅框圓孔後面藏發光方塊（寶珠），下層卷草
            F.put(a, 14, 0, b('shroomlight')); self.soft(a, 14, 1, self.td('mangrove_trapdoor'))
            g = 'blue' if swap else 'lime'
            F.put(a, 13, 0, self.glazed(g, 'out' if w % 2 else ('right' if left_half else 'left')))
        else:           # 找頭（只有五格寬的明間有）：兩色釉陶以枋心為軸鏡射
            d = 'right' if left_half else 'left'
            g1, g2 = ('blue', 'lime') if swap else ('lime', 'blue')
            F.put(a, 14, 0, self.glazed(g1, d))
            F.put(a, 13, 0, self.glazed(g2, d))

    # ---- 雀替（只有下簷有，上簷柱間是窗）
    def queti(self, a, i, w):
        F, kind = self.F, self.opt['queti']
        toward = 'left' if i == 0 else 'right'
        if kind in ('stair', 'overlay'):
            F.put(a, 12, 0, self.st(GREEN, toward))
            if kind == 'overlay':
                self.soft(a, 12, 1, self.td('bamboo_trapdoor'))
        elif kind == 'hang':     # 倒掛楣子：綠樓梯托在柱邊，外側貼一片銅綠鏤空板
            F.put(a, 12, 0, self.st(GREEN, toward))
            self.soft(a, 12, 1, self.td('waxed_oxidized_copper_trapdoor'))

    # ---- 斗拱：兩層出跳，上下層青綠互換；柱頭科與平身科顏色對調（左右因此對稱）
    def bracket(self, a, kind):
        F, b = self.F, self.b
        lo, hi = (GREEN, BLUE) if kind == 'C' else (BLUE, GREEN)
        F.put(a, 15, 1, self.st(lo))
        F.put(a, 16, 0, b('waxed_oxidized_chiseled_copper' if hi == GREEN else 'lapis_block'))
        F.put(a, 16, 1, b(hi))
        F.put(a, 16, 2, self.st(hi))
        if kind == 'C':          # 只有柱頭科墊一片金色升板，平身科留白，金格不濫用
            F.put(a, 15, 2, b('bamboo_trapdoor', upside_down_bit=True))

    # ---- 拱眼（兩攢斗拱之間）
    def eye(self, a, i, w):
        F, b = self.F, self.b
        F.put(a, 16, 2, self.top_slab())
        if self.tier == 'upper' and self.opt['upper_eye'] == 'lantern':
            F.put(a, 16, 0, b('shroomlight'))                 # 上簷遠看：整條簷下做成一圈金格燈帶
            F.put(a, 16, 1, self.td('bamboo_trapdoor'))
        else:
            F.put(a, 16, 0, self.glazed('red', 'left' if i < w / 2 else 'right'))
            F.put(a, 16, 1, b('light_block_9'))               # 看不見的補光，夜裡把斗拱底面打亮

    def run(self, cols):
        F, b = self.F, self.b
        R = roles(cols)
        for a in range(cols[0], cols[-1] + 1):
            role, bay, i, w = R[a]
            for h in (15, 16):
                for o in (1, 2, 3):
                    F.put(a, h, o, self.air)
            if role != 'C':
                self.beam(a, bay, i, w)
                if self.tier == 'lower' and F.get(a, 11, 0) == self.air:   # 只有開敞的柱間（正面檐廊）才有雀替
                    F.put(a, 12, 0, self.air)                 # 舊雀替與吊燈
                    if i in (0, w - 1):
                        self.queti(a, i, w)
            F.put(a, 15, 0, b('dark_prismarine'))             # 平板枋
            F.put(a, 16, 3, self.top_slab())                  # 挑檐枋，一條連續的線收住斗拱
            if role == 'g':
                self.eye(a, i, w)
            else:
                self.bracket(a, role)


def corner(M, cx, cz, sx, sz, y):
    """角科：兩面的出跳在轉角相遇。o=2、o=3 兩圈繞過轉角，45° 線上放金色角梁。y 是斗拱下層的高度。"""
    b = M.block
    zin = 'north' if sz > 0 else 'south'          # 朝屋內（z 方向）
    xin = 'east' if sx < 0 else 'west'
    st = lambda c, d: b(c + '_stairs', upside_down_bit=True, weirdo_direction=STAIR_DIR.index(d))
    slab = b('warped_slab', **{'minecraft:vertical_half': 'top'})
    P = lambda dx, dz, yy, blk: M.put(cx + sx * dx, yy, cz + sz * dz, blk)
    P(1, 1, y, st(GREEN, zin))                    # 下層：兩面的綠樓梯在這裡自動接成外轉角
    P(1, 1, y + 1, b('gold_block'))               # 角梁根部
    P(1, 2, y + 1, st(BLUE, zin))
    P(2, 1, y + 1, st(BLUE, xin))
    P(2, 2, y + 1, st(BLUE, zin))                 # 與 (2,1) 垂直相鄰 → 外轉角
    P(2, 2, y, b('bamboo_trapdoor', upside_down_bit=True))
    for dx, dz in ((1, 3), (2, 3), (3, 3), (3, 2), (3, 1)):
        P(dx, dz, y + 1, slab)


def plaque(M, opt):
    """上簷明間正中的匾額（x 29..33、y 23..26、牆前一格 z=32）。"""
    b = M.block
    F = Frame(M, (0, 0, 31), 'south')
    air = b('air')
    for a in range(29, 34):
        for h in range(23, 27):
            for o in (1, 2):
                F.put(a, h, o, air)
    kind = opt['plaque']
    if kind == 'flat':           # 原樣式換字心
        for a in range(29, 34):
            for h in range(23, 27):
                edge = a in (29, 33) or h in (23, 26)
                F.put(a, h, 1, b('gold_block') if edge else b('gilded_blackstone'))
        return
    td = lambda name, on='in': b(name, open_bit=True, direction=F.trapdoor(on))
    if kind == 'lattice':        # 青地金格邊框
        for a in range(29, 34):
            for h in range(23, 27):
                edge = a in (29, 33) or h in (23, 26)
                F.put(a, h, 1, b('lapis_block') if edge else b('gilded_blackstone'))
                if edge:
                    F.put(a, h, 2, td('bamboo_trapdoor'))
        return
    # tilt：直式斗匾，上寬下窄並前傾——上緣多出挑一格，字心是「黑地金字」的鍍金黑石
    for h in (24, 25):
        for a in (30, 31, 32):
            F.put(a, h, 1, b('gilded_blackstone'))
        F.put(29, h, 1, b('gold_block')); F.put(33, h, 1, b('gold_block'))
    for a in range(29, 34):
        F.put(a, 26, 1, b('gold_block'))
        F.put(a, 26, 2, b('waxed_cut_copper_stairs', upside_down_bit=True,
                          weirdo_direction=F.stairs('in')))
    for a in (30, 31, 32):
        F.put(a, 23, 1, b('raw_gold_block'))
        F.put(a, 23, 2, td('bamboo_trapdoor'))
    F.put(29, 23, 1, b('waxed_cut_copper_stairs', upside_down_bit=True, weirdo_direction=F.stairs('right')))
    F.put(33, 23, 1, b('waxed_cut_copper_stairs', upside_down_bit=True, weirdo_direction=F.stairs('left')))


def build(variant='final'):
    opt = VARIANTS[variant]
    M = StructureBuilder.load(SRC, META)
    before = (M.stats(), M.usage())
    for tier, y0, ring, fc, sc in (('lower', 0, (12, 50, 13, 35), FRONT, SIDE),
                                   ('upper', 12, (16, 46, 17, 31), UFRONT, USIDE)):
        x0, x1, z0, z1 = ring
        frames = [(Frame(M, (0, y0, z1), 'south'), fc), (Frame(M, (x0 + x1, y0, z0), 'north'), fc),
                  (Frame(M, (x0, y0, 0), 'west'), sc), (Frame(M, (x1, y0, z0 + z1), 'east'), sc)]
        for F, cols in frames:
            Detail(M, F, opt, tier).run(cols)
        for cx, sx in ((x0, -1), (x1, 1)):
            for cz, sz in ((z0, -1), (z1, 1)):
                corner(M, cx, cz, sx, sz, y0 + 15)
                if tier == 'lower':            # 第三輪：下簷四個翼角各吊一盞鏈燈（上簷太遠看不到，不做）
                    corner_extra(M, cx, cz, sx, sz, y0 + 15)
    plaque(M, opt)
    install_terrace(M)                         # 第三輪：月台陳設（燈柱、銅龜、銅鶴、日晷、嘉量）
    # 不呼叫 auto_connect()：動到的格子旁邊沒有需要重算的玻璃片／牆（check_connections 會驗證），
    # 整棟重算反而會改掉原結構既有的連接狀態。
    return M, before


def check_connections(M, src):
    """改動過的格子，其四鄰若有帶連接狀態的方塊（玻璃片、牆、柵欄），列出來人工確認。"""
    import numpy as np
    O = StructureBuilder.load(src, META)
    name = lambda S, k: str(S.palette[int(k)]['name'])[10:]
    key = lambda S, k: (name(S, k), tuple(sorted((a, str(b)) for a, b in S.palette[int(k)]['states'].items())))
    hits = []
    for x, y, z in np.argwhere(np.ones(M.size, bool)):
        if key(M, M.blocks[x, y, z]) == key(O, O.blocks[x, y, z]):
            continue
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, nz = x + dx, z + dz
            if 0 <= nx < M.size[0] and 0 <= nz < M.size[2]:
                nm = name(M, M.blocks[nx, y, nz])
                if any(t in nm for t in ('_pane', '_bars', '_wall', 'fence')):
                    was, now = name(O, O.blocks[x, y, z]), name(M, M.blocks[x, y, z])
                    hits.append(((int(nx), int(y), int(nz)), nm, was, now))
    return hits


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--variant', default='final', choices=list(VARIANTS))
    ap.add_argument('--out', default=str(OUT))
    args = ap.parse_args()
    M, before = build(args.variant)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    M.save(args.out)
    for h in check_connections(M, SRC):
        print('連接需確認', h)
    print('before', before[0], {k: before[1][k] for k in ('by_shape', 'distinct', 'nonfull_share')})
    u = M.usage()
    print('after ', M.stats(), {k: u[k] for k in ('by_shape', 'distinct', 'nonfull_share')})
    for name, reg in (('下簷簷下', (8, 12, 9, 54, 16, 39)), ('上簷簷下', (12, 25, 13, 50, 28, 35))):
        u = M.usage(reg)
        print(name, {k: u[k] for k in ('by_shape', 'distinct', 'nonfull_share')})
