#!/usr/bin/env python3
"""Generate the hx3-12-camera-hub schematic (rev 0.4, multi-sheet) programmatically.

Rev 0.4 (2026-12-22): spread from one crowded A2 sheet to 6 pages for human
readability - root sheet with title/notes and sheet boxes, one Power sheet,
and one A2 sheet per HX3 section (A/B/C/D), with wider symbol spacing so
reference/value text, symbol boxes and global-label flags do not overlap.
Connectivity is unchanged: global labels carry nets across sheets.

CYUSB3314 88-QFN pinout transcribed from Infineon HX3 datasheet
001-73643 Rev *W, Table 4 (88-pin QFN). All 88 pins accounted for.
Supporting parts: TPS2553 (TI SLVS841), 24LC128 (Microchip DS21191),
USB 3.0 Type-A/Type-B standard pinouts. Rev 0.3: TBD slots resolved to
PUSB3FR6 ESD, TLV767 LDOs, TPS56637 buck, Wuerth 692221030100 USB-B,
CUI PJ-102AH barrel jack, Bourns SF-1206F500-2 fuse, SMBJ15A TVS.
Custom footprints (hx3hub.pretty) generated below; verify hole/land
patterns against datasheet drawings before fab.
Connectivity is by global labels at pin stubs (draft capture, cleanup later).
"""
import uuid, collections, pathlib

OUT = pathlib.Path(__file__).parent
ROOT_UUID = "11111111-2222-3333-4444-555555555555"
# filename -> (sheet uuid, page number, paper, title)
SHEETS = {
    "hx3-12-camera-hub.kicad_sch": (ROOT_UUID, "1", "A3", "HX3 12-Camera Hub - root"),
    "hx3-power.kicad_sch":         ("22222222-3333-4444-5555-666666666666", "2", "A3", "Power - 12V in, 5V buck"),
    "hx3-section-a.kicad_sch":     ("33333333-4444-5555-6666-777777777777", "3", "A2", "Section A - Orin 1 upstream 1"),
    "hx3-section-b.kicad_sch":     ("44444444-5555-6666-7777-888888888888", "4", "A2", "Section B - Orin 1 upstream 2"),
    "hx3-section-c.kicad_sch":     ("55555555-6666-7777-8888-999999999999", "5", "A2", "Section C - Orin 2 upstream 1"),
    "hx3-section-d.kicad_sch":     ("66666666-7777-8888-9999-aaaaaaaaaaaa", "6", "A2", "Section D - Orin 2 upstream 2"),
}
CURRENT = "hx3-12-camera-hub.kicad_sch"
def U(): return str(uuid.uuid4())
def esc(s): return s.replace('\\','\\\\').replace('"','\\"')

# --- CYUSB3314 pins: number -> (name, type)  [datasheet 001-73643 Table 4]
HX3 = {
1:("DS2_OVRCURR","input"),2:("DS1_AMBER","bidirectional"),3:("DS1_GREEN","bidirectional"),
4:("DS1_LED_SS","bidirectional"),5:("DS2_AMBER","bidirectional"),6:("DS2_GREEN","bidirectional"),
7:("RREF_USB2","passive"),8:("DVDD12","power_in"),9:("AVDD33","power_in"),
10:("US_TXM","output"),11:("US_TXP","output"),12:("DVDD12","power_in"),
13:("US_RXM","input"),14:("US_RXP","input"),15:("AVDD12","power_in"),
16:("DS4_TXP","output"),17:("DS4_TXM","output"),18:("DVDD12","power_in"),
19:("DS4_RXM","input"),20:("DS4_RXP","input"),21:("AVDD12","power_in"),
22:("VBUS_US","power_in"),23:("VBUS_DS","power_in"),24:("VDD_EFUSE","power_in"),
25:("SUSPEND","bidirectional"),26:("DS4_LED_SS","bidirectional"),27:("RESERVED1","input"),
28:("MODE_SEL0","input"),29:("MODE_SEL1","input"),30:("DS4_AMBER","bidirectional"),
31:("US_PWREN","bidirectional"),32:("RREF_SS","passive"),33:("DVDD12","power_in"),
34:("VDD_IO","power_in"),35:("DS4_PWREN","bidirectional"),36:("DS4_OVRCURR","input"),
37:("RESETN","input"),38:("DS1_PWREN","bidirectional"),39:("US_OVRCURR","input"),
40:("I2C_CLK","bidirectional"),41:("I2C_DATA","bidirectional"),42:("DS1_OVRCURR","input"),
43:("DS4_GREEN","bidirectional"),44:("AVDD12","power_in"),45:("DS3_RXP","input"),
46:("DS3_RXM","input"),47:("DVDD12","power_in"),48:("DS3_TXP","output"),
49:("DS3_TXM","output"),50:("GND","power_in"),51:("DS2_TXP","output"),
52:("DS2_TXM","output"),53:("DVDD12","power_in"),54:("DS2_RXM","input"),
55:("DS2_RXP","input"),56:("AVDD12","power_in"),57:("DS1_TXP","output"),
58:("DS1_TXM","output"),59:("DVDD12","power_in"),60:("DS1_RXM","input"),
61:("DS1_RXP","input"),62:("AVDD12","power_in"),63:("DS3_LED_SS","bidirectional"),
64:("DS3_GREEN","bidirectional"),65:("DS3_OVRCURR","input"),66:("VDD_IO","power_in"),
67:("AVDD12","power_in"),68:("XTL_OUT","passive"),69:("XTL_IN","passive"),
70:("AVDD33","power_in"),71:("US_DP","bidirectional"),72:("US_DM","bidirectional"),
73:("DS1_DM","bidirectional"),74:("DS1_DP","bidirectional"),75:("AVDD33","power_in"),
76:("DS2_DP","bidirectional"),77:("DS2_DM","bidirectional"),78:("DS3_DM","bidirectional"),
79:("DS3_DP","bidirectional"),80:("AVDD33","power_in"),81:("DS4_DP","bidirectional"),
82:("DS4_DM","bidirectional"),83:("DVDD12","power_in"),84:("DS2_LED_SS","bidirectional"),
85:("DS3_AMBER","bidirectional"),86:("DS2_PWREN","bidirectional"),87:("DS3_PWREN","bidirectional"),
88:("VDD_IO","power_in"),89:("EP_GND","power_in"),
}
assert sorted(HX3) == list(range(1,90)), "pin table incomplete"

