#!/usr/bin/env python3
"""ngspice: board-side VBUS at the six camera receptacles with several ports loaded.
Topology as in design.py: supply -> J9 -> +5V_IN -> eFuse U3/U4 (TPS259251) -> +5V_A/B ->
TPS2552 per port -> VBUS copper -> 150 uF polymer + receptacle. Three ports per eFuse.
Criterion: every LOADED camera receptacle stays >= 4.75 V (board side) for the whole transient.
Usage: ports.py old|grade1 [vbus_r.json]   (per-port copper resistance in ohm, keys J3..J8)
  old    = parts on d35c658 (TPS259251, TPS2552 24.9k, T520)
  grade1 = parts-decisions.md swaps (TPS25940-Q1, TPS2553-Q1 64.9k, T598); buck stays a constant-power load
Loads: 0.196 A = camera maximum, 0.364 A = minimum current limit of TPS2553-Q1 at 64.9k, 0.9 A = USB 3 default.
Writes results/ports_<parts>.csv and results/assumptions_<parts>.json. Simulation, nothing measured."""
import csv, json, os, subprocess, sys, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PORTS = ['J3', 'J4', 'J5', 'J6', 'J7', 'J8']
A = dict(
    supply_R_ohm=0.05,      # supply + input cable (OWN-PRD P-6 ceiling)
    supply_L_H=500e-9,      # assumed input cable inductance
    j9_R_ohm=0.010,         # Micro-Fit: 10 mohm per contact max, two in parallel per leg, both legs
    plane_in_R_ohm=0.0027,  # +5V_IN plane, estimate carried from sims/speed-sweeps
    plane_5v_R_ohm=0.0027,  # +5V_A/B plane, same estimate
    cin_F=20e-6, cin_ESR=0.005,   # 2 x 10 uF ceramic on +5V_IN (design.py), ESR assumed
    c5v_F=60e-6, c5v_ESR=0.005,   # about 22+10+10+... uF ceramic per +5V_x rail, derated (assumed)
    hub_A=0.47,             # per +5V_x rail: design-decisions.md e) maximum column, constant power
    cbulk_F=150e-6, cbulk_ESR=0.055,   # KEMET T520D157M010ATE055
    cable_R=0.25, cdev_F=10e-6,        # USB cable round trip, camera input capacitance (assumed)
    step_s=1e-6, vbus_R_default=0.04)
OLD = {  # eFuse Ron, port switch Ron
    'typ': (0.030, 0.085),   # datasheet typical (TPS2552 DBV)
    'max': (0.045, 0.135),   # TPS2552 DBV max over -40..125 C; eFuse hot value assumed
}
GRADE1 = {'typ': (0.042, 0.085), 'max': (0.064, 0.135)}   # TI datasheets, typ and max over -40..125 C
CORNERS = OLD

def netlist(vs, corner, loaded, amps, rv, out):
    ref, rsw = CORNERS[corner]; t0 = 50e-6; t1 = t0 + A['step_s']
    n = ['* T1004625 camera port VBUS', '.options reltol=1e-4',
         f'V0 src 0 {vs}', f"Rs src a {A['supply_R_ohm']}", f"Ls a b {A['supply_L_H']}",
         f"Rj9 b c {A['j9_R_ohm']}", f"Rpin c vin {A['plane_in_R_ohm']}",
         f"Cin vin ci {A['cin_F']}", f"Ri ci 0 {A['cin_ESR']}"]
    for h, ports in (('A', PORTS[:3]), ('B', PORTS[3:])):
        n += [f'Ref{h} vin e{h} {ref}', f"Rp{h} e{h} v{h} {A['plane_5v_R_ohm']}",
              f"C{h} v{h} c{h} {A['c5v_F']}", f"R{h} c{h} 0 {A['c5v_ESR']}",
              f"Bhub{h} v{h} 0 I={A['hub_A'] * 5.0}/max(v(v{h}),3.0)"]
        for p in ports:
            n += [f'Rsw{p} v{h} s{p} {rsw}', f"Rv{p} s{p} {p} {rv.get(p, A['vbus_R_default'])}",
                  f"Cb{p} {p} x{p} {A['cbulk_F']}", f"Re{p} x{p} 0 {A['cbulk_ESR']}",
                  f"Rc{p} {p} d{p} {A['cable_R']}", f"Cd{p} d{p} 0 {A['cdev_F']}"]
            if p in loaded:
                n.append(f'I{p} d{p} 0 PWL(0 0 {t0} 0 {t1} {amps})')
    n += ['.tran 100n 1.05m 0 100n', '.control', 'set wr_singlescale', 'run',
          f"wrdata {out} " + ' '.join(f'v({p})' for p in PORTS) + ' ' + ' '.join(f'v(d{p})' for p in PORTS),
          'quit', '.endc', '.end']
    return '\n'.join(n) + '\n'

