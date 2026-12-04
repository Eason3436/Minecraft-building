"""文字平面圖：檢查隔間與通路用。  py -3 plan.py <地板y> [z0 z1] [--stage interior]

每一列是一個 x（上＝左舷 x 小），每一行是一個 z（左＝艦艏）。看的是地板上面第一格（腳的高度）。
  # 整塊牆   . 可走的空格   空白＝船外或沒有地板   D 門   H 梯子   / 樓梯   | 鐵柵   o 其他小物件   ~ 地板是洞（往下通）
"""
import sys

from core import *
import build


def glyph(x, F, z):
    k = A[x, F + 1, z]
    f = A[x, F, z]
    if k < 0:
        return ' '
    n = name_of(k)
    if k == 0:
        if f == 0:
            return '~' if any(A[x, yy, z] > 0 for yy in range(max(F - 4, 0), F)) and A[x, F - 1, z] >= 0 and inside(x, F, z) else ' '
        return '.'
    if n.endswith('_door'):
        return 'D'
    if n == 'ladder':
        return 'H'
    if n.endswith('stairs'):
        return '/'
    if n in ('iron_bars',) or n.endswith('pane'):
        return '|'
    if n.endswith(('concrete', 'stone', 'quartz', 'block', 'planks', 'basalt', 'pillar', 'froglight', 'furnace', 'smoker', 'lodestone', 'bookshelf', 'barrel', 'wool', 'table', 'jukebox')):
        return '#'
    return 'o'


def inside(x, y, z):
    """粗略判斷是不是在船殼裡：左右兩邊都碰得到實心方塊。"""
    return (A[:x, y, z] > 0).any() and (A[x + 1:, y, z] > 0).any()


def show(F, z0, z1):
    print(f'--- 地板 y={F}（看 y={F + 1}）  z {z0}..{z1}')
    print('    ' + ''.join(str((z // 10) % 10) if z % 10 == 0 else ' ' for z in range(z0, z1 + 1)))
    for x in range(X):
        row = ''.join(glyph(x, F, z) for z in range(z0, z1 + 1))
        if row.strip():
            print(f'{x:3d} ' + row)


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    stage = 'interior'
    if '--stage' in sys.argv:
        stage = sys.argv[sys.argv.index('--stage') + 1]
        args = [a for a in args if a != stage]
    build.run(stage)
    F = int(args[0])
    z0, z1 = (int(args[1]), int(args[2])) if len(args) >= 3 else (0, Z - 1)
    show(F, z0, z1)
