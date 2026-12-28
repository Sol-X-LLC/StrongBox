"""Writes ngspice AC decks for the PoC network. Models are fitted approximations (see SIMS.md)."""
import sys
def bead(n,a,b,k=1.0):   # BLM18HE152: 0.5R DCR + L||R||C  (1.5k at 1 GHz)
    return f"Rd{n} {a} {n}m 0.5\nLb{n} {n}m {b} {1.2e-6*k}\nRb{n} {n}m {b} {1800*k}\nCb{n} {n}m {b} 0.08p\n"
def poc(p,tap,nb=3,k=1.0,kl=1.0,cpad=0.05e-12,l2=True):
    s=f"Cpad{p} {tap} 0 {cpad}\n"; prev=tap
    for i in range(nb):
        s+=bead(f"{p}{i}",prev,f"{p}n{i}",k); prev=f"{p}n{i}"
    if l2:   # 4.7uH (SRF 160 MHz) damped by 2k, fills the gap between L1 and the beads
        s+=f"Rl2{p} {prev} {p}m2 0.35\nL2{p} {p}m2 {p}q {4.7e-6*kl}\nCl2{p} {p}m2 {p}q 0.21p\nRd2{p} {p}m2 {p}q 2k\n"; prev=f"{p}q"
    s+=(f"Rl{p} {prev} {p}l 0.288\nL1{p} {p}l {p}v {10e-6*kl}\nRdamp{p} {p}l {p}v 4.02k\nCl{p} {p}l {p}v 2.8p\n"
        f"C1{p} {p}v {p}c1 10u\nResr{p} {p}c1 0 0.01\nC2{p} {p}v 0 10n\n")
    return s
def acc(p,a,b): return f"Lac{p} {a} {p}x 0.4n\nCac{p} {p}x {b} 33n\n"
def twoport(name,body,out,points="dec 200 1Meg 3G"):
    return f"""* {name}
V1 src 0 AC 1
Rs src p1 50
{body}
Rload {out} 0 50
.control
ac {points}
wrdata {name}.dat v(p1) v({out})
.endc
.end
"""
decks={}
for name,kw in (("nom",{}),("derated",dict(k=0.5,kl=0.7)),("onebead",dict(nb=1)),("cpad03",dict(cpad=0.3e-12)),("noL2derated",dict(k=0.5,kl=0.7,l2=False))):
    # one board: serdes pin -> AC cap -> tap(PoC) -> connector shunt C -> coax port
    body=acc("a","p1","t")+poc("a","t",**kw)+"Ccon t 0 0.2p\n"
    decks[f"board_{name}"]=twoport(f"board_{name}",body,"t")
    # both ends with 3 m lossless coax (loss added analytically)
    body=(acc("a","p1","t1")+poc("a","t1",**kw)+"Cc1 t1 0 0.2p\nT1 t1 0 t2 0 Z0=50 TD=14.4n\nCc2 t2 0 0.2p\n"+poc("b","t2",**kw)+acc("b","t2","p2"))
    decks[f"link_{name}"]=twoport(f"link_{name}",body,"p2","lin 20000 1Meg 3G")
    # PoC impedance alone
    decks[f"z_{name}"]=f"* z\nI1 0 t AC 1\n"+poc("a","t",**kw)+f".control\nac dec 200 1Meg 3G\nwrdata z_{name}.dat v(t)\n.endc\n.end\n"
for n,d in decks.items(): open(n+".cir","w").write(d)
