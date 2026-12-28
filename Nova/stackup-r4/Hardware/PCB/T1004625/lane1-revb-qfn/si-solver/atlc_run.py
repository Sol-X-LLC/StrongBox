#!/usr/bin/python3
"""Independent cross-check with atlc 4.6.1 (Debian; Dr David Kirkby's finite-difference Arbitrary
Transmission Line Calculator). Rasterises the cross-section to a 24-bit BMP (red=+1 V, blue=-1 V,
green=ground, custom dielectric colours via -d), runs atlc, and parses Zodd/Zeven/Zdiff/Zcomm.
Then evaluates fd2d on the EXACT rasterised dimensions (apples-to-apples).
usage: atlc_run.py cases.json out.json
cases: [{"name":..,"kind":"ms"|"sl","W":..,"S":..,"t":..,"mask":0|0.02}]"""
import json, re, struct, subprocess, sys, os
import numpy as np
sys.path.insert(0, '/root/lanec')
from fd2d import microstrip, stripline

COL = {'g': (0, 255, 0), 'r': (255, 0, 0), 'b': (0, 0, 255), 'air': (255, 255, 255),
       'core': (0x11, 0x22, 0x33), 'pp': (0x44, 0x55, 0x66), 'mask': (0x77, 0x88, 0x99)}
DOPT = ['-d', '112233=3.55', '-d', '445566=3.52', '-d', '778899=3.8']

def write_bmp(path, img):  # img: (rows, cols, 3) uint8, row 0 = top
    h, w, _ = img.shape
    pad = (4 - (w * 3) % 4) % 4
    rowbytes = w * 3 + pad
    data = bytearray()
    for r in range(h - 1, -1, -1):
        data += img[r, :, ::-1].tobytes() + b'\0' * pad
    hdr = b'BM' + struct.pack('<IHHI', 54 + len(data), 0, 0, 54)
    dib = struct.pack('<IiiHHIIiiII', 40, w, h, 1, 24, 0, len(data), 2835, 2835, 0, 0)
    open(path, 'wb').write(hdr + dib + data)

def n(v, px):
    return int(round(v / px))

def build(c):
    if c['kind'] == 'ms':
        k = c.get('res_k', 1)
        px = 0.203 / (40 * k)
        Wd, Hd = 4.0, 2.5
        cols, rows = n(Wd, px), n(Hd, px)
        img = np.zeros((rows, cols, 3), np.uint8); img[:] = COL['air']
        gnd = 2 * k  # rows of ground at bottom
        hp, tp, Wp, Sp = 40 * k, n(c['t'], px), n(c['W'], px), n(c['S'], px)
        mp = n(c.get('mask', 0), px)
        ybot = rows - gnd  # first row above ground is ybot-1
        img[ybot - hp:ybot, :] = COL['core']
        cx = cols // 2
        xs = [(cx - Sp // 2 - Wp, cx - Sp // 2, 'b'), (cx - Sp // 2 + Sp, cx - Sp // 2 + Sp + Wp, 'r')]
        if mp:
            img[ybot - hp - mp:ybot - hp, :] = COL['mask']
            for x0, x1, _ in xs:
                img[ybot - hp - tp - mp:ybot - hp, x0 - mp:x1 + mp] = COL['mask']
        for x0, x1, k in xs:
            img[ybot - hp - tp:ybot - hp, x0:x1] = COL[k]
        img[ybot:, :] = COL['g']
        real = dict(h=hp * px, t=tp * px, W=Wp * px, S=Sp * px, mask=mp * px, px=px)
    else:
        px = 0.102 / 30
        bp, ap, tp = n(0.305, px), 30, n(c['t'], px)
        Wp, Sp = n(c['W'], px), n(c['S'], px)
        cols = n(3.0, px)
        rows = 2 + ap + tp + bp + 2
        img = np.zeros((rows, cols, 3), np.uint8)
        img[:2, :] = COL['g']; img[-2:, :] = COL['g']
        img[2:2 + ap + tp, :] = COL['pp']
        img[2 + ap + tp:rows - 2, :] = COL['core']
        cx = cols // 2
        for x0, x1, k in [(cx - Sp // 2 - Wp, cx - Sp // 2, 'b'), (cx - Sp // 2 + Sp, cx - Sp // 2 + Sp + Wp, 'r')]:
            img[2 + ap:2 + ap + tp, x0:x1] = COL[k]
        real = dict(below=bp * px, above=ap * px, t=tp * px, W=Wp * px, S=Sp * px, px=px)
    img[:, 0] = COL['g']; img[:, -1] = COL['g']; img[0, :] = COL['g']  # shield box
    return img, real

def main():
    cases = json.load(open(sys.argv[1]))
    out = []
    os.makedirs('/root/atlc', exist_ok=True)
    for c in cases:
        img, real = build(c)
        bmp = f"/root/atlc/{c['name']}.bmp"
        write_bmp(bmp, img)
        p = subprocess.run(['atlc', '-s'] + DOPT + [bmp], capture_output=True, text=True, timeout=3000)
        txt = p.stdout + p.stderr
        vals = {k: float(v) for k, v in re.findall(r'(Zodd|Zeven|Zdiff|Zcomm|Er_odd|Er_even|Zo)\s*=\s*([-\d.eE+]+)', txt)}
        if c['kind'] == 'ms':
            f = microstrip(real['W'], real['S'], real['h'], real['t'], 3.55, mask_t=real['mask'], hmin=0.0025).modes()
        else:
            f = stripline(real['W'], real['S'], real['below'], real['above'], real['t'], 3.55, 3.52, hmin=0.0025).modes()
        r = {'case': c, 'rasterised': real, 'image_px': list(img.shape[:2]), 'atlc_rc': p.returncode, 'atlc_raw': txt.strip()[-600:],
             'atlc': vals, 'fd2d_same_dims': {'Zodd': f['Zodd'], 'Zeven': f['Zeven'], 'Zdiff': f['Zdiff'], 'Zcomm': f['Zcomm']}}
        if 'Zdiff' in vals:
            r['diff_pct_Zdiff_fd2d_vs_atlc'] = 100 * (f['Zdiff'] - vals['Zdiff']) / vals['Zdiff']
        out.append(r)
        print(json.dumps({k: r[k] for k in ('case', 'atlc', 'fd2d_same_dims')}), flush=True)
        json.dump(out, open(sys.argv[2], 'w'), indent=1)

if __name__ == '__main__':
    main()
