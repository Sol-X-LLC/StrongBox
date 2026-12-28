#!/usr/bin/env python3
"""copper_unchanged.py OLD NEW - are two boards identical outside the stackup block, board thickness,
STACKUP property and title block? Pure standard library. Exit 0 identical, 1 different."""
import hashlib, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "stackup"))
import apply_stackup as A
import tree_tools as T


def mask(text):
    text = T.strip_title(text)
    m = re.search(r"\n\t*\(stackup\b", text)
    a, b = A.block_span(text, text.index("(", m.start()))
    text = text[:a] + "(stackup)" + text[b:]
    text = re.sub(r"(\(general\s*\(thickness )[0-9.]+", r"\g<1>0", text, count=1)
    return re.sub(r'\n\t\(property "STACKUP" "[^"]*"\)', "", text, count=1)


h = lambda b: hashlib.sha256(b).hexdigest()
out = []
for p in sys.argv[1:3]:
    raw = open(p, "rb").read()
    out.append(h(mask(raw.decode()).encode()))
    print("file sha256 %s  masked sha256 %s" % (h(raw), out[-1]))
print("COPPER-UNCHANGED: %s (every track, via, zone, pad and footprint)" % ("PASS" if out[0] == out[1] else "FAIL"))
sys.exit(out[0] != out[1])
