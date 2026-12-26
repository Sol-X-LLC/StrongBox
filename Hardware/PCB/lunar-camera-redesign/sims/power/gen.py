"""PoC power-chain transient decks. 9 V PoC rail -> protector (limit + 0.5 ms soft start) -> CIB PoC filter -> 3 m RG316 -> head filter -> head regulator (constant power)."""
def filt(p,a,b,rk):
    # a = supply side, b = coax side
    s=(f"Rc{p} {a} {p}1 {0.35*rk}\nL2{p} {p}1 {p}2 4.7u\nRp2{p} {p}1 {p}2 2k\n"
       f"Rd{p} {p}2 {p}3 {0.288*rk}\nL1{p} {p}3 {p}4 10u\nRp1{p} {p}3 {p}4 4.02k\n"
       f"Rf{p} {p}4 {p}5 {1.5*rk}\nLf{p} {p}5 {b} 3.6u\nRpf{p} {p}5 {b} 5.4k\n")
    return s
def deck(name,cin=10e-6,ilim=0.40,rk=1.0,p0=1.2,p1=2.2,short=None,v=9.0,tend=12e-3,cvpoc=10e-6):
    d=f"""* {name}
Vrail rail 0 PWL(0 0 0.5m {v})
* protector: Ron 0.3 ohm, saturating at ILIM
Vsense rail pin 0
Bprot pin vpoc I = {ilim}*tanh((v(pin)-v(vpoc))/(0.3*{ilim}))
Cv vpoc cvr {cvpoc}
Rcv cvr 0 0.01
"""
    d+=filt("c","vpoc","coaxA",rk)
    d+=f"Rx1 coaxA x1 {(0.277+0.03)*3*rk}\nLx x1 coaxB 0.75u\nCx coaxB 0 300p\n"
    d+=filt("h","vhead","coaxB",rk)
    d+=f"Ch vhead chr {cin}\nResr chr 0 0.02\n"
    d+=f"Vp p 0 PWL(0 {p0} 6m {p0} 6.001m {p1} 9m {p1} 9.001m {p0})\n"
    d+="Bload vhead 0 I = (v(p)/max(v(vhead),3))*0.5*(1+tanh((v(vhead)-5)/0.1))\n"
    if short:
        d+=f"Vg g 0 PWL(0 0 6m 0 6.0001m 1)\nSsh {short} 0 g 0 sw\n.model sw SW(Ron=0.02 Roff=10Meg Vt=0.5 Vh=0.1)\n"
    d+=f""".options method=gear reltol=1e-4
.control
tran 1u {tend} 0 0.5u
wrdata {name}.dat v(vhead) i(Vsense) v(vpoc) i(L1c) v(coaxA) v(coaxB) i(L1h)
.endc
.end
"""
    open(name+".cir","w").write(d)
deck("step_nom_c10")
deck("step_hot_c10",rk=1.4)
deck("step_hot_c47",rk=1.4,cin=47e-6)
deck("step_hot_c100",rk=1.4,cin=100e-6)
deck("step_hot_c47_ilim600",rk=1.4,cin=47e-6,ilim=0.6)
deck("short_cib",short="coaxA")
deck("short_head",short="vhead")
# iteration 2: PoC rail fed from the 12 V input (11.4 V worst case), head input cap 10 uF
deck("step_hot_v11",rk=1.4,v=11.4)
deck("step_nom_v12",v=12.0)
deck("short_cib_c1",short="coaxA",v=11.4,cvpoc=1e-6)
deck("short_cib_v11",short="coaxA",v=11.4)
# iteration 3: head input cap for SerDes-pin noise <= 10 mVpp
deck("step_hot_v11_c22",rk=1.4,v=11.4,cin=22e-6)
deck("step_hot_v11_c47",rk=1.4,v=11.4,cin=47e-6)
