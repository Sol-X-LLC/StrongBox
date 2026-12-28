# recording stand-in for CSXCAD: recheck.sh uses it so the window can be rebuilt with KiCad's python alone
LOG = []
def _n(v):
    if isinstance(v, (float, int)): return round(float(v), 4)
    if hasattr(v, 'tolist'): v = v.tolist()
    if isinstance(v, (list, tuple)): return [_n(x) for x in v]
    if isinstance(v, dict): return {k: _n(x) for k, x in sorted(v.items())}
    if isinstance(v, Rec): return v.tag
    return v
def _poly(pts):   # start every outline at its smallest vertex, one winding, so a re-saved board hashes the same
    p = list(zip(*_n(pts)))
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))
    if area < 0: p = p[::-1]
    i = p.index(min(p)); return p[i:] + p[:i]
class Rec:
    def __init__(self, tag=''): self.tag = tag
    def __getattr__(self, name):
        if name.startswith('__'): raise AttributeError(name)
        def call(*a, **k):
            if 'points' in k: k = dict(k, points=_poly(k['points']))
            args = [_n(x) for x in a]
            if name == 'AddLine' and len(args) == 2: args[1] = sorted(args[1])
            LOG.append(repr((self.tag, name, args, _n(k))))
            return Rec(f'{self.tag}.{name}{args[:1]}' if args else f'{self.tag}.{name}')
        return call
def ContinuousStructure(): return Rec('csx')