# generic symbol definitions: name -> (refprefix, width_half, [(pinnum,pinname,type,side)], footprint, datasheet)
# side L/R; pins laid out top->bottom in list order per side
SYMS = {}
def defsym(name, ref, halfw, pins, fp="", ds=""):
    SYMS[name] = dict(ref=ref, halfw=halfw, pins=pins, fp=fp, ds=ds)

# HX3: left = US + DS1/DS2 signals + control; right = DS3/DS4 + power (grouped for readability)
left_nums  = [14,13,11,10,71,72,22,39,31, 61,60,57,58,74,73,42,38,4, 55,54,51,52,76,77,1,86,84,
              40,41,37,28,29,68,69,7,32,25,27, 2,3,5,6]
right_nums = [45,46,48,49,79,78,65,87,63, 20,19,16,17,81,82,36,35,26,
              9,70,75,80,34,66,88,15,21,44,56,62,67,8,12,18,33,47,53,59,83,24,23,50,89,85,64,30,43]
assert sorted(left_nums+right_nums) == list(range(1,90))
defsym("CYUSB3314","U",22.86,
       [(str(n),HX3[n][0],HX3[n][1],"L") for n in left_nums]+
       [(str(n),HX3[n][0],HX3[n][1],"R") for n in right_nums],
       "hx3hub:QFN-88-1EP_10x10mm_P0.4mm_EP5.3x5.3mm_ThermalVias",
       "https://www.mouser.ch/datasheet/3/70/1/infineon_hx3_usb_3_0_hub_consumer_industrial_datasheet_en.pdf")

defsym("USB_B_3.0","J",12.7,[
 ("1","VBUS","passive","L"),("2","D-","bidirectional","L"),("3","D+","bidirectional","L"),
 ("4","GND","passive","L"),("5","StdB_SSTX-","passive","R"),("6","StdB_SSTX+","passive","R"),
 ("7","GND_DRAIN","passive","R"),("8","StdB_SSRX-","passive","R"),("9","StdB_SSRX+","passive","R"),
 ("SH","SHIELD","passive","R")],"hx3hub:USB_B_3.0_Wuerth_692221030100_Horizontal",
 "https://www.we-online.com/catalog/datasheet/692221030100.pdf")
defsym("USB_A_3.0","J",12.7,[
 ("1","VBUS","passive","L"),("2","D-","bidirectional","L"),("3","D+","bidirectional","L"),
 ("4","GND","passive","L"),("5","StdA_SSRX-","passive","R"),("6","StdA_SSRX+","passive","R"),
 ("7","GND_DRAIN","passive","R"),("8","StdA_SSTX-","passive","R"),("9","StdA_SSTX+","passive","R"),
 ("SH","SHIELD","passive","R")],"Connector_USB:USB_A_Receptacle_XKB_U231-091N-4BLRA00-S","")
defsym("TPS2553","U",10.16,[
 ("1","IN","power_in","L"),("2","GND","power_in","L"),("3","EN","input","L"),
 ("6","OUT","power_out","R"),("5","ILIM","passive","R"),("4","FAULT","open_collector","R")],
 "Package_TO_SOT_SMD:SOT-23-6","https://www.ti.com/lit/ds/symlink/tps2552.pdf")
defsym("24LC128","U",10.16,[
 ("1","A0","input","L"),("2","A1","input","L"),("3","A2","input","L"),("4","VSS","power_in","L"),
 ("8","VCC","power_in","R"),("7","WP","input","R"),("6","SCL","input","R"),("5","SDA","bidirectional","R")],
 "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm","")
defsym("PUSB3FR6","D",10.16,[
 ("1","CH1","passive","L"),("2","GND","power_in","L"),("3","CH2","passive","L"),("4","CH3","passive","L"),
 ("7","CH6","passive","R"),("6","CH5","passive","R"),("5","CH4","passive","R")],
 "hx3hub:Nexperia_XSON7_SOT1358-1","https://assets.nexperia.cn/documents/outline-drawing/SOT1358-1.pdf")
defsym("TLV767_DRV","U",10.16,[
 ("1","OUT","power_out","L"),("2","FB_SNS","input","L"),("3","GND","power_in","L"),
 ("6","IN","power_in","R"),("5","GND","power_in","R"),("4","EN","input","R"),("7","EP_GND","power_in","R")],
 "Package_SON:WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm","https://www.ti.com/lit/ds/symlink/tlv767.pdf")
