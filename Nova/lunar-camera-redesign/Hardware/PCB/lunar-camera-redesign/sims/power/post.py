import numpy as np, glob
for n in ["step_nom_c10","step_hot_c10","step_hot_c47","step_hot_c100","step_hot_c47_ilim600","short_cib","short_head","step_hot_v11","step_nom_v12","short_cib_c1","short_cib_v11","step_hot_v11_c22","step_hot_v11_c47"]:
    a=np.loadtxt(n+".dat"); t=a[:,0]; vh,ip,vp,il,ca,cb,ilh=[a[:,1+2*i] for i in range(7)]
    pre=(t>5.5e-3)&(t<6e-3); st=(t>6e-3)&(t<9e-3); up=t<4e-3
    ilim=0.6 if "ilim600" in n else 0.4
    if n.startswith("step"):
        sat=np.sum(np.diff(t)[(np.abs(ip[1:])>0.98*ilim)&(t[1:]<6e-3)])
        print(f"{n:22s} Vhead settled@1.2W {vh[pre].mean():.2f} V, min on step to 2.2W {vh[st].min():.2f} V, peak after release {vh[t>9e-3].max():.2f} V | "
              f"startup: I_pk {ip[up].max()*1e3:.0f} mA, time at limit {sat*1e3:.2f} ms, Vhead max {vh[up].max():.2f} V, reaches 6 V at {t[np.argmax(vh>6)]*1e3:.2f} ms | "
              f"I@2.2W {ip[(t>8.5e-3)&(t<9e-3)].mean()*1e3:.0f} mA | VPoC step {1e3*(vp[pre].mean()-vp[st].min()):.0f} mV")
        # noise seen at the 50-ohm SerDes pin: coax node through 33 nF / 50 ohm high-pass
        tu=np.arange(5.5e-3,9.5e-3,0.2e-6); x=np.interp(tu,t,ca); tau=50*33e-9; al=tau/(tau+0.2e-6); y=np.zeros_like(x)
        for k in range(1,len(x)): y[k]=al*(y[k-1]+x[k]-x[k-1])
        print(f"{'':22s} coax-node -> SerDes pin transient through 33nF/50ohm: {1e3*(y.max()-y.min()):.2f} mVpp")
    else:
        f=t>6e-3
        print(f"{n:22s} I_protector pk {ip[f].max()*1e3:.0f} mA, L1(CIB) pk {np.abs(il[f]).max()*1e3:.0f} mA, head L pk {np.abs(ilh[f]).max()*1e3:.0f} mA, coax-node min {min(ca[f].min(),cb[f].min()):.2f} V, head min {vh[f].min():.2f} V, "
              f"protector dissipation {((9-vp)*ip)[t>10e-3].mean():.2f} W while limiting")
