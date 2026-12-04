"""第三輪：月台陳設試片。原本的燈柱、銅龜、銅鶴、日晷、嘉量都是整塊方塊疊起來的，
這一輪用「形狀與狀態」的語彙（block_lab.py 的 shapes / forms）各做幾個候選並排比較。

用法：python terrace_r3.py bench      → shots/r3_bench.png（每件陳設一列：現況＋候選；燈柱多一張夜景）
rebuild.py 會匯入 install() 把定案放到月台上。

每件陳設都是 1×1 的佔地，(x, y, z) 是它最底下那一格（月台地面上的第一格，y=7）；
inward 是朝中軸的 x 方向（西側 +1、東側 −1），龜首朝中軸，才不會伸進欄杆前的走道。
"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
SK = HERE.parents[1] / '.claude/skills/minecraft-bedrock-structure/scripts'
sys.path.insert(0, str(SK))
import numpy as np
from structure_builder import StructureBuilder
from block_textures import TextureLibrary, _font
from closeup_render import Scene, Camera, render, montage, _py

META = HERE.parent / 'mojang-blocks.json'
LIB = TextureLibrary(HERE.parent / '_mc_cache')
W = 'waxed_weathered_'

PIECES = {      # 名稱: (說明, {方案: 評語用的短標})
    'lamp': ('燈柱', {'0': '現況：牆柱＋雕紋銅＋銅半磚（不會亮）', '1': '牆柱上立一盞燈籠', '2': '燈籠改成吊掛，上面蓋銅半磚當燈頂',
                      '3': '雕紋銅上放四根點燃的蠟燭'}),
    'tortoise': ('銅龜', {'0': '現況：石座＋一片銅半磚', '1': '半磚當殼，旁邊一根橫放的避雷針當頸與頭', '2': '殼改用樓梯（後高前低）＋橫放避雷針'}),
    'crane': ('銅鶴', {'0': '現況：石座＋樓梯＋直立避雷針', '1': '加一段直立的鏈當腳，身體抬高', '2': '腳改用單根銅柵，身體改倒置樓梯'}),
    'dial': ('日晷', {'0': '現況：石柱＋雕紋銅＋竹半磚', '1': '石柱上放砂輪：圓盤＋軸就是晷面與晷針', '2': '砂輪直接放石座上（降到視線高度）',
                      '3': '石柱上放陽光感測器'}),
    'measure': ('嘉量', {'0': '現況：石柱＋石半磚＋避雷針', '1': '石座上放立式的鐘（兩根石柱＋橫梁＝小亭，金鐘＝量器），上蓋石半磚，拿掉浮空的避雷針',
                        '2': '同 1 但墊高一格'}),
}
CHOSEN = {'lamp': '2', 'tortoise': '1', 'crane': '1', 'dial': '1', 'measure': '1'}


def piece(M, x, y, z, kind, v, inward=1):
    """把一件陳設放到 (x,y,z)。y 那一格是它的底座。"""
    b = M.block
    P = lambda dy, blk, dx=0: M.put(x + dx * inward, y + dy, z, blk)
    toward = 5 if inward > 0 else 4                      # facing_direction：5 東、4 西
    high_out = 1 if inward > 0 else 0                    # 樓梯高的一側朝外（背對中軸）：weirdo 0=高側在東、1=西
    air = b('air')
    if kind == 'lamp':
        P(0, b('polished_blackstone_wall'))
        if v == '0':
            P(1, b('waxed_chiseled_copper')); P(2, b('waxed_cut_copper_slab'))
        elif v == '1':
            P(1, b('lantern')); P(2, air)
        elif v == '2':
            P(1, b('lantern', hanging=True)); P(2, b('waxed_cut_copper_slab'))
        elif v == '3':
            P(1, b('waxed_chiseled_copper')); P(2, b('candle', candles=3, lit=True))
    elif kind == 'tortoise':
        P(0, b('chiseled_quartz_block'))
        rod = b(W + 'lightning_rod', facing_direction=toward)
        if v == '0':
            P(1, b(W + 'cut_copper_slab'))
        elif v == '1':
            P(1, b(W + 'cut_copper_slab')); P(1, rod, dx=1)
        elif v == '2':
            P(1, b(W + 'cut_copper_stairs', weirdo_direction=high_out)); P(1, rod, dx=1)
    elif kind == 'crane':
        P(0, b('chiseled_quartz_block'))
        if v == '0':
            P(1, b(W + 'cut_copper_stairs', weirdo_direction=3)); P(2, b('lightning_rod', facing_direction=1)); P(3, air)
        elif v == '1':
            P(1, b(W + 'copper_chain', pillar_axis='y')); P(2, b(W + 'cut_copper_stairs', weirdo_direction=3))
            P(3, b(W + 'lightning_rod', facing_direction=1))
        elif v == '2':
            P(1, b(W + 'copper_bars')); P(2, b(W + 'cut_copper_stairs', weirdo_direction=3, upside_down_bit=True))
            P(3, b(W + 'lightning_rod', facing_direction=1))
    elif kind == 'dial':
        P(0, b('chiseled_quartz_block'))
        if v == '0':
            P(1, b('quartz_pillar')); P(2, b('waxed_chiseled_copper')); P(3, b('bamboo_mosaic_slab'))
        elif v == '1':
            P(1, b('quartz_pillar')); P(2, b('grindstone', attachment='standing')); P(3, air)
        elif v == '2':
            P(1, b('grindstone', attachment='standing')); P(2, air); P(3, air)
        elif v == '3':
            P(1, b('quartz_pillar')); P(2, b('daylight_detector')); P(3, air)
    elif kind == 'measure':
        P(0, b('chiseled_quartz_block'))
        if v == '0':
            P(1, b('quartz_pillar')); P(2, b('smooth_stone_slab')); P(3, b('lightning_rod', facing_direction=1))
        elif v == '1':
            P(1, b('bell', attachment='standing')); P(2, b('smooth_stone_slab')); P(3, air)   # 原本頂上的避雷針浮在半磚上方半格，拿掉
        elif v == '2':
            P(1, b('quartz_pillar')); P(2, b('bell', attachment='standing')); P(3, b('smooth_stone_slab'))


# 月台上各件陳設的位置：(種類, x, y, z, 朝中軸方向)
SITES = [('lamp', 15, 7, 38, 1), ('lamp', 47, 7, 38, -1), ('lamp', 9, 5, 42, 1), ('lamp', 53, 5, 42, -1), ('lamp', 18, 3, 45, 1), ('lamp', 44, 3, 45, -1),
         ('tortoise', 19, 7, 38, 1), ('tortoise', 43, 7, 38, -1), ('crane', 22, 7, 38, 1), ('crane', 40, 7, 38, -1),
         ('dial', 10, 7, 37, 1), ('measure', 52, 7, 37, -1)]


def install(M, chosen=CHOSEN):
    for kind, x, y, z, inward in SITES:
        if kind == 'lamp':                 # 燈柱的牆柱原本有連到欄杆的連接狀態，保留不動，只換上面兩格
            keep = int(M.blocks[x, y, z])
            piece(M, x, y, z, kind, chosen[kind], inward)
            M.blocks[x, y, z] = keep
        else:
            piece(M, x, y, z, kind, chosen[kind], inward)


def bench(kind, time='day', size=(1180, 400)):
    """同一件陳設的各方案排成一排，從玩家站在月台上的高度看。"""
    vs = list(PIECES[kind][1])
    n = len(vs)
    M = StructureBuilder((4 * n + 1, 7, 6), META, block_version=(1 << 24) | (26 << 16) | (60 << 8))
    M.box(0, 0, 0, 4 * n, 0, 5, M.block('stone_bricks'))
    M.box(0, 1, 0, 4 * n, 5, 0, M.block('mangrove_planks'))           # 後面是紅牆，和現場一樣
    for i, v in enumerate(vs):
        piece(M, 4 * i + 2, 1, 2, kind, v, 1)
    pal = [(str(p['name']).split(':')[-1], {k: _py(val) for k, val in p['states'].items()}) for p in M.palette]
    sc = Scene(M.blocks, pal, LIB)
    cx = (4 * n + 1) / 2
    im = render(sc, Camera(np.array((cx + 1.2, 2.75, 2.5 + 1.75 * n + 2.2)), np.array((cx, 2.3, 2.5)), 40), None, size=size,
                title=f'{PIECES[kind][0]}：' + ' ｜ '.join(f'{v}' for v in vs) + ('（夜）' if time == 'night' else ''), time=time, note=False)
    return im


if __name__ == '__main__':
    if sys.argv[1:2] == ['bench']:
        ims = []
        for k in PIECES:
            ims.append(bench(k))
            if k == 'lamp':
                ims.append(bench(k, 'night'))
        out = HERE / 'shots/r3_bench.png'
        montage(ims, out, columns=1)
        print(out)