defsym("TPS56637","U",12.7,[
 ("1","EN","input","L"),("2","FB","input","L"),("3","AGND","power_in","L"),
 ("4","PG","open_collector","L"),("5","NC","passive","L"),
 ("10","MODE","input","R"),("9","PGND","power_in","R"),("8","VIN","power_in","R"),
 ("7","BOOT","passive","R"),("6","SW","power_out","R")],
 "hx3hub:Texas_RPA0010A_VQFN-HR-10_3x3mm","https://www.ti.com/lit/ds/symlink/tps56637.pdf")
defsym("BARREL_JACK","J",10.16,[
 ("1","TIP","passive","L"),("3","SLEEVE","passive","R"),("2","SW","passive","R")],
 "Connector_BarrelJack:BarrelJack_CUI_PJ-102AH_Horizontal","https://www.mouser.com/datasheet/2/670/pj-102ah-1312852.pdf")
for nm,ref in [("R","R"),("C","C"),("LED","D"),("CRYSTAL","Y"),("FERRITE","FB"),("FUSE","F"),("TVS","D")]:
    defsym(nm,ref,5.08,[("1","1","passive","L"),("2","2","passive","R")],
           {"R":"Resistor_SMD:R_0603_1608Metric","C":"Capacitor_SMD:C_0603_1608Metric",
            "LED":"LED_SMD:LED_0603_1608Metric","CRYSTAL":"Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
            "FERRITE":"Inductor_SMD:L_0603_1608Metric","FUSE":"Fuse:Fuse_1206_3216Metric",
            "TVS":"Diode_SMD:D_SMB"}[nm],"")
defsym("PWR_FLAG","#FLG",2.54,[("1","1","power_out","L")],"","")

def pin_local(sym, pinnum):
    """local (x,y) of pin connection point, y up."""
    s = SYMS[sym]; left=[p for p in s["pins"] if p[3]=="L"]; right=[p for p in s["pins"] if p[3]=="R"]
    n = max(len(left),len(right)); top = (n-1)*2.54/2
    for side, lst in (("L",left),("R",right)):
        for i,p in enumerate(lst):
            if p[0]==str(pinnum):
                return (-s["halfw"] if side=="L" else s["halfw"], top-i*2.54, side)
    raise KeyError((sym,pinnum))

def sym_height(sym):
    s=SYMS[sym]; n=max(sum(1 for p in s["pins"] if p[3]=="L"),sum(1 for p in s["pins"] if p[3]=="R"))
    return max(n*2.54, 7.62)

def lib_symbol_sexpr(name):
    s=SYMS[name]; h=sym_height(name)/2; w=s["halfw"]-2.54
    out=[f'    (symbol "hx3hub:{name}" (pin_names (offset 0.254)) (exclude_from_sim no) (in_bom yes) (on_board yes)']
    for prop,val,dy in [("Reference",s["ref"],h+2.54),("Value",name,-h-2.54),("Footprint",s["fp"],0),("Datasheet",s["ds"],0)]:
        hide = ' (hide yes)' if prop in ("Footprint","Datasheet") else ''
        out.append(f'      (property "{prop}" "{esc(val)}" (at 0 {dy:.2f} 0) (effects (font (size 1.27 1.27)){hide}))')
    out.append(f'      (symbol "{name}_0_1"')
    out.append(f'        (rectangle (start {-w:.2f} {h:.2f}) (end {w:.2f} {-h:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))')
    for num,pname,ptype,side in s["pins"]:
        x,y,_=pin_local(name,num); ang=0 if side=="L" else 180
        out.append(f'        (pin {ptype} line (at {x:.2f} {y:.2f} {ang}) (length 2.54) '
                   f'(name "{esc(pname)}" (effects (font (size 1.016 1.016)))) '
                   f'(number "{num}" (effects (font (size 1.016 1.016)))))')
    out.append('      )'); out.append('    )')
    return "\n".join(out)

# ---------------- placement engine ----------------
items_by_sheet={name: [] for name in SHEETS}
counters=collections.Counter(); placed=[]
def items():
    return items_by_sheet[CURRENT]
def sheet_path():
    return "/" + ROOT_UUID if CURRENT == "hx3-12-camera-hub.kicad_sch" else f"/{ROOT_UUID}/{SHEETS[CURRENT][0]}"

def nextref(sym):
    p=SYMS[sym]["ref"]; counters[p]+=1
    return f"{p}{counters[p]}" if p!="#FLG" else f"#FLG{counters[p]:02d}"

def place(sym, value, x, y, nets, footprint=None, ref=None):
    """nets: dict pinnum -> net name or None for no-connect. All pins must be listed."""
    ref = ref or nextref(sym)
    s=SYMS[sym]
    assert set(map(str,nets))==set(p[0] for p in s["pins"]), (sym,ref,set(p[0] for p in s["pins"])^set(map(str,nets)))
    h=sym_height(sym)/2
    fp = footprint if footprint is not None else s["fp"]
    o=[f'  (symbol (lib_id "hx3hub:{sym}") (at {x:.2f} {y:.2f} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{U()}")']
    o.append(f'    (property "Reference" "{ref}" (at {x:.2f} {y-h-2.54:.2f} 0) (effects (font (size 1.27 1.27))))')
    o.append(f'    (property "Value" "{esc(value)}" (at {x:.2f} {y+h+2.54:.2f} 0) (effects (font (size 1.27 1.27))))')
    o.append(f'    (property "Footprint" "{esc(fp)}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) (hide yes)))')
    o.append(f'    (property "Datasheet" "{esc(s["ds"])}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) (hide yes)))')
    for p in s["pins"]:
        o.append(f'    (pin "{p[0]}" (uuid "{U()}"))')
    o.append(f'    (instances (project "hx3-12-camera-hub" (path "{sheet_path()}" (reference "{ref}") (unit 1))))')
    o.append('  )')
    items().append("\n".join(o)); placed.append((ref,sym,value))
    for num,net in nets.items():
        px,py,side = pin_local(sym,num)
        sx, sy = x+px, y-py
        if net is None:
            items().append(f'  (no_connect (at {sx:.2f} {sy:.2f}) (uuid "{U()}"))')
        else:
            ex = sx-3.81 if side=="L" else sx+3.81
            items().append(f'  (wire (pts (xy {sx:.2f} {sy:.2f}) (xy {ex:.2f} {sy:.2f})) (stroke (width 0) (type default)) (uuid "{U()}"))')
            ang = 180 if side=="L" else 0; just = "right" if side=="L" else "left"
            items().append(f'  (global_label "{esc(net)}" (shape bidirectional) (at {ex:.2f} {sy:.2f} {ang}) (fields_autoplaced yes) '
                         f'(effects (font (size 1.016 1.016)) (justify {just})) (uuid "{U()}") '
                         f'(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {ex:.2f} {sy:.2f} 0) (effects (font (size 1.016 1.016)) (hide yes))))')
    return ref

