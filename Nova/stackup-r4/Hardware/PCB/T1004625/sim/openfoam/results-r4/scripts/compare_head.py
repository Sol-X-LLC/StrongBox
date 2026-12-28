#!/usr/bin/env python3
"""Difference between the solved board and a later revision, case by case. SIMULATION ONLY.
usage: compare_head.py main_runs_dir head_runs_dir bom.csv out.csv"""
import csv, glob, json, os, re, sys
A, B, BOM, OUT = sys.argv[1:5]
RATE = {}
for r in csv.DictReader(open(BOM, newline="")):
    m = re.match(r"(-?\d+)\.\.\+?(\d+)", r["temp_c"])
    if r["section"] == "board" and m:
        for ref in r["refs"].split(): RATE[ref] = int(m[2])
rows = []
for f in sorted(glob.glob(f"{B}/*.json")):
    n = os.path.basename(f)[:-5]
    a, b = json.load(open(f"{A}/{n}.json")), json.load(open(f))
    assert a["rows_sha256"] == b["rows_sha256"] and a["board_sha256"] != b["board_sha256"], n
    lim = lambda d: min((RATE[r] - (t[0] - d["T_plate_C"]), r) for r, t in d["part_board_T_C"].items() if r in RATE)
    d, who = max((abs(b["part_board_T_C"][r][0] - a["part_board_T_C"][r][0]), r) for r in a["part_board_T_C"] if r in RATE)
    rows.append([n, a["hub_rise_max_K"], b["hub_rise_max_K"], a["T_max_C"], b["T_max_C"], round(d, 2), who,
                 round(lim(a)[0], 1), round(lim(b)[0], 1), lim(b)[1], a["board_sha256"], b["board_sha256"]])
with open(OUT, "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["case", "hub_rise_K_solved", "hub_rise_K_later", "T_board_max_C_solved", "T_board_max_C_later",
                "largest_part_change_K", "part", "plate_limit_C_solved_uncorrected", "plate_limit_C_later_uncorrected",
                "set_by_later", "board_sha256_solved", "board_sha256_later"])
    w.writerows(rows)
for r in rows: print(*r[:10])
