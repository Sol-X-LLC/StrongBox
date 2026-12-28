import json, glob, os, shutil, sys, subprocess
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
kind = sys.argv[1]
SRC = "out/code/src/"; CK = "out/ckpt/"
def si_shard(name, jobs, extra=""):
    return {"name": name, "image": "debian:trixie", "cpu": 2, "mem": 4,
            "files": {"out/openems-0.37.0.tgz": "/work/openems.tgz", "out/runtime-pkgs.txt": "/work/runtime-pkgs.txt",
                      "out/code/setup_si.sh": "/work/setup.sh", CK+"fdtd_msl.py": "/work/fdtd_msl.py",
                      CK+"si_common.py": "/work/si_common.py", jobs: "/work/jobs.json"},
            "setup": "bash /work/setup.sh",
            "run": "export LD_LIBRARY_PATH=/work/opt/openEMS/lib; cd /work; /work/venv/bin/python fdtd_msl.py jobs.json out 2 && rm -rf out/*/"}
def th_shard(name, ids):
    return {"name": name, "image": "python:3.12-bookworm", "cpu": 2, "mem": 4,
            "files": {"out/code/setup_th.sh": "/work/setup.sh", CK+"thermal_fv.py": "/work/thermal_fv.py",
                      CK+"ccx_crosscheck.py": "/work/ccx_crosscheck.py", SRC+"th_sweep.py": "/work/th_sweep.py"},
            "setup": "bash /work/setup.sh",
            "run": "export OMP_NUM_THREADS=1; cd /work; rc=0; " + " ".join(
                f"python th_sweep.py {i} out || rc=1;" for i in ids) + " rm -rf out/*_work/*.frd out/*_work/*.inp out/*_work/*.dat; exit $rc"}
def run(name, outdir, shards):
    p = f"out/plan_{name}.json"
    json.dump({"out": outdir, "timing": f"out/timing_{name}.csv", "shards": shards}, open(p, "w"), indent=1)
    print(p, len(shards))
if kind == "thermal":
    C = ["holes_novia", "holes_via", "edge_via", "backside_via"]
    sh = [th_shard(f"th-main-{c.replace('_','')}", [f"main:{c}:3", f"main:{c}:8", f"keff:{c}", f"tim:{c}"]) for c in C]
    sh += [th_shard(f"th-rad-{c.replace('_','')}", [f"rad:{c}"]) for c in C]
    sh += [th_shard("th-conv-novia", ["conv:holes_novia:3"]), th_shard("th-conv-back", ["conv:backside_via:3"]),
           th_shard("th-ccx-a", ["ccx:holes_novia:3:1.0:0.25", "ccx:backside_via:3:0.644:5"]),
           th_shard("th-ccx-b", ["ccx:edge_via:8:1.0:1", "ccx:holes_via:8:0.72:2"])]
    run("thermal", "out/res/th", sh)
elif kind in ("sigrid", "siconv"):
    pre = "run_" if kind == "sigrid" else "conv_"
    fs = sorted(glob.glob(f"out/si_shards/{pre}*.json"), key=lambda f: int(f.split("_")[-1][:-5]))
    run(kind, f"out/res/{kind}", [si_shard(f"{kind}-{i:02d}", f) for i, f in enumerate(fs)])
elif kind == "sirest":
    fs = sorted(glob.glob("out/si_shards/shard_conv_*.json")) + sorted(glob.glob("out/si_shards/shard_corner_*.json"))
    run(kind, "out/res/siconv", [si_shard("si-" + os.path.basename(f)[6:-5].replace("_", ""), f) for f in fs])
    d = json.load(open(f"out/plan_{kind}.json"))
    for s, f in zip(d["shards"], fs):
        s["files"]  # shard job files are also harvested as results context
    json.dump(d, open(f"out/plan_{kind}.json", "w"))
elif kind == "ng":
    N = 8
    sh = [{"name": f"ng-{k}", "image": "python:3.12-bookworm", "cpu": 2, "mem": 4, "disk": 3,
           "files": {"out/code/setup_ng.sh": "/work/setup.sh", SRC+"ng.py": "/work/ng.py"}, "setup": "bash /work/setup.sh",
           "run": f"cd /work; export OMP_NUM_THREADS=1; export BEST_ZDIFF=89.94 BEST_EEFF=2.594 BEST_W=0.34; python ng.py run {k} {N} out"} for k in range(N)]
    run(kind, "out/res/ng", sh)
elif kind in ("d4serial", "d4par", "d4cold", "d4serial2", "d4warm"):
    si = ["0.28:0.14","0.30:0.17","0.32:0.17","0.32:0.20","0.34:0.20","0.36:0.24","0.28:0.17","0.28:0.27"]
    th = [f"{c}:{z}" for c in ("holesnovia","holesvia","edgevia","backvia") for z in (3,8)]
    ng = ["p_six_c150_r50","p_all8_c150_r50","p_single_c47_r20","p_hub4_c470_r100","s_lane_c_L50_T90_r100",
          "s_as_routed_L50_T90_r100","s_best_new_L100_T90_r50","s_lane_c_L10_T100_r200"]
    def d4(name, cases):
        return {"name": name, "image": "debian:trixie", "cpu": 2, "mem": 4, "disk": 4, "poll": 5,
                "files": {"out/openems-0.37.0.tgz": "/work/openems.tgz", "out/runtime-pkgs.txt": "/work/runtime-pkgs.txt",
                          "out/code/setup_si.sh": "/work/setup_si.sh", "out/code/setup_d4.sh": "/work/setup.sh",
                          CK+"fdtd_msl.py": "/work/fdtd_msl.py", CK+"si_common.py": "/work/si_common.py",
                          CK+"thermal_fv.py": "/work/thermal_fv.py", SRC+"ng.py": "/work/ng.py", SRC+"d4_case.py": "/work/d4_case.py"},
                "setup": "bash /work/setup.sh",
                "run": "export OMP_NUM_THREADS=1; cd /work; /work/thv/bin/python d4_case.py " + " ".join(cases)}
    if kind == "d4warm":
        run(kind, "out/res/d4warm", [d4("d4warm", ["si:0.28:0.14"])])
    elif kind.startswith("d4serial"):
        run(kind, "out/res/" + kind, [d4(kind, [f"si:{x}" for x in si] + [f"th:{x}" for x in th] + [f"ng:{x}" for x in ng])])
    elif kind == "d4par":
        run(kind, "out/res/d4par", [d4(f"d4par-{i}", [f"si:{si[i]}", f"th:{th[i]}", f"ng:{ng[i]}"]) for i in range(8)])
    else:
        s = d4("d4cold", ["si:0.28:0.14"])
        s["disk"] = 8
        s["files"] = {"out/code/build_openems.sh": "/work/build.sh", CK+"fdtd_msl.py": "/work/fdtd_msl.py",
                      CK+"si_common.py": "/work/si_common.py", SRC+"d4_case.py": "/work/d4_case.py"}
        s["setup"] = "sed -i 's/NJOBS=4/NJOBS=2/; s/PARALLEL_LEVEL=4/PARALLEL_LEVEL=2/' /work/build.sh; bash /work/build.sh > /work/build.log 2>&1; tail -3 /work/build.log"
        s["run"] = "export OMP_NUM_THREADS=1; cd /work; /work/venv/bin/python d4_case.py si:0.28:0.14"
        run(kind, "out/res/d4cold", [s])