def text(t,x,y,size=2.0):
    items().append(f'  (text "{esc(t)}" (exclude_from_sim no) (at {x:.2f} {y:.2f} 0) '
                 f'(effects (font (size {size} {size})) (justify left bottom)) (uuid "{U()}"))')

# peripheral grid allocator per section
class Grid:
    def __init__(self,x0,y0,cols=5,dx=76.2,dy=17.78,rows_per_col=20):
        self.x0,self.y0,self.cols,self.dx,self.dy=x0,y0,cols,dx,dy; self.i=0
        self.rows_per_col=rows_per_col
    def next(self,rows=1):
        col=self.i//self.rows_per_col; row=self.i%self.rows_per_col
        x=self.x0+col*self.dx; y=self.y0+row*self.dy
        self.i+=rows
        return x,y

def two_pin(sym,value,grid,net1,net2,fp=None):
    x,y=grid.next(); return place(sym,value,x,y,{"1":net1,"2":net2},footprint=fp)
def multi(sym,value,grid,nets,rows=2,fp=None,ref=None):
    x,y=grid.next(rows); y+= (rows-1)*3.81
    return place(sym,value,x,y,nets,footprint=fp,ref=ref)

# ---------------- root sheet: title, notes, sheet boxes ----------------
CURRENT = "hx3-12-camera-hub.kicad_sch"
text("HX3 12-CAMERA HUB rev 0.4 - 6 pages: root, Power, Sections A/B/C/D.",15.24,17.78,2.54)
text("TBD parts/footprints selected 2026-12-19. Connectivity by global labels across sheets.",15.24,25.40,1.78)
text("4x CYUSB3314 sections A/B/C/D, 3 FX2 cameras used per section (DS4 spare),",15.24,33.02,1.78)
text("2 upstream links per AGX Orin (A+B=Orin1, C+D=Orin2).",15.24,38.10,1.78)
text("Config: MODE_SEL[1:0]=01 I2C-master EEPROM (24LC128 @0x51); PIN_STRAP not enabled,",15.24,45.72,1.78)
text("EEPROM (Blaster Plus) sets individual PWREN active-HIGH, OVRCURR active-LOW,",15.24,50.80,1.78)
text("CDP/charging OFF, distinct PID/string per section.",15.24,55.88,1.78)
text("Rev 0.3 parts: PUSB3FR6 ESD (0.35pF, 10Gbps), TLV76733DRVR 3V3 +",15.24,63.50,1.78)
text("TLV76701DRVR adj 1V2 (FB 0.8V, 49.9k/100k), TPS56637RPAR buck 6A",15.24,68.58,1.78)
text("(73.2k/10k=4.99V, 3.3uH IHLP3232), Wuerth 692221030100 USB-B, PJ-102AH jack,",15.24,73.66,1.78)
text("SF-1206F500-2 5A fuse, SMBJ15A TVS.",15.24,78.74,1.78)
text("OPEN: AC-cap value (100nF assumed), LED drive polarity, RREF to GND, ILIM value,",15.24,86.36,1.78)
text("shield/chassis grounding, per-pin decoupling, custom footprint hole/land",15.24,91.44,1.78)
text("patterns vs datasheet drawings. Verify vs AN91378 before fab.",15.24,96.52,1.78)
text("Page 2: Power. Pages 3-6: Sections A, B, C, D (one CYUSB3314 each).",15.24,104.14,1.78)

def sheet_box(filename, x, y, w=127.0, h=43.18):
    """A hierarchical sheet symbol on the root sheet pointing at a sub-sheet file."""
    uuid, page, paper, title = SHEETS[filename]
    name = title.split(" - ")[0]
    items().append(
        f'  (sheet (at {x:.2f} {y:.2f}) (size {w:.2f} {h:.2f}) (fields_autoplaced yes)\n'
        f'    (stroke (width 0.254) (type solid)) (fill (color 0 0 0 0.0000))\n'
        f'    (uuid "{uuid}")\n'
        f'    (property "Sheetname" "{esc(name)}" (at {x:.2f} {y-1.27:.2f} 0) (effects (font (size 2.54 2.54)) (justify left bottom)))\n'
        f'    (property "Sheetfile" "{filename}" (at {x:.2f} {y+h+1.27:.2f} 0) (effects (font (size 1.27 1.27)) (justify left top)))\n'
        f'    (instances (project "hx3-12-camera-hub" (path "/{ROOT_UUID}" (page "{page}"))))\n'
        f'  )')

