from CSXCAD import Rec, LOG
import hashlib
class openEMS(Rec):
    def __init__(self, *a, **k): LOG.clear(); super().__init__('fdtd'); LOG.append(repr(('new', sorted(k.items()))))
    def Write2XML(self, path):
        open(path, 'w').write(hashlib.sha256('\n'.join(sorted(LOG)).encode()).hexdigest() + '\n')
