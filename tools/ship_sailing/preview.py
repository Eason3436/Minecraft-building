"""依 RP/models/entity/<key>.geo.json ＋圖集，畫出航行實體模型的預覽圖（軟體光柵化，非遊戲截圖）。

用來檢查轉換器輸出的幾何與貼圖位置是否完整。
用法：python tools/ship_sailing/preview.py carrack out.png
"""
import json, sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
RP = HERE / 'RP'


def faces_of(cube):
    """回傳 (四角座標 4×3 [像素], 法線, uv, uv_size)。"""
    o = np.array(cube['origin'], float); s = np.array(cube['size'], float)
    x0, y0, z0 = o; x1, y1, z1 = o + s
    out = []
    for name, f in cube['uv'].items():
        if name in ('east', 'west'):
            x = x1 if name == 'east' else x0
            if s[0] == 0:
                x = x0
            q = np.array([[x, y1, z0], [x, y1, z1], [x, y0, z1], [x, y0, z0]])
            n = np.array([1, 0, 0]) * (1 if name == 'east' else -1)
        elif name in ('up', 'down'):
            y = y1 if name == 'up' else y0
            q = np.array([[x0, y, z0], [x1, y, z0], [x1, y, z1], [x0, y, z1]])
            n = np.array([0, 1, 0]) * (1 if name == 'up' else -1)
        else:
            z = z1 if name == 'south' else z0
            if s[2] == 0:
                z = z0
            q = np.array([[x0, y1, z], [x1, y1, z], [x1, y0, z], [x0, y0, z]])
            n = np.array([0, 0, 1]) * (1 if name == 'south' else -1)
        out.append((q, n, f['uv'], f['uv_size']))
    return out


def render(key, out, scale=15, yaw_deg=35, pitch_deg=28, size=(1500, 1250)):
    geo = json.loads((RP / 'models' / 'entity' / f'{key}.geo.json').read_text(encoding='utf-8'))['minecraft:geometry'][0]
    tex = np.asarray(Image.open(RP / 'textures' / 'entity' / 'eason_ship' / f'{key}.png').convert('RGB'), np.float32)
    cubes = geo['bones'][1]['cubes']
    # 模型 → 世界（實體 yaw 0 面向 +Z）：x 不變、z 取負（見 build_plan 座標約定）
    W, H = size
    zbuf = np.full((H, W), -1e9); img = np.zeros((H, W, 3), np.float32); img[:] = (225, 235, 245)
    cy, sy = np.cos(np.radians(yaw_deg)), np.sin(np.radians(yaw_deg))
    cp, sp = np.cos(np.radians(pitch_deg)), np.sin(np.radians(pitch_deg))
    light = np.array([0.4, 0.85, 0.35]); light /= np.linalg.norm(light)

    def proj(p):
        x, y, z = p[..., 0] / 16, p[..., 1] / 16, -p[..., 2] / 16
        rx = x * cy - z * sy; rz = x * sy + z * cy
        ry = y * cp - rz * sp; depth = y * sp + rz * cp
        return rx * scale + W / 2, H * 0.78 - ry * scale, depth

    for cube in cubes:
        for q, n, uv, us in faces_of(cube):
            nw = n * np.array([1, 1, -1])
            view = np.array([sy, sp, cy])  # 指向相機
            view = np.array([-sy * cp, sp, cy * cp])
            if np.dot(nw, view) <= 0 and not (np.ptp(q[:, 0]) == 0 or np.ptp(q[:, 1]) == 0 or np.ptp(q[:, 2]) == 0):
                continue
            if np.dot(nw, view) <= 0:
                nw = -nw
            a, b, d = q[0], q[1], q[3]
            ea, eb = b - a, d - a
            la, lb = np.linalg.norm(ea), np.linalg.norm(eb)
            na, nb_ = max(2, int(la / 16 * scale * 1.6) + 2), max(2, int(lb / 16 * scale * 1.6) + 2)
            s_, t_ = np.meshgrid(np.linspace(0, 1, na), np.linspace(0, 1, nb_))
            pts = a + s_[..., None] * ea + t_[..., None] * eb
            X, Y, D = proj(pts)
            u = np.clip(uv[0] + s_ * us[0], 0, tex.shape[1] - 1).astype(int)
            v = np.clip(uv[1] + t_ * us[1], 0, tex.shape[0] - 1).astype(int)
            col = tex[v, u] * (0.55 + 0.45 * max(0, np.dot(nw, light)))
            X = X.astype(int).ravel(); Y = Y.astype(int).ravel(); D = D.ravel(); col = col.reshape(-1, 3)
            ok = (X >= 0) & (X < W) & (Y >= 0) & (Y < H)
            X, Y, D, col = X[ok], Y[ok], D[ok], col[ok]
            order = np.argsort(D)
            X, Y, D, col = X[order], Y[order], D[order], col[order]
            m = D > zbuf[Y, X]
            zbuf[Y[m], X[m]] = D[m]; img[Y[m], X[m]] = col[m]
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(out)
    print(out, len(cubes), 'cubes')


if __name__ == '__main__':
    k = sys.argv[1] if len(sys.argv) > 1 else 'carrack'
    o = sys.argv[2] if len(sys.argv) > 2 else f'{k}_preview.png'
    yaw = float(sys.argv[3]) if len(sys.argv) > 3 else 35
    render(k, o, yaw_deg=yaw)