sheet_box("hx3-power.kicad_sch",     15.24, 116.84)
sheet_box("hx3-section-a.kicad_sch", 165.1, 116.84)
sheet_box("hx3-section-b.kicad_sch", 15.24, 177.8)
sheet_box("hx3-section-c.kicad_sch", 165.1, 177.8)
sheet_box("hx3-section-d.kicad_sch", 90.17, 238.76)

# ---------------- power sheet ----------------
CURRENT = "hx3-power.kicad_sch"
text("POWER - 12V barrel in, fuse + TVS, TPS56637 buck to +5V (6A).",15.24,17.78,2.54)
text("+5V feeds the four section sheets; each section makes its own +3V3/+1V2.",15.24,25.4,1.78)
counters["U"]=4; counters["J"]=20
# spread on a roomy grid: 5 columns, 76.2mm apart, rows 38.1mm apart
power_grid = [(45.72 + (i % 5) * 76.2, 50.8 + (i // 5) * 38.1) for i in range(20)]
pi = iter(power_grid)
x, y = next(pi); place("BARREL_JACK","PJ-102AH_12V_IN",x,y,{"1":"+12V","3":"GND","2":"GND"},ref="J21")
x, y = next(pi); place("FUSE","SF-1206F500-2_5A",x,y,{"1":"+12V","2":"+12V_F"})
x, y = next(pi); place("TVS","SMBJ15A",x,y,{"1":"+12V_F","2":"GND"})
x, y = next(pi); place("TPS56637","TPS56637RPAR_12V_TO_5V_6A",x,y,
      {"1":"+12V_F","2":"BUCK_FB","3":"GND","4":"BUCK_PG","5":None,
       "10":None,"9":"GND","8":"+12V_F","7":"BUCK_BOOT","6":"BUCK_SW"},ref="U33")
x, y = next(pi); place("FERRITE","3.3uH_IHLP3232DZER3R3M11",x,y,{"1":"BUCK_SW","2":"+5V"},
      footprint="Inductor_SMD:L_Vishay_IHLP-3232")
x, y = next(pi); place("C","100nF_BOOT",x,y,{"1":"BUCK_BOOT","2":"BUCK_SW"})
x, y = next(pi); place("R","73.2k_1%_FB_HI",x,y,{"1":"+5V","2":"BUCK_FB"})
x, y = next(pi); place("R","10k_1%_FB_LO",x,y,{"1":"BUCK_FB","2":"GND"})
x, y = next(pi); place("R","100k_PG_PU",x,y,{"1":"+5V","2":"BUCK_PG"})
x, y = next(pi); place("C","22uF_CIN",x,y,{"1":"+12V_F","2":"GND"},footprint="Capacitor_SMD:C_1206_3216Metric")
x, y = next(pi); place("C","22uF_CIN",x,y,{"1":"+12V_F","2":"GND"},footprint="Capacitor_SMD:C_1206_3216Metric")
x, y = next(pi); place("C","22uF_COUT",x,y,{"1":"+5V","2":"GND"},footprint="Capacitor_SMD:C_1206_3216Metric")
x, y = next(pi); place("C","22uF_COUT",x,y,{"1":"+5V","2":"GND"},footprint="Capacitor_SMD:C_1206_3216Metric")
x, y = next(pi); place("C","470uF_BULK",x,y,{"1":"+5V","2":"GND"},footprint="Capacitor_SMD:CP_Elec_8x10")
x, y = next(pi); place("C","100nF",x,y,{"1":"+5V","2":"GND"})
for net in ["+12V","+12V_F","GND","+5V"]:
    x, y = next(pi); place("PWR_FLAG","PWR_FLAG",x,y,{"1":net})

# ---------------- sections ----------------
NC_PINS = {2,3,5,6,25,30,31,43,64,85}  # AMBER/GREEN/SUSPEND/US_PWREN: not used, straps inactive (EEPROM config)
for si,S in enumerate("ABCD"):
    CURRENT = f"hx3-section-{S.lower()}.kicad_sch"
    ox = 15.24; oy = 20.32
    text(f"SECTION {S}  (Orin {1 if si<2 else 2}, upstream {'1' if si%2==0 else '2'})",ox,oy,2.54)
    text("CYUSB3314 left; upstream, DS1-DS4 ports, EEPROM/straps and section power right.",ox,oy+7.62,1.78)
    r3, r1, r5f = f"+3V3_{S}", f"+1V2_{S}", f"+5V_{S}_FILT"
    # HX3 nets
    nets={}
    for n,(name,typ) in HX3.items():
        if n in NC_PINS: nets[str(n)]=None
        elif name in ("AVDD33","VDD_IO"): nets[str(n)]=r3
        elif name in ("AVDD12","DVDD12","VDD_EFUSE"): nets[str(n)]=r1
        elif name in ("GND","EP_GND","VBUS_DS"): nets[str(n)]="GND"
        elif name=="VBUS_US": nets[str(n)]=f"VBUS_US_{S}"
        elif name=="RESETN": nets[str(n)]=f"{S}_RESETN"
        elif name=="MODE_SEL0": nets[str(n)]=f"{S}_MODE_SEL0"
        elif name=="MODE_SEL1": nets[str(n)]=f"{S}_MODE_SEL1"
        elif name=="RESERVED1": nets[str(n)]=f"{S}_RESERVED1"
        elif name=="US_OVRCURR": nets[str(n)]=f"{S}_US_OVRCURR"
        elif name in ("I2C_CLK","I2C_DATA","XTL_IN","XTL_OUT","RREF_USB2","RREF_SS"):
            nets[str(n)]=f"{S}_{name}"
        else: nets[str(n)]=f"{S}_{name}"   # US_*, DSx_* signal/control
    # TX nets get _H (hub side of AC cap)
    for n in (10,11,57,58,51,52,48,49,16,17):
        nets[str(n)] = nets[str(n)]+"_H"
    place("CYUSB3314",f"CYUSB3314-88LTXI_SEC{S}",ox+45.72,oy+88.9,nets,ref=f"U{si+1}")
    grid=Grid(ox+124.46,oy+25.4,dx=76.2,dy=17.78,rows_per_col=20)
    # upstream connector + ESD + AC caps
    multi("USB_B_3.0",f"USB-B3_UP_{S}",grid,{"1":f"VBUS_US_{S}","2":f"{S}_US_DM","3":f"{S}_US_DP","4":"GND",
        "5":f"{S}_US_TXM_C","6":f"{S}_US_TXP_C","7":"GND","8":f"{S}_US_RXM","9":f"{S}_US_RXP","SH":"GND"},rows=2,ref=f"J{si+1}")
    multi("PUSB3FR6",f"PUSB3FR6_UP_{S}",grid,{"1":f"{S}_US_DM","2":"GND","3":f"{S}_US_DP",
        "4":f"{S}_US_RXM","5":f"{S}_US_RXP","6":f"{S}_US_TXM_C","7":f"{S}_US_TXP_C"},rows=2)
    two_pin("C","100nF_AC_TBD",grid,f"{S}_US_TXP_H",f"{S}_US_TXP_C")
    two_pin("C","100nF_AC_TBD",grid,f"{S}_US_TXM_H",f"{S}_US_TXM_C")
    # downstream ports 1-4 (DS4 spare)
    for p in (1,2,3,4):
        P=f"{S}_DS{p}"; spare="SPARE" if p==4 else f"CAM{(si*3+p)}"
        multi("USB_A_3.0",f"USB-A3_{P}_{spare}",grid,{"1":f"{P}_VBUS","2":f"{P}_DM","3":f"{P}_DP","4":"GND",
            "5":f"{P}_RXM","6":f"{P}_RXP","7":"GND","8":f"{P}_TXM_C","9":f"{P}_TXP_C","SH":"GND"},rows=2,ref=f"J{5+si*4+p-1}")
        multi("PUSB3FR6",f"PUSB3FR6_{P}",grid,{"1":f"{P}_DM","2":"GND","3":f"{P}_DP",
            "4":f"{P}_RXM","5":f"{P}_RXP","6":f"{P}_TXM_C","7":f"{P}_TXP_C"},rows=2)
        multi("TPS2553",f"TPS2553_{P}",grid,{"1":"+5V","2":"GND","3":f"{P}_PWREN",
            "6":f"{P}_VBUS","5":f"{P}_ILIM","4":f"{P}_OVRCURR"},rows=2)
        two_pin("R","28.7k_1%_ILIM_900mA",grid,f"{P}_ILIM","GND")
        two_pin("R","100k",grid,r3,f"{P}_OVRCURR")
        two_pin("C","100nF_AC_TBD",grid,f"{P}_TXP_H",f"{P}_TXP_C")
        two_pin("C","100nF_AC_TBD",grid,f"{P}_TXM_H",f"{P}_TXM_C")
        two_pin("C","120uF",grid,f"{P}_VBUS","GND",fp="Capacitor_SMD:CP_Elec_6.3x7.7")
        two_pin("C","100nF",grid,f"{P}_VBUS","GND")
        two_pin("R","1k",grid,f"{P}_LED_SS",f"{P}_LED_A")
        two_pin("LED",f"LED_SS_{P}",grid,f"{P}_LED_A","GND")
    # crystal, EEPROM, straps, reset, refs
    two_pin("CRYSTAL","26MHz_150ppm",grid,f"{S}_XTL_IN",f"{S}_XTL_OUT")
    two_pin("C","10pF",grid,f"{S}_XTL_IN","GND")
    two_pin("C","10pF",grid,f"{S}_XTL_OUT","GND")
    multi("24LC128",f"24LC128_{S}_0x51",grid,{"1":r3,"2":"GND","3":"GND","4":"GND",
        "8":r3,"7":"GND","6":f"{S}_I2C_CLK","5":f"{S}_I2C_DATA"},rows=2)
    two_pin("R","4.7k",grid,r3,f"{S}_I2C_CLK")
    two_pin("R","4.7k",grid,r3,f"{S}_I2C_DATA")
    two_pin("R","10k",grid,r3,f"{S}_RESETN")
    two_pin("C","1.5uF",grid,f"{S}_RESETN","GND")
    two_pin("R","10k_MODE0_HI",grid,r3,f"{S}_MODE_SEL0")
    two_pin("R","10k_MODE1_LO",grid,f"{S}_MODE_SEL1","GND")
    two_pin("R","10k",grid,r3,f"{S}_US_OVRCURR")
    two_pin("R","10k",grid,r3,f"{S}_RESERVED1")
    two_pin("R","6.04k_1%",grid,f"{S}_RREF_USB2","GND")
    two_pin("R","200_1%",grid,f"{S}_RREF_SS","GND")
    # power: ferrite + LDOs + decoupling
    two_pin("FERRITE","FB_TBD",grid,"+5V",r5f)
    multi("TLV767_DRV",f"TLV76733DRVR_3V3_{S}",grid,{"1":r3,"2":r3,"3":"GND",
        "6":r5f,"5":"GND","4":r5f,"7":"GND"},rows=2)
    multi("TLV767_DRV",f"TLV76701DRVR_1V2_{S}",grid,{"1":r1,"2":f"{S}_1V2_FB","3":"GND",
        "6":r5f,"5":"GND","4":r5f,"7":"GND"},rows=2)
    two_pin("R","49.9k_1%_1V2_FB_HI",grid,r1,f"{S}_1V2_FB")
    two_pin("R","100k_1%_1V2_FB_LO",grid,f"{S}_1V2_FB","GND")
    for val,net in [("10uF",r3),("100nF",r3),("100nF",r3),("10uF",r1),("100nF",r1),("100nF",r1),("100nF",r5f)]:
        two_pin("C",val,grid,net,"GND")
    place("PWR_FLAG","PWR_FLAG",ox+30.48,oy+177.8,{"1":r5f})
    
    place("PWR_FLAG","PWR_FLAG",ox+76.2,oy+177.8,{"1":f"VBUS_US_{S}"})

lib = "\n".join(lib_symbol_sexpr(n) for n in SYMS)
for filename, (uuid, page, paper, title) in SHEETS.items():
    is_root = filename == "hx3-12-camera-hub.kicad_sch"
    path = "/" if is_root else f"/{ROOT_UUID}/{uuid}"
    sch = f"""(kicad_sch (version 20230121) (generator eeschema)
  (uuid "{uuid}")
  (paper "{paper}")
  (title_block
    (title "{title}")
    (rev "0.4")
    (comment 1 "4x CYUSB3314, 3 FX2 cameras used per section (DS4 spare), 2 upstreams per Orin")
    (comment 2 "See ../DESIGN.md and ../SCHEMATIC_PLAN.md; rev 0.4 spread to 6 pages - verify vs AN91378 before fab")
  )
  (lib_symbols
{lib}
  )
""" + "\n".join(items_by_sheet[filename]) + f"""
  (sheet_instances
    (path "{path}" (page "{page}"))
  )
)
"""
    (OUT/filename).write_text(sch)
    print(filename, "page", page, paper, "bytes", len(sch))
# standalone symbol library + table
symlib = "(kicad_symbol_lib (version 20230121) (generator generate_schematic)\n" + \
         "\n".join(lib_symbol_sexpr(n).replace("hx3hub:","",1) for n in SYMS) + "\n)\n"
(OUT/"hx3hub.kicad_sym").write_text(symlib)
(OUT/"fp-lib-table").write_text(
 '(fp_lib_table\n'
 '  (lib (name "hx3hub") (type "KiCad") (uri "${KIPRJMOD}/hx3hub.pretty") (options "") (descr "HX3 hub custom footprints"))\n'
 + "".join(
   f'  (lib (name "{lib}") (type "KiCad") (uri "/usr/share/kicad/footprints/{lib}.pretty") (options "") (descr ""))\n'
   for lib in ["Resistor_SMD","Capacitor_SMD","LED_SMD","Crystal","Inductor_SMD","Fuse",
               "Diode_SMD","Package_TO_SOT_SMD","Package_SO","Connector_USB",
               "Package_SON","Connector_BarrelJack"]) + ')\n')
(OUT/"sym-lib-table").write_text(
 '(sym_lib_table\n  (lib (name "hx3hub") (type "KiCad") (uri "${KIPRJMOD}/hx3hub.kicad_sym") (options "") (descr "HX3 hub project symbols"))\n)\n')

# ---------------- custom footprints (hx3hub.pretty) ----------------
# Geometry from datasheet package drawings; VERIFY against drawings before fab.
def fp_header(name, descr, tags=""):
    return (f'(footprint "{name}" (version 20240108) (generator generate_schematic)\n'
            f'  (layer "F.Cu") (descr "{descr}") (tags "{tags}")\n'
            f'  (property "Reference" "REF**" (at 0 -6 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))\n'
            f'  (property "Value" "{name}" (at 0 6 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))\n'
            f'  (attr smd)\n')
def smd_pad(num,x,y,w,h):
    return (f'  (pad "{num}" smd roundrect (at {x:.3f} {y:.3f}) (size {w:.3f} {h:.3f}) '
            f'(layers "F.Cu" "F.Mask" "F.Paste") (roundrect_rratio 0.25))\n')
def th_pad(num,x,y,drill,size=None):
    size=size or drill+0.6
    return (f'  (pad "{num}" thru_hole circle (at {x:.3f} {y:.3f}) (size {size:.3f} {size:.3f}) '
            f'(drill {drill:.3f}) (layers "*.Cu" "*.Mask"))\n')
def silk_rect(x1,y1,x2,y2,layer="F.SilkS",w=0.12):
    pts=[(x1,y1,x2,y1),(x2,y1,x2,y2),(x2,y2,x1,y2),(x1,y2,x1,y1)]
    return "".join(f'  (fp_line (start {a} {b}) (end {c} {d}) (stroke (width {w}) (type solid)) (layer "{layer}"))\n' for a,b,c,d in pts)

def make_footprints():
    d=OUT/"hx3hub.pretty"; d.mkdir(exist_ok=True)
    # CYUSB3314 QFN-88 10x10 P0.4 EP5.3x5.3 (Infineon 001-73643 LT88B)
    name="QFN-88-1EP_10x10mm_P0.4mm_EP5.3x5.3mm_ThermalVias"
    o=fp_header(name,"CYUSB3314 QFN-88 10x10mm 0.4mm pitch EP 5.3x5.3mm, thermal vias; verify vs Infineon 001-73643")
    o+=silk_rect(-5.2,-5.2,5.2,5.2)+silk_rect(-5.6,-5.6,5.6,5.6,"F.CrtYd",0.05)
    o+='  (fp_circle (center -5.2 -5.2) (end -4.9 -5.2) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS"))\n'
    # pin1 top-left, counterclockwise: 1-22 left top->bottom? Standard QFN: pin1 top-left,
    # numbering CCW viewed from top: left side top->bottom 1..22, bottom left->right 23..44,
    # right bottom->top 45..66, top right->left 67..88. VERIFY vs datasheet pin-1 index.
    pos={}
    for i in range(22):
        t=-4.2+i*0.4
        pos[1+i]=(-4.8,t,0.55,0.3); pos[23+i]=(t,4.8,0.3,0.55)
        pos[45+i]=(4.8,4.2-i*0.4,0.55,0.3); pos[67+i]=(4.2-i*0.4,-4.8,0.3,0.55)
    assert sorted(pos)==list(range(1,89))
    for n in range(1,89):
        x,y,w,h=pos[n]; o+=smd_pad(n,x,y,w,h)
    o+=smd_pad(89,0,0,5.3,5.3)
    for vx in (-2,-1,0,1,2):
        for vy in (-2,-1,0,1,2):
            o+=(f'  (pad "89" thru_hole circle (at {vx} {vy}) (size 0.5 0.5) (drill 0.2) '
                f'(layers "*.Cu" "*.Mask"))\n')
    o+=')\n'; (d/f"{name}.kicad_mod").write_text(o)
    # PUSB3FR6 XSON7 SOT1358-1: body 2.1x1.1, pitch 0.5, lands 0.63x0.3 (Nexperia outline)
    name="Nexperia_XSON7_SOT1358-1"
    o=fp_header(name,"PUSB3FR6 XSON7/DFN2111-7 SOT1358-1 2.1x1.1mm pitch 0.5; verify vs Nexperia SOT1358-1")
    o+=silk_rect(-1.25,-0.85,1.25,0.85)+silk_rect(-1.45,-1.05,1.45,1.05,"F.CrtYd",0.05)
    # pins1-4 one long side, pins5-7 other side (CCW from pin1)
    for i,n in enumerate([1,2,3,4]): o+=smd_pad(n,-0.75+i*0.5,-0.465,0.3,0.63)
    for i,n in enumerate([7,6,5]):   o+=smd_pad(n,-0.5+i*0.5,0.465,0.3,0.63)
    o+=')\n'; (d/f"{name}.kicad_mod").write_text(o)
    # TPS56637 RPA0010A VQFN-HR-10 3x3 (TI land pattern; long VIN/PGND/SW terminals)
    name="Texas_RPA0010A_VQFN-HR-10_3x3mm"
    o=fp_header(name,"TPS56637 RPA VQFN-HR-10 3x3mm HotRod; verify vs TI RPA0010A land pattern")
    o+=silk_rect(-1.7,-1.7,1.7,1.7)+silk_rect(-1.95,-1.95,1.95,1.95,"F.CrtYd",0.05)
    # left column pins1-5 top->bottom, right column pins10-6 top->bottom (approx TI pattern)
    for i,n in enumerate([1,2,3,4,5]): o+=smd_pad(n,-1.4,-1.0+i*0.5,0.6,0.25)
    o+=smd_pad(10,1.4,-1.0,0.6,0.25)          # MODE
    o+=smd_pad(9,1.25,-0.25,0.9,0.9)          # PGND long terminal (approx)
    o+=smd_pad(8,1.25,0.55,0.9,0.7)           # VIN long terminal (approx)
    o+=smd_pad(7,1.4,1.05,0.6,0.25)           # BOOT
    o+=smd_pad(6,0.4,1.4,1.7,0.6)             # SW long terminal (approx, bottom)
    o+=')\n'; (d/f"{name}.kicad_mod").write_text(o)
    # Wuerth 692221030100 USB-B 3.0 horizontal THT; pin numbering per datasheet,
    # hole pattern approx from datasheet dims - VERIFY before fab.
    name="USB_B_3.0_Wuerth_692221030100_Horizontal"
    o=fp_header(name,"Wuerth 692221030100 USB 3.0 Type-B horizontal THT; verify hole pattern vs datasheet")
    o=o.replace("(attr smd)","(attr through_hole)")
    o+=silk_rect(-6.02,-9,6.02,3)+silk_rect(-6.5,-9.5,6.5,3.5,"F.CrtYd",0.05)
    for i,n in enumerate([1,2,3,4]): o+=th_pad(n,-3.75+i*2.5,0,0.92)
    for i,n in enumerate([5,6,7,8,9]): o+=th_pad(n,-2.5+i*1.25,2.71,0.7)
    o+=th_pad("SH",-5.6,2.71,2.3,3.2); o+=th_pad("SH",5.6,2.71,2.3,3.2)
    o+=')\n'; (d/f"{name}.kicad_mod").write_text(o)
    print("footprints written to",d)
make_footprints()

cnt=collections.Counter(sym for _,sym,_ in placed)
print("placed",len(placed)); print(dict(cnt))

for r,s,v in placed:
    if s in ("CYUSB3314","USB_B_3.0","24LC128","TPS56637"): print(r,s,v)
