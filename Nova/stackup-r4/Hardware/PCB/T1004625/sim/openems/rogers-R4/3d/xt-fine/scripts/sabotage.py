# planted defects for pecgate.py. usage: sabotage.py <leg.xml> <outdir>: writes open/leg.xml and short/leg.xml
import sys, os, xml.etree.ElementTree as ET
src, out = sys.argv[1:3]
for kind in ('open', 'short'):
    t = ET.parse(src); r = t.getroot(); par = {c: p for p in r.iter() for c in p}
    if kind == 'open':   # delete the B.Cu hop segments of the signal legs
        gone = [l for l in r.iter('LinPoly') if l.get('Priority') == '11' and float(l.get('Elevation')) < 0.001]
        for l in gone: par[l].remove(l)
        print('open: removed', len(gone), 'B.Cu signal polygons')
    else:                # a metal bar joining the two near ports of the driven pair
        m = next(x for x in r.iter('Metal'))
        z = next(float(b.find('P2').get('Z')) for e in r.iter('LumpedElement') for b in e.iter('Box'))
        prim = m.find('Primitives'); box = ET.SubElement(prim, 'Box', Priority='30')
        ET.SubElement(box, 'P1', X='84.53', Y='38.61', Z=str(z - 0.005)); ET.SubElement(box, 'P2', X='84.58', Y='38.89', Z=str(z + 0.005))
    os.makedirs(f'{out}/{kind}', exist_ok=True); t.write(f'{out}/{kind}/leg.xml')
