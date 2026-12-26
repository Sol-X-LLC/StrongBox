"""atlc (apt 4.6.1) driver for allayers.py: draws the full differential cross-section as a BMP."""
import re, struct, subprocess, tempfile
import numpy as np
import stack as S

ER_CORE_SL = 3.55
COL = {'core': (0x11, 0x22, 0x33), 'ply': (0x44, 0x55, 0x66), 'mask': (0x77, 0x88, 0x99)}
RED, BLUE, GREEN, AIR = (255, 0, 0), (0, 0, 255), (0, 255, 0), (255, 255, 255)

def bmp(path, img):
    h, w, _ = img.shape; pad = (-3 * w) % 4
    data = b''.join(img[r, :, ::-1].tobytes() + b'\0' * pad for r in range(h))  # row 0 = bottom
    open(path, 'wb').write(b'BM' + struct.pack('<IHHI', 54 + len(data), 0, 0, 54) +
        struct.pack('<IiiHHIIiiII', 40, w, h, 1, 24, 0, len(data), 2835, 2835, 0, 0) + data)

def run(kind, w, s, px, side=1.0, air=1.0):
    n = lambda v: int(round(v / px))
    if kind == 'ms':
        h, t = S.MS_H, S.T_OUT; H = h + t + air; er = dict(core=S.ER_CORE, mask=S.ER_MASK)
    else:
        h, t = S.SL_BELOW, S.T_IN; H = h + t + S.SL_ABOVE; er = dict(core=ER_CORE_SL, ply=S.ER_PLY)
    W = s + 2 * w + 2 * side
    img = np.zeros((n(H) + 2, n(W) + 2, 3), np.uint8); img[:] = AIR
    def rect(x0, x1, y0, y1, c):
        img[n(y0) + 1:n(y1) + 1, n(x0 + W / 2) + 1:n(x1 + W / 2) + 1] = c
    rect(-W / 2, W / 2, 0, h, COL['core'])
    if kind == 'sl':
        rect(-W / 2, W / 2, h, H, COL['ply'])
    else:
        tm = S.T_MASK
        rect(-W / 2, W / 2, h, h + tm, COL['mask'])
        for a, b in ((-s / 2 - w, -s / 2), (s / 2, s / 2 + w)):
            rect(a - tm, b + tm, h, h + t + tm, COL['mask'])
    rect(-s / 2 - w, -s / 2, h, h + t, BLUE)
    rect(s / 2, s / 2 + w, h, h + t, RED)
    img[0] = img[-1] = GREEN; img[:, 0] = img[:, -1] = GREEN
    with tempfile.TemporaryDirectory() as d:
        p = f'{d}/x.bmp'; bmp(p, img)
        args = ['atlc', '-S', '-s']
        for k, v in er.items():
            args += ['-d', '%02x%02x%02x=%s' % (*COL[k], v)]
        r = subprocess.run(args + [p], capture_output=True, text=True, cwd=d)
    m = re.search(r'Zdiff=\s*([\d.]+)', r.stdout + r.stderr)
    return {'px_um': px * 1000, 'zdiff': float(m.group(1)) if m else None, 'w': w, 's': s}
