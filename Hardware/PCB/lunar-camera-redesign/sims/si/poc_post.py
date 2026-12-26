import numpy as np
def rd(n): 
    a=np.loadtxt(n+".dat"); return a[:,0], [a[:,1+3*i]+1j*a[:,2+3*i] for i in range((a.shape[1])//3)]
def db(x): return 20*np.log10(np.abs(x)+1e-30)
for case in ("nom","derated","onebead","cpad03","noL2derated"):
    f,(z,)=rd("z_"+case)
    band=(f>=25e6)&(f<=2.1e9); i=np.argmin(np.where(band,np.abs(z),1e12))
    print(f"[{case}] PoC |Z| min over 25 MHz-2.1 GHz = {abs(z[i]):.0f} ohm at {f[i]/1e6:.0f} MHz -> {'PASS' if abs(z[i])>=1000 else 'FAIL'} (>=1k)")
    for kind in ("board","link"):
        f,(vin,vout)=rd(f"{kind}_{case}"); s11=2*vin-1; s21=2*vout
        out=[]
        for lab,lo,hi in (("BC 2-30MHz",2e6,30e6),("FC 0.1-2.1GHz",1e8,2.1e9),("around 2.1GHz",1.9e9,2.2e9)):
            m=(f>=lo)&(f<=hi); out.append(f"{lab}: IL max {-db(s21[m]).min():.2f} dB, RL min {-db(s11[m]).max():.1f} dB")
        print(f"   {kind:5s} "+" | ".join(out))
