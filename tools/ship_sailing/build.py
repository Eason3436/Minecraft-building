"""航海船隻（原型）打包腳本。

1. 跑 convert.py：船結構 → 實體模型、材質圖集、船體遮罩（ships.json 列出要支援的船）
2. 依 ships.json 產生每艘船的行為包實體、資源包客戶端實體、語言檔
3. 產生船舵物品圖示、pack_icon、manifest
4. 輸出 addons/航海船隻/航海船隻.mcaddon

用法：python tools/ship_sailing/build.py
"""
import io, json, sys, zipfile
from pathlib import Path

from PIL import Image, ImageDraw

import convert

sys.stdout.reconfigure(encoding='utf-8')
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BP, RP = HERE / 'BP', HERE / 'RP'
OUT_DIR = ROOT / 'addons' / '航海船隻'
VERSION = [0, 1, 0]
MIN_ENGINE = [1, 21, 90]
UUID = {
    'bp': '23766e7d-c4fd-47bc-80ed-6fc9664ab431', 'bp_data': '5f4af05d-9a43-4be6-839d-e1d1374a918e',
    'bp_script': '1120e51a-165a-40fe-b20b-fa06799c1819',
    'rp': 'f541788e-b292-4df6-98b2-fda067dc8ac7', 'rp_res': 'c36e007f-6991-47e4-96e5-dc56032538c4',
}


def wjson(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def manifests():
    wjson(BP / 'manifest.json', {
        'format_version': 2,
        'header': {'name': '航海船隻（原型）', 'description': '停泊時是方塊船、起錨後可駕駛航行。手持船舵使用。',
                   'uuid': UUID['bp'], 'version': VERSION, 'min_engine_version': MIN_ENGINE},
        'modules': [
            {'type': 'data', 'uuid': UUID['bp_data'], 'version': VERSION},
            {'type': 'script', 'language': 'javascript', 'uuid': UUID['bp_script'], 'version': VERSION, 'entry': 'scripts/main.js'},
        ],
        'dependencies': [
            {'module_name': '@minecraft/server', 'version': '2.0.0'},
            {'module_name': '@minecraft/server-ui', 'version': '2.0.0'},
            {'uuid': UUID['rp'], 'version': VERSION},
        ],
    })
    wjson(RP / 'manifest.json', {
        'format_version': 2,
        'header': {'name': '航海船隻（原型）資源', 'description': '航行中船隻的外觀模型、船舵圖示與中文名稱。',
                   'uuid': UUID['rp'], 'version': VERSION, 'min_engine_version': MIN_ENGINE},
        'modules': [{'type': 'resources', 'uuid': UUID['rp_res'], 'version': VERSION}],
        'dependencies': [{'uuid': UUID['bp'], 'version': VERSION}],
    })


def seats(ship):
    """座位都放在樞紐附近的主甲板上（實體原點在水面，甲板高 deckY-(waterY+1) 格）。"""
    h = ship['deckY'] - (ship['waterY'] + 1)
    offs = [(0, 0), (1.2, 0), (-1.2, 0), (0, 1.2), (0, -1.2), (1.2, 1.2), (-1.2, 1.2), (1.2, -1.2)]
    return [{'position': [x, h, z], 'min_rider_count': 0, 'max_rider_count': 8, 'third_person_camera_radius': 24}
            for x, z in offs]


def entity_files(key, ship):
    ident = ship['entity']
    wjson(BP / 'entities' / f'sailing_{key}.json', {
        'format_version': '1.21.90',
        'minecraft:entity': {
            'description': {'identifier': ident, 'is_spawnable': False, 'is_summonable': True},
            'components': {
                'minecraft:type_family': {'family': ['eason_ship', 'inanimate']},
                'minecraft:collision_box': {'width': 2.0, 'height': 1.5},
                'minecraft:physics': {'has_gravity': False, 'has_collision': False},
                'minecraft:pushable': {'is_pushable': False, 'is_pushable_by_piston': False},
                'minecraft:damage_sensor': {'triggers': [{'cause': 'all', 'deals_damage': 'no'}]},
                'minecraft:health': {'value': 100, 'max': 100},
                'minecraft:knockback_resistance': {'value': 1.0},
                'minecraft:fire_immune': {},
                'minecraft:persistent': {},
                'minecraft:body_rotation_always_follows_head': {},
                'minecraft:rideable': {
                    'seat_count': 8, 'family_types': ['player'], 'interact_text': 'action.interact.ride.boat',
                    'pull_in_entities': False, 'crouching_skip_interact': True, 'controlling_seat': 0,
                    'seats': seats(ship),
                },
            },
        },
    })
    wjson(RP / 'entity' / f'sailing_{key}.entity.json', {
        'format_version': '1.10.0',
        'minecraft:client_entity': {
            'description': {
                'identifier': ident,
                'materials': {'default': 'entity'},
                'textures': {'default': f'textures/entity/eason_ship/{key}'},
                'geometry': {'default': f'geometry.eason_ship.{key}'},
                'animations': {'sway': 'animation.eason_ship.sway'},
                'scripts': {'animate': ['sway']},
                'render_controllers': ['controller.render.default'],
            },
        },
    })


def common_files(ships):
    wjson(RP / 'animations' / 'eason_ship.animation.json', {
        'format_version': '1.8.0',
        'animations': {'animation.eason_ship.sway': {
            'loop': True,
            'bones': {'ship': {
                'rotation': ['math.sin(query.life_time * 40) * 1.2', 0, 'math.sin(query.life_time * 27) * 0.8'],
                'position': [0, 'math.sin(query.life_time * 55) * 2.5', 0],
            }},
        }},
    })
    wjson(BP / 'items' / 'ship_wheel.json', {
        'format_version': '1.21.40',
        'minecraft:item': {
            'description': {'identifier': 'eason:ship_wheel', 'menu_category': {'category': 'equipment'}},
            'components': {
                'minecraft:icon': 'eason_ship_wheel',
                'minecraft:display_name': {'value': 'item.eason:ship_wheel.name'},
                'minecraft:max_stack_size': 1,
                'minecraft:hand_equipped': True,
            },
        },
    })
    wjson(RP / 'textures' / 'item_texture.json', {
        'resource_pack_name': 'eason_ship', 'texture_name': 'atlas.items',
        'texture_data': {'eason_ship_wheel': {'textures': 'textures/items/eason_ship_wheel'}},
    })
    wjson(RP / 'texts' / 'languages.json', ['zh_TW', 'en_US'])
    zh = ['item.eason:ship_wheel.name=船舵']
    en = ['item.eason:ship_wheel.name=Ship Wheel']
    for key, s in ships.items():
        zh.append(f"entity.{s['entity']}.name={s['name']}（航行中）")
        en.append(f"entity.{s['entity']}.name=Sailing {key.title()}")
    for lang, lines in (('zh_TW', zh), ('en_US', en)):
        p = RP / 'texts' / f'{lang}.lang'
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def wheel_icon():
    """16×16 船舵圖示：木輪＋八根把手。"""
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    wood, dark, gold = (150, 100, 52, 255), (88, 56, 28, 255), (236, 190, 70, 255)
    for (x0, y0, x1, y1) in [(7, 0, 8, 15), (0, 7, 15, 8)]:
        d.rectangle([x0, y0, x1, y1], fill=dark)
    for i in range(16):
        d.point((i, i), fill=dark); d.point((15 - i, i), fill=dark)
    d.ellipse([2, 2, 13, 13], outline=wood, width=2)
    d.ellipse([6, 6, 9, 9], fill=gold)
    for (x, y) in [(7, 0), (8, 0), (7, 15), (8, 15), (0, 7), (0, 8), (15, 7), (15, 8), (1, 1), (14, 1), (1, 14), (14, 14)]:
        d.point((x, y), fill=wood)
    path = RP / 'textures' / 'items' / 'eason_ship_wheel.png'
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)
    return im


