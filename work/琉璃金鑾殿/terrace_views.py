"""月台陳設的現地視角（第三輪）。python terrace_views.py → shots/r3_terrace_compare.png（第二輪 vs 第三輪）"""
import sys
import corner_r3 as C
from closeup_render import montage
from structure_builder import StructureBuilder

C.VIEWS.update({
    'row': ((26.5, 8.62, 39.4), (17.0, 8.3, 38.0), 58, (4, 4, 30, 32, 16, 44)),      # 站在月台上沿著陳設往西看
    'over': ((18.5, 10.6, 44.5), (18.5, 8.6, 38.0), 50, (4, 2, 30, 32, 18, 48)),     # 欄杆外稍高處正面看西側一排
    'dial': ((13.6, 8.62, 39.6), (10.4, 9.0, 37.2), 60, (4, 4, 30, 24, 16, 44)),     # 日晷
    'measure': ((48.4, 8.62, 39.6), (52.2, 8.9, 37.2), 60, (38, 4, 30, 58, 16, 44)),  # 嘉量
})
NEW = C.HERE / 'out/jinluan_hall.mcstructure'

if __name__ == '__main__':
    ims = []
    Mo, Mn = StructureBuilder.load(C.BASE, C.META), StructureBuilder.load(NEW, C.META)
    for v, label in (('over', '月台西側陳設'), ('row', '沿月台看'), ('dial', '日晷'), ('measure', '嘉量')):
        ims += [C.shot(Mo, v, f'{label}｜改造前', size=(900, 560)), C.shot(Mn, v, f'{label}｜改造後', size=(900, 560))]
    ims += [C.shot(Mo, 'over', '夜｜改造前', 'night', size=(900, 560)), C.shot(Mn, 'over', '夜｜改造後', 'night', size=(900, 560))]
    montage(ims, C.HERE / 'shots/r3_terrace_compare.png', columns=2)
    print('ok')