def run(vs, corner, loaded, amps, rv):
    with tempfile.TemporaryDirectory() as d:
        open(f'{d}/x.cir', 'w').write(netlist(vs, corner, loaded, amps, rv, f'{d}/x.dat'))
        p = subprocess.run(['ngspice', '-b', f'{d}/x.cir'], capture_output=True, text=True, timeout=600)
        if not os.path.exists(f'{d}/x.dat'):
            raise RuntimeError(p.stdout[-1500:] + p.stderr[-1500:])
        x = np.loadtxt(f'{d}/x.dat')
    t = x[:, 0]; idx = [PORTS.index(p) for p in loaded]
    port = x[:, 1:7][:, idx]; dev = x[:, 7:13][:, idx]; fin = t > t[-1] - 20e-6
    return float(port.min()), float(port[fin].min()), float(dev[fin].min())

def main():
    global CORNERS
    parts = sys.argv[1]
    if parts == 'grade1':
        CORNERS = GRADE1; A['cbulk_ESR'] = 0.045   # KEMET T598D157M010ATE045
    elif parts != 'old':
        sys.exit(__doc__)
    loads = (0.196, 0.364, 0.9) if parts == 'grade1' else (0.196, 0.9)
    rv = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else {}
    sets = {'1port': ['J3'], '3ports_one_hub': ['J3', 'J4', 'J5'], '6ports': PORTS}
    rows = []
    for amps in loads:
        for name, loaded in sets.items():
            for corner in CORNERS:
                res = {vs: run(vs, corner, loaded, amps, rv) for vs in (5.0, 5.15, 5.25)}
                # linear circuit apart from the hub load: interpolate the supply that gives 4.75 V
                need = {k: 5.0 + (4.75 - res[5.0][i]) * 0.25 / (res[5.25][i] - res[5.0][i]) for i, k in ((0, 'transient'), (1, 'static'))}
                for vs, (mn, st, dv) in res.items():
                    rows.append(dict(parts=parts, load_A_per_port=amps, ports=name, corner=corner, supply_V=vs,
                                     port_min_V=round(mn, 3), port_static_V=round(st, 3), camera_end_static_V=round(dv, 3),
                                     pass_static=st >= 4.75, pass_transient=mn >= 4.75,
                                     supply_needed_static_V=round(need['static'], 3),
                                     supply_needed_transient_V=round(need['transient'], 3)))
                    print(rows[-1], flush=True)
    os.makedirs(f'{HERE}/results', exist_ok=True)
    with open(f'{HERE}/results/ports_{parts}.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, rows[0]); w.writeheader(); w.writerows(rows)
    v = subprocess.run(['ngspice', '-v'], capture_output=True, text=True).stdout
    ver = next(l.strip('* ') for l in v.splitlines() if 'ngspice-' in l)
    json.dump(dict(A, corners=CORNERS, vbus_R_per_port={p: rv.get(p, A['vbus_R_default']) for p in PORTS}, ngspice=ver),
              open(f'{HERE}/results/assumptions_{parts}.json', 'w'), indent=1)

if __name__ == '__main__':
    main()