def pack_icons(wheel):
    prev = ROOT / 'structures' / '中古克拉克帆船' / '中古克拉克帆船_整體渲染.png'
    icon = Image.new('RGBA', (256, 256), (40, 92, 150, 255))
    if prev.exists():
        src = Image.open(prev).convert('RGB')
        w, h = src.size
        src = src.crop((0, 110, w // 2, h - 190))
        src.thumbnail((240, 240), Image.LANCZOS)
        icon.paste(src, ((256 - src.width) // 2, (256 - src.height) // 2))
    badge = wheel.resize((88, 88), Image.NEAREST)
    icon.alpha_composite(badge, (256 - 96, 256 - 96))
    icon.save(BP / 'pack_icon.png'); icon.save(RP / 'pack_icon.png')


def zip_dir(folder, zf):
    for f in sorted(folder.rglob('*')):
        if f.is_file() and '__pycache__' not in f.parts:
            zf.write(f, f.relative_to(folder).as_posix())


def main():
    cfgs = json.loads((HERE / 'ships.json').read_text(encoding='utf-8'))
    convert.main()
    ships = {}
    for cfg in cfgs:
        # convert.main 已寫好 ships_data.js；這裡只需要名稱等基本資料
        ships[cfg['key']] = {'entity': f"eason:sailing_{cfg['key']}", 'name': cfg['name'], 'deckY': cfg['deck_y'], 'waterY': cfg['water_y']}
        entity_files(cfg['key'], ships[cfg['key']])
    common_files(ships)
    pack_icons(wheel_icon())
    manifests()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / '航海船隻.mcaddon'
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as zf:
        for folder, inner in [(BP, '航海船隻_BP.mcpack'), (RP, '航海船隻_RP.mcpack')]:
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as pz:
                zip_dir(folder, pz)
            zf.writestr(inner, buf.getvalue())
    print(f'→ {out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB)')


if __name__ == '__main__':
    main()
