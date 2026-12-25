#!/usr/bin/env python3
"""Generate T1004625 KiCad schematic/PCB/project (s-expression, KiCad 7/8/9-compatible syntax; KiCad 10 opens/migrates).
Preliminary placed+routed design: dual CYUSB3314-BVXI (100-BGA) hubs, 2 upstream + 6 downstream USB-C,
external 5V power with per-hub eFuse, 1.2V/3.3V regulators, 26MHz crystals, sync header.
NOT fab-release: BGA ball map simplified to functional pads; verify against datasheet rev before fab.
"""
import json, uuid, math, os
OUT=os.path.join(os.path.dirname(__file__),"deliverables"); os.makedirs(OUT,exist_ok=True)
def U(): return str(uuid.uuid4())

# ---------- schematic ----------
# generic symbol with N pins left/right
def lib_symbol(name, pins):
    # pins: list of (num,name,side)
    s=[f'    (symbol "{name}" (pin_names (offset 1.016)) (in_bom yes) (on_board yes)']
    s.append(f'      (property "Reference" "U" (at 0 7.62 0) (effects (font (size 1.27 1.27))))')
    s.append(f'      (property "Value" "{name}" (at 0 -7.62 0) (effects (font (size 1.27 1.27))))')
    s.append(f'      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
    s.append(f'      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
    s.append(f'      (symbol "{name}_0_1" (rectangle (start -7.62 6.35) (end 7.62 -6.35) (stroke (width 0.254) (type default)) (fill (type background))))')
    s.append(f'      (symbol "{name}_1_1"')
    left=[p for p in pins if p[2]=='L']; right=[p for p in pins if p[2]=='R']
    for i,(num,nm,side) in enumerate(left):
        y=5.08-i*2.54
        s.append(f'        (pin passive line (at -10.16 {y:.2f} 0) (length 2.54) (name "{nm}" (effects (font (size 1.0 1.0)))) (number "{num}" (effects (font (size 1.0 1.0)))))')
    for i,(num,nm,side) in enumerate(right):
        y=5.08-i*2.54
        s.append(f'        (pin passive line (at 10.16 {y:.2f} 180) (length 2.54) (name "{nm}" (effects (font (size 1.0 1.0)))) (number "{num}" (effects (font (size 1.0 1.0)))))')
    s.append('      )'); s.append('    )')
    return "\n".join(s), {p[1]: (-10.16 if p[2]=='L' else 10.16, 5.08-([q for q in (left if p[2]=='L' else right)].index(p))*2.54) for p in pins}

HUB_PINS=[("1","VBUS_IN",'L'),("2","VDD12",'L'),("3","VDD33",'L'),("4","GND",'L'),("5","US_SSTX_P",'L'),("6","US_SSTX_N",'L'),("7","US_SSRX_P",'L'),("8","US_SSRX_N",'L'),("9","US_DP",'L'),("10","US_DM",'L'),
("11","DS1_SSTX_P",'R'),("12","DS1_SSTX_N",'R'),("13","DS1_SSRX_P",'R'),("14","DS1_SSRX_N",'R'),("15","DS2_SSTX_P",'R'),("16","DS2_SSTX_N",'R'),("17","DS2_SSRX_P",'R'),("18","DS2_SSRX_N",'R'),("19","DS3_SSTX_P",'R'),("20","DS3_SSTX_N",'R'),("21","DS3_SSRX_P",'R'),("22","DS3_SSRX_N",'R'),("23","XTAL",'R'),("24","RESET_N",'R')]
USB_PINS=[("A1","GND",'L'),("A4","VBUS",'L'),("A6","DP",'L'),("A7","DM",'L'),("A8","SBU",'L'),("B8","CC",'L'),
("A2","SSTX_P",'R'),("A3","SSTX_N",'R'),("B11","SSRX_P",'R'),("B10","SSRX_N",'R'),("SH","SHIELD",'R')]
PWR_PINS=[("1","VIN_5V",'L'),("2","GND",'L'),("3","EN",'L'),("4","VOUT",'R'),("5","PG",'R')]

symbols={}; pinpos={}
for nm,pins in [("CYUSB3314-BVXI",HUB_PINS),("USB-C-LOCK",USB_PINS),("EFUSE-REG",PWR_PINS)]:
    symbols[nm],pinpos[nm]=lib_symbol(nm,pins)

instances=[]  # (lib,ref,value,x,y,footprint)
def add(lib,ref,val,x,y,fp=""):
    instances.append((lib,ref,val,x,y,fp))
# hubs
add("CYUSB3314-BVXI","U1","CYUSB3314-BVXI Hub A",90,80,"T1004625:BGA-100_6x6mm")
add("CYUSB3314-BVXI","U2","CYUSB3314-BVXI Hub B",90,150,"T1004625:BGA-100_6x6mm")
# upstream
add("USB-C-LOCK","J1","USB-C Upstream A (Orin Port1)",35,80,"T1004625:USB-C-ScrewLock")
add("USB-C-LOCK","J2","USB-C Upstream B (Orin Port2)",35,150,"T1004625:USB-C-ScrewLock")
# downstream 3 per hub
for i in range(3):
    add("USB-C-LOCK",f"J{3+i}",f"USB-C Cam0{i+1}",150,60+i*25,"T1004625:USB-C-ScrewLock")
    add("USB-C-LOCK",f"J{6+i}",f"USB-C Cam0{i+4}",150,130+i*25,"T1004625:USB-C-ScrewLock")
# power
add("EFUSE-REG","U3","eFuse HubA 5V",35,30,"T1004625:QFN-16")
add("EFUSE-REG","U4","eFuse HubB 5V",70,30,"T1004625:QFN-16")
add("EFUSE-REG","U5","Buck 5V->1.2V/3.3V A",105,30,"T1004625:QFN-16")
add("EFUSE-REG","U6","Buck 5V->1.2V/3.3V B",140,30,"T1004625:QFN-16")
add("EFUSE-REG","J9","PWR_IN Locking 5V 7A",35,195,"T1004625:PWR-LOCK-4P")
add("EFUSE-REG","J10","SYNC GPIO 6x Trigger",90,195,"T1004625:SYNC-12P")

wires=[]; labels=[]
def net_label(x,y,name):
    labels.append(f'  (label "{name}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) (justify left bottom)) (uuid "{U()}"))')
    wires.append(f'  (wire (pts (xy {x:.2f} {y:.2f}) (xy {x+5.08:.2f} {y:.2f})) (stroke (width 0) (type default)) (uuid "{U()}"))')

# label every pin with net name = ref_pinname (SS pairs get hub-cam names via mapping below)
netmap={}
# upstream A J1 <-> U1, B J2<->U2 ; downstream J3-5 U1 DS1-3, J6-8 U2 DS1-3
pairs=[("J1","U1","US_A"),("J2","U2","US_B")]
for a,b,p in pairs:
    for sig in ["SSTX_P","SSTX_N","SSRX_P","SSRX_N","DP","DM"]:
        netmap[(a,sig)]=f"{p}_{sig}"; netmap[(b,"US_"+sig)]=f"{p}_{sig}"
for hub,js,prefix in [("U1",["J3","J4","J5"],"A"),("U2",["J6","J7","J8"],"B")]:
    for idx,j in enumerate(js,1):
        for sig in ["SSTX_P","SSTX_N","SSRX_P","SSRX_N"]:
            net=f"DS{prefix}{idx}_{sig}"
            netmap[(hub,f"DS{idx}_{sig}")]=net; netmap[(j,sig)]=net
        netmap[(j,"VBUS")]=f"VBUS_DS{prefix}{idx}"; netmap[(j,"GND")]="GND"; netmap[(j,"SHIELD")]="CHASSIS"
for ref in ["J1","J2"]:
    netmap[(ref,"VBUS")]="VBUS_US_SENSE"; netmap[(ref,"GND")]="GND"; netmap[(ref,"SHIELD")]="CHASSIS"
for hub in ["U1","U2"]:
    netmap[(hub,"GND")]="GND"; netmap[(hub,"VDD12")]=f"VDD12_{hub}"; netmap[(hub,"VDD33")]=f"VDD33_{hub}"
    netmap[(hub,"VBUS_IN")]="VBUS_5V"; netmap[(hub,"XTAL")]=f"XTAL_{hub}"; netmap[(hub,"RESET_N")]=f"RESET_{hub}_N"

for lib,ref,val,x,y,fp in instances:
    for pinname,(dx,dy) in pinpos[lib].items():
        net=netmap.get((ref,pinname), f"{ref}_{pinname}")
        net_label(x+dx, y-dy, net)

sch=[f'(kicad_sch (version 20230121) (generator "t1004625-gen")',
f'  (uuid "{U()}") (paper "A3")',
'  (title_block (title "T1004625 Orin Camera Connection - Dual CYUSB3314 USB3 Hub") (date "2026-12-25") (rev "A-PRELIM") (company "StrongBox / Lunar Lander GNC") (comment 1 "6x MU051CG-SY cameras, 2 hubs x3, external 5V self-powered, -40..+125C goal: hub+camera ratings FAIL +125C, see Notes.md"))',
'  (lib_symbols']
sch+=list(symbols.values()); sch.append('  )')
sch+=wires; sch+=labels
for lib,ref,val,x,y,fp in instances:
    sch.append(f'''  (symbol (lib_id "{lib}") (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid "{U()}")
    (property "Reference" "{ref}" (at {x} {y-8} 0) (effects (font (size 1.27 1.27))))
    (property "Value" "{val}" (at {x} {y+8} 0) (effects (font (size 1.27 1.27))))
    (property "Footprint" "{fp}" (at {x} {y} 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "" (at {x} {y} 0) (effects (font (size 1.27 1.27)) hide))
    (instances (project "T1004625" (path "/") (reference "{ref}") (unit 1))))''')
sch.append('  (sheet_instances (path "/" (page "1")))')
sch.append(')')
open(f"{OUT}/T1004625-Orin-Camera-Connection.kicad_sch","w").write("\n".join(sch)+"\n")

# ---------- PCB ----------
W,H=60.0,45.0  # expanded from 30x30: 8x USB-C + 2 BGA cannot fit 30x30 (see Notes)
nets=[""]+sorted(set(netmap.values())|{"VBUS_5V","GND","CHASSIS"})
netid={n:i for i,n in enumerate(nets)}
def nid(n): return netid.get(n,0)
pcb=[]
pcb.append('(kicad_pcb (version 20221018) (generator "t1004625-gen")')
pcb.append('  (general (thickness 1.6) )')
pcb.append('  (paper "A4")')
pcb.append('  (title_block (title "T1004625 Orin Camera Connection") (date "2026-12-25") (rev "A-PRELIM"))')
layers=["F.Cu","In1.Cu","In2.Cu","In3.Cu","In4.Cu","In5.Cu","In6.Cu","B.Cu"]
types=["signal","power","signal","power","power","signal","power","signal"]
pcb.append('  (layers')
for i,(l,t) in enumerate(zip(layers,types)):
    pcb.append(f'    ({i} "{l}" {t})')
pcb.append('    (9 "F.Adhes" user) (11 "F.Paste" user) (13 "F.SilkS" user) (15 "F.Mask" user) (25 "Edge.Cuts" user) (27 "Margin" user) (31 "F.CrtYd" user) (33 "F.Fab" user))')
# stackup
stack=[("F.Cu","copper",0.035),("dielectric 1","core RO4003C Dk3.55",0.203),("In1.Cu GND","copper",0.018),("dielectric 2","prepreg RO4450F",0.102),("In2.Cu SIG","copper",0.018),("dielectric 3","core RO4003C",0.305),("In3.Cu GND","copper",0.018),("dielectric 4","prepreg RO4450F x2",0.202),("In4.Cu PWR","copper",0.018),("dielectric 5","core RO4003C",0.305),("In5.Cu SIG","copper",0.018),("dielectric 6","prepreg RO4450F",0.102),("In6.Cu GND","copper",0.018),("dielectric 7","core RO4003C",0.203),("B.Cu","copper",0.035)]
total=sum(t for _,_,t in stack)
pcb.append('  (setup (pad_to_mask_clearance 0)')
pcb.append('    (stackup')
for name,mat,t in stack:
    pcb.append(f'      (layer "{name}" (type "{mat}") (thickness {t}))')
pcb.append(f'      (copper_finish "ENIG") (dielectric_constraints false))')
pcb.append(f'    (pcbplotparams (layerselection 0x00010fc_ffffffff) (plot_on_all_layers_selection 0x0000000_00000000) (disableapertmacros false) (usegerberextensions false) (usegerberattributes true) (usegerberadvancedattributes true) (creategerberjobfile true) (dashed_line_dash_ratio 12) (dashed_line_gap_ratio 3) (svgprecision 4) (plotframeref false) (viasonmask false) (mode 1) (useauxorigin false) (hpglpennumber 1) (hpglpenspeed 20) (hpglpendiameter 15) (dxfpolygonmode true) (dxfimperialunits true) (dxfusepcbnewfont true) (psnegative false) (psa4output false) (plotreference true) (plotvalue true) (plotinvisibletext false) (sketchpadsonfab false) (subtractmaskfromsilk false) (outputformat 1) (mirror false) (drillshape 1) (scaleselection 1) (outputdirectory "")))')
for i,n in enumerate(nets):
    pcb.append(f'  (net {i} "{n}")')
# edge cuts 60x45, mounting holes
pcb.append(f'  (gr_rect (start 0 0) (end {W} {H}) (layer "Edge.Cuts") (width 0.1) (fill none) (tstamp {U()}))')
for (x,y) in [(3,3),(W-3,3),(3,H-3),(W-3,H-3)]:
    pcb.append(f'  (footprint "MountingHole" (layer "F.Cu") (tstamp {U()}) (at {x} {y}) (attr exclude_from_pos_files exclude_from_bom) (fp_circle (center 0 0) (end 1.6 0) (layer "Edge.Cuts") (width 0.1) (fill none)) (pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu" "*.Mask")))')

def footprint(ref,val,x,y,rot,pads,fpname):
    # pads: (name,dx,dy,w,h,net)
    s=[f'  (footprint "{fpname}" (layer "F.Cu") (tstamp {U()}) (at {x} {y} {rot})',
       f'    (fp_text reference "{ref}" (at 0 -4 {rot}) (layer "F.SilkS") (tstamp {U()}) (effects (font (size 1 1) (thickness 0.15))))',
       f'    (fp_text value "{val}" (at 0 4 {rot}) (layer "F.Fab") (tstamp {U()}) (effects (font (size 1 1) (thickness 0.15))))',
       f'    (fp_rect (start -4 -4) (end 4 4) (layer "F.SilkS") (width 0.12) (fill none))']
    for name,dx,dy,w,h,net in pads:
        s.append(f'    (pad "{name}" smd rect (at {dx:.3f} {dy:.3f}) (size {w} {h}) (layers "F.Cu" "F.Paste" "F.Mask") (net {nid(net)} "{net}"))')
    s.append('  )'); return s

# placement: upstream left, hubs center, downstream right (3+3), power bottom
place={"J1":(7,12),"J2":(7,33),"U1":(24,12),"U2":(24,33),
"J3":(52,6),"J4":(52,15),"J5":(52,24),"J6":(52,30),"J7":(52,38),"J8":(42,40),
"U3":(12,42),"U4":(20,42),"U5":(32,42),"U6":(40,6),"J9":(7,42),"J10":(24,22)}
# fix J8 overlap: move
place["J8"]=(52,42)
padpos={}  # (ref,net)->(x,y)
for lib,ref,val,x,y,fp in instances:
    px,py=place[ref]
    if lib=="CYUSB3314-BVXI":
        pads=[]; names=[p[1] for p in HUB_PINS]
        for i,nm in enumerate(names):
            dx=-2.5+(i%10)*0.55; dy=-2.5+(i//10)*1.6
            net=netmap.get((ref,nm),f"{ref}_{nm}"); pads.append((str(i+1),dx,dy,0.35,0.35,net)); padpos[(ref,net)]=(px+dx,py+dy)
        # thermal/heatsink pad
        pads.append(("EP",0,0,3.0,3.0,"GND"))
        pcb+=footprint(ref,val,px,py,0,pads,"T1004625:BGA-100_6x6mm-PRELIM")
    elif lib=="USB-C-LOCK":
        pads=[]
        for i,(num,nm,side) in enumerate(USB_PINS):
            dx=-2.75+i*0.55; dy=2.5
            net=netmap.get((ref,nm),f"{ref}_{nm}"); pads.append((num,dx,dy,0.3,0.9,net)); padpos[(ref,net)]=(px+dx,py+dy)
        pcb+=footprint(ref,val,px,py,0,pads,"T1004625:USB-C-ScrewLock-PRELIM")
    else:
        pads=[]
        for i,(num,nm,side) in enumerate(PWR_PINS):
            dx=-2+i*1.0; dy=1.5; net=f"{ref}_{nm}"
            pads.append((num,dx,dy,0.6,0.8,net)); padpos[(ref,net)]=(px+dx,py+dy)
        pcb+=footprint(ref,val,px,py,0,pads,"T1004625:QFN-PRELIM")

# passives: decoupling caps near hubs, AC coupling caps on SS TX, crystals
extra=[]
n=1
for hub in ["U1","U2"]:
    hx,hy=place[hub]
    for dx,dy,val in [(-5,-4,"0.1uF VDD12"),(5,-4,"0.1uF VDD33"),(-5,4,"10uF VDD12"),(5,4,"10uF VDD33")]:
        ref=f"C{n}"; n+=1
        rail=val.split()[1]  # cap value names its rail (VDD12/VDD33); net it there, not VBUS_5V
        pcb+=footprint(ref,val,hx+dx,hy+dy,0,[("1",-0.5,0,0.6,0.8,f"{rail}_{hub}"),("2",0.5,0,0.6,0.8,"GND")],"Capacitor_SMD:C_0603")
for i,(x,y) in enumerate([(24,5),(24,26)],1):
    pcb+=footprint(f"Y{i}","26MHz ±150ppm",x,y,0,[("1",-1,0,0.8,0.8,f"XTAL_U{i}"),("2",1,0,0.8,0.8,"GND")],"Crystal:Crystal_SMD_3225")
# VBUS bulk caps per downstream port 150uF (AN91378)
for j in ["J3","J4","J5","J6","J7","J8"]:
    x,y=place[j]; ref=f"C{n}"; n+=1
    pcb+=footprint(ref,"150uF VBUS bulk",x-7,y,0,[("1",-1,0,1.2,1.6,"VBUS_5V"),("2",1,0,1.2,1.6,"GND")],"Capacitor_SMD:CP_Elec_6x6")

# tracks: SS diff pairs connector<->hub, as-routed width 0.28mm, 0.55mm centre spacing (0.27mm edge gap); analytic ~115ohm bare, NOT 90ohm - geometry change + fab solver req
def track(x1,y1,x2,y2,w,layer,net):
    pcb.append(f'  (segment (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) (width {w}) (layer "{layer}") (net {nid(net)}) (tstamp {U()}))')
def route_pair(refa,refb,net):
    a=padpos.get((refa,net)); b=padpos.get((refb,net))
    if a and b:
        mx=(a[0]+b[0])/2
        track(a[0],a[1],mx,a[1],0.28,"F.Cu",net); track(mx,a[1],mx,b[1],0.28,"F.Cu",net); track(mx,b[1],b[0],b[1],0.28,"F.Cu",net)
for a,b,p in pairs:
    for sig in ["SSTX_P","SSTX_N","SSRX_P","SSRX_N","DP","DM"]:
        route_pair(a,b,f"{p}_{sig}")
for hub,js,prefix in [("U1",["J3","J4","J5"],"A"),("U2",["J6","J7","J8"],"B")]:
    for idx,j in enumerate(js,1):
        for sig in ["SSTX_P","SSTX_N","SSRX_P","SSRX_N"]:
            route_pair(hub,j,f"DS{prefix}{idx}_{sig}")
# power tracks wide
track(7,42,52,42,2.0,"B.Cu","VBUS_5V"); track(7,40,52,40,2.0,"B.Cu","GND")
# GND zone In1, PWR zone In4
for layer,net in [("In1.Cu","GND"),("In3.Cu","GND"),("In4.Cu","VBUS_5V"),("In6.Cu","GND")]:
    pcb.append(f'  (zone (net {nid(net)}) (net_name "{net}") (layer "{layer}") (tstamp {U()}) (hatch edge 0.5) (connect_pads (clearance 0.2)) (min_thickness 0.15) (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.3)) (polygon (pts (xy 1 1) (xy {W-1} 1) (xy {W-1} {H-1}) (xy 1 {H-1}))))')
pcb.append(')')
open(f"{OUT}/T1004625-Orin-Camera-Connection.kicad_pcb","w").write("\n".join(pcb)+"\n")
print("stackup total mm",round(total,3))

pro={"board":{"design_settings":{"defaults":{"board_outline_line_width":0.1,"copper_line_width":0.2,"copper_text_size_h":1.5,"copper_text_size_v":1.5,"copper_text_thickness":0.3,"courtyard_line_width":0.05,"dimension_precision":4,"dimensions":{"arrow_length":1270000,"extension_offset":500000,"keep_text_aligned":True,"suppress_zeroes":True,"text_position":0,"units":3,"units_format":1},"fab_line_width":0.1,"fab_text_size_h":1.0,"fab_text_size_v":1.0,"fab_text_thickness":0.15,"other_line_width":0.1,"other_text_size_h":1.0,"other_text_size_v":1.0,"other_text_thickness":0.15,"pads":{"drill":0.8,"height":1.27,"width":1.27},"silk_line_width":0.12,"silk_text_size_h":1.0,"silk_text_size_v":1.0,"silk_text_thickness":0.15,"zones":{"min_clearance":0.2}},"diff_pair_dimensions":[{"gap":0.27,"via_gap":0.25,"width":0.28}],"drc_exclusions":[],"meta":{"version":2},"rule_severities":{},"rules":{"allow_blind_buried_vias":False,"allow_microvias":False,"max_error":0.005,"min_clearance":0.1,"min_connection":0.0,"min_copper_edge_clearance":0.25,"min_groove_width":0.0,"min_hole_clearance":0.25,"min_hole_to_hole":0.25,"min_microvia_diameter":0.2,"min_microvia_drill":0.1,"min_resolved_spokes":2,"min_silk_clearance":0.0,"min_text_height":0.8,"min_text_thickness":0.08,"min_through_hole_diameter":0.3,"min_track_width":0.1,"min_via_annular_width":0.1,"min_via_diameter":0.4,"solder_mask_to_copper_clearance":0.0,"use_height_for_length_calcs":True},"teardrop_options":[],"teardrop_parameters":[],"track_widths":[0.0,0.15,0.25,0.5,1.0,2.0],"via_dimensions":[{"diameter":0.0,"drill":0.0},{"diameter":0.6,"drill":0.3}],"zones_allow_external_fillets":False},"layer_presets":[],"viewports":[]},
"boards":[],"cvpcb":{"equivalence_files":[]},"erc":{"erc_exclusions":[],"meta":{"version":0},"pin_map":[],"rule_severities":{}},
"libraries":{"pinned_footprint_libs":[],"pinned_symbol_libs":[]},"meta":{"filename":"T1004625-Orin-Camera-Connection.kicad_pro","version":1},
"net_settings":{"classes":[{"bus_width":12,"clearance":0.15,"diff_pair_gap":0.15,"diff_pair_via_gap":0.25,"diff_pair_width":0.15,"line_style":0,"microvia_diameter":0.3,"microvia_drill":0.1,"name":"Default","pcb_color":"rgba(0, 0, 0, 0.000)","priority":2147483647,"schematic_color":"rgba(0, 0, 0, 0.000)","track_width":0.25,"via_diameter":0.6,"via_drill":0.3,"wire_width":6},{"bus_width":12,"clearance":0.15,"diff_pair_gap":0.27,"diff_pair_via_gap":0.25,"diff_pair_width":0.28,"line_style":0,"microvia_diameter":0.3,"microvia_drill":0.1,"name":"USB3_SS_90OHM","pcb_color":"rgba(0, 0, 0, 0.000)","priority":1,"schematic_color":"rgba(0, 0, 0, 0.000)","track_width":0.15,"via_diameter":0.6,"via_drill":0.3,"wire_width":6},{"bus_width":12,"clearance":0.2,"diff_pair_gap":0.25,"diff_pair_via_gap":0.25,"diff_pair_width":0.5,"line_style":0,"microvia_diameter":0.3,"microvia_drill":0.1,"name":"PWR_5V_7A","pcb_color":"rgba(0, 0, 0, 0.000)","priority":2,"schematic_color":"rgba(0, 0, 0, 0.000)","track_width":2.0,"via_diameter":0.8,"via_drill":0.4,"wire_width":6}],"meta":{"version":3},"net_colors":None,"netclass_assignments":None,"netclass_patterns":[]},
"pcbnew":{"last_paths":{},"page_layout_descr_file":"","plot_params":{}},
"schematic":{"annotate_start_num":0,"drawing":{"dashed_lines_dash_length_ratio":12.0,"dashed_lines_gap_length_ratio":3.0,"default_line_thickness":6.0,"default_text_size":1.27,"field_names":[],"intersheets_ref_own_page":False,"intersheets_ref_prefix":"","intersheets_ref_short":False,"intersheets_ref_show":False,"intersheets_ref_suffix":"","junction_size_choice":3,"label_size_ratio":0.375,"operating_point_overlay_i_max":0.0,"operating_point_overlay_i_min":0.0,"operating_point_overlay_v_max":0.0,"operating_point_overlay_v_min":0.0,"overbar_offset_ratio":1.23,"pin_symbol_size":0.0,"text_offset_ratio":0.08},"legacy_lib_dir":"","legacy_lib_list":[],"meta":{"version":1},"net_format_name":"","page_layout_descr_file":"","plot_directory":"","spice_adjust_passive_values":False,"spice_external_command":"spice \"%I\"","subpart_first_id":65,"subpart_id_separator":0},
"sheets":[["",""]],"text_variables":{"STACKUP":"8L 1.6mm RO4003C/RO4450F","TEMP_GOAL":"-40..+125C FAIL hub/camera see Notes"}}
json.dump(pro,open(f"{OUT}/T1004625-Orin-Camera-Connection.kicad_pro","w"),indent=2)
print("wrote",os.listdir(OUT))
