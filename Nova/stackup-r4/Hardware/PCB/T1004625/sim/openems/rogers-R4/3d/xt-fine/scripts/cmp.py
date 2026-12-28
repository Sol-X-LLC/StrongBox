# GPU vs CPU: S column of the excited port from each, max |difference| (linear) below 2.5 GHz. usage: cmp.py cpu_dir gpu_dir meta_dir
import sys, json, glob, os, numpy as np
sys.argv, args = [''], sys.argv[1:]
cpu, gpu, meta = args
def probe(p): a = np.loadtxt(p, comments='%'); return a[:, 0], a[:, 1]
F = np.arange(1e8, 10e9 + 1, 5e7)
def dft(t, v): return np.exp(-2j * np.pi * np.outer(F, t)) @ v * (t[1] - t[0])
def col(d, n, exc):
    w = lambda k: (dft(*probe(f'{d}/port_ut_{k}')), dft(*probe(f'{d}/port_it_{k}')))
    u, i = w(exc); inc = 0.5 * (u + 45 * i)
    return np.stack([(lambda u_, i_: u_ - 0.5 * (u_ + 45 * i_))(*w(k)) / inc for k in range(1, n + 1)])
res = {}
for c in sorted(os.listdir(cpu)):
    mesh, case = c.split('_', 1); case, exc = case.rsplit('_e', 1); exc = int(exc)
    n = len(json.load(open(f'{meta}/meta_{mesh}_{case}.json'))['ports'])
    d = np.abs(col(f'{cpu}/{c}', n, exc) - col(f'{gpu}/{c}', n, exc))
    res[c] = dict(max_diff_le_2p5GHz=float(d[:, F <= 2.5e9].max()), max_diff_to_10GHz=float(d.max()), tol=1e-3)
    res[c]['pass'] = res[c]['max_diff_le_2p5GHz'] <= 1e-3
    print(c, res[c])
json.dump(res, open(os.path.join(cpu, '..', 'gpu_vs_cpu.json'), 'w'), indent=1)
