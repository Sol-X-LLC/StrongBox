#!/usr/bin/env python3
"""Cross-check with atlc (third-party 2D finite-difference solver, apt package).
Writes 24-bit BMPs of the full differential cross-section and runs atlc."""
import json, os, struct, subprocess, tempfile, re
import numpy as np
import stack as S

RED, BLUE, GREEN, AIR = (255, 0, 0), (0, 0, 255), (0, 255, 0), (255, 255, 255)
def col(er):   # custom dielectric colours, declared to atlc with -d
    return {S.ER_CORE: (0x11, 0x22, 0x33), S.ER_PLY: (0x44, 0x55, 0x66), S.ER_MASK: (0x77, 0x88, 0x99)}[er]

def bmp(path, img):
    h, w, _ = img.shape; pad = (-3 * w) % 4
    data = b''.join(img[r, :, ::-1].tobytes() + b'\0' * pad for r in range(h))  # row 0 = bottom
    open(path, 'wb').write(b'BM' + struct.pack('<IHHI', 54 + len(data), 0, 0, 54) +
        struct.pack('<IiiHHIIiiII', 40, w, h, 1, 24, 0, len(data), 2835, 2835, 0, 0) + data)

def section(kind, w, s, px, mask=True, side=1.0, air=1.0):
    n = lambda v: int(round(v / px))
    if kind == 'ms':
        h, t = S.MS_H, S.T_OUT; H = h + t + air
    else:
        h, t = S.SL_BELOW, S.T_IN; H = h + t + S.SL_ABOVE
    W = s + 2 * w + 2 * side
    img = np.zeros((n(H) + 2, n(W) + 2, 3), np.uint8); img[:] = AIR
    def rect(x0, x1, y0, y1, c):   # x from centre, y from reference plane
        img[n(y0) + 1:n(y1) + 1, n(x0 + W / 2) + 1:n(x1 + W / 2) + 1] = c
    rect(-W / 2, W / 2, 0, h, col(S.ER_CORE))
    if kind == 'sl':
        rect(-W / 2, W / 2, h, H, col(S.ER_PLY))
    elif mask:
        tm = S.T_MASK
        rect(-W / 2, W / 2, h, h + tm, col(S.ER_MASK))
        for a, b in ((-s / 2 - w, -s / 2), (s / 2, s / 2 + w)):
            rect(a - tm, b + tm, h, h + t + tm, col(S.ER_MASK))
    rect(-s / 2 - w, -s / 2, h, h + t, BLUE)
    rect(s / 2, s / 2 + w, h, h + t, RED)
    img[0] = img[-1] = GREEN; img[:, 0] = img[:, -1] = GREEN
    return img

out = []
with tempfile.TemporaryDirectory() as d:
    for kind, w, s, mask in (('ms', .26, .127, True), ('ms', .26, .127, False), ('sl', .11, .127, False)):
        for px in (0.004, 0.002, 0.001) if kind == 'sl' else (0.006, 0.004, 0.002):
            p = f'{d}/x.bmp'; bmp(p, section(kind, w, s, px, mask))
            args = ['atlc', '-S', '-s']
            for er in (S.ER_CORE, S.ER_PLY, S.ER_MASK):
                args += ['-d', '%02x%02x%02x=%s' % (*col(er), er)]
            r = subprocess.run(args + [p], capture_output=True, text=True, cwd=d)
            txt = r.stdout + r.stderr
            m = re.search(r'Zdiff=\s*([\d.]+)', txt)
            rec = {'kind': kind, 'mask': mask, 'w': w, 's': s, 'px_um': px * 1000,
                   'zdiff': float(m.group(1)) if m else None}
            if not m: rec['raw'] = txt[-600:]
            out.append(rec); print(rec, flush=True)
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'results', 'atlc.json'), 'w'), indent=1)
