#!/usr/bin/env python3
"""Emit an empty 8-layer KiCad board (legacy 20221018 s-expr, which KiCad 10 loads and migrates)
with the RO4003C/RO4450F stackup and design rules. pcb_builder then populates it via the pcbnew API."""


def stackup_rows(centre_bondply_mm):
    # (name, type, thickness_mm, material, epsilon_r, loss_tangent)
    return [
        ("F.SilkS", "Top Silk Screen", None, None, None, None),
        ("F.Paste", "Top Solder Paste", None, None, None, None),
        ("F.Mask", "Top Solder Mask", 0.02, None, 3.8, 0.02),
        ("F.Cu", "copper", 0.035, None, None, None),
        ("dielectric 1", "core", 0.203, "RO4003C", 3.55, 0.0027),
        ("In1.Cu", "copper", 0.018, None, None, None),
        ("dielectric 2", "prepreg", 0.102, "RO4450F", 3.52, 0.004),
        ("In2.Cu", "copper", 0.018, None, None, None),
        ("dielectric 3", "core", 0.305, "RO4003C", 3.55, 0.0027),
        ("In3.Cu", "copper", 0.018, None, None, None),
        ("dielectric 4", "prepreg", centre_bondply_mm, "RO4450F", 3.52, 0.004),
        ("In4.Cu", "copper", 0.018, None, None, None),
        ("dielectric 5", "core", 0.305, "RO4003C", 3.55, 0.0027),
        ("In5.Cu", "copper", 0.018, None, None, None),
        ("dielectric 6", "prepreg", 0.102, "RO4450F", 3.52, 0.004),
        ("In6.Cu", "copper", 0.018, None, None, None),
        ("dielectric 7", "core", 0.203, "RO4003C", 3.55, 0.0027),
        ("B.Cu", "copper", 0.035, None, None, None),
        ("B.Mask", "Bottom Solder Mask", 0.02, None, 3.8, 0.02),
        ("B.Paste", "Bottom Solder Paste", None, None, None, None),
        ("B.SilkS", "Bottom Silk Screen", None, None, None, None),
    ]


def board_thickness(centre):
    return round(sum(r[2] for r in stackup_rows(centre) if r[2] and "Mask" not in r[0]), 4)


def template(title, rev, date, centre_bondply_mm=0.202):
    o = ['(kicad_pcb (version 20221018) (generator "t1004625-gen")',
         f'  (general (thickness {board_thickness(centre_bondply_mm)}))',
         '  (paper "A4")',
         f'  (title_block (title "{title}") (date "{date}") (rev "{rev}"))',
         '  (layers',
         '    (0 "F.Cu" signal) (1 "In1.Cu" power) (2 "In2.Cu" signal) (3 "In3.Cu" power)',
         '    (4 "In4.Cu" power) (5 "In5.Cu" signal) (6 "In6.Cu" power) (31 "B.Cu" signal)',
         '    (32 "B.Adhes" user "B.Adhesive") (33 "F.Adhes" user "F.Adhesive") (34 "B.Paste" user) (35 "F.Paste" user)',
         '    (36 "B.SilkS" user "B.Silkscreen") (37 "F.SilkS" user "F.Silkscreen") (38 "B.Mask" user) (39 "F.Mask" user)',
         '    (40 "Dwgs.User" user "User.Drawings") (41 "Cmts.User" user "User.Comments") (42 "Eco1.User" user "User.Eco1")',
         '    (43 "Eco2.User" user "User.Eco2") (44 "Edge.Cuts" user) (45 "Margin" user) (46 "B.CrtYd" user "B.Courtyard")',
         '    (47 "F.CrtYd" user "F.Courtyard") (48 "B.Fab" user) (49 "F.Fab" user))',
         '  (setup',
         '    (stackup']
    for name, typ, t, mat, er, lt in stackup_rows(centre_bondply_mm):
        s = f'      (layer "{name}" (type "{typ}")'
        if t is not None:
            s += f' (thickness {t})'
        if mat:
            s += f' (material "{mat}")'
        if er is not None:
            s += f' (epsilon_r {er}) (loss_tangent {lt})'
        o.append(s + ')')
    o.append('      (copper_finish "ENIG") (dielectric_constraints yes))')
    o.append('    (pad_to_mask_clearance 0) (allow_soldermask_bridges_in_footprints yes))')
    o.append('  (net 0 "")')
    o.append(')')
    return "\n".join(o) + "\n"
