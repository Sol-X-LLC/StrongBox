#!/usr/bin/env python3
"""Coordinator-side fan-out: one Daytona sandbox per shard; create, upload, setup, run, harvest, delete.
usage: fan.py PLAN.json  (plan: {"out":dir,"timing":csv,"shards":[{name,image,cpu,mem,files:{local:remote},setup,run}]})"""
import csv, json, os, subprocess, sys, threading, time
from datetime import datetime, timezone
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DT = os.path.expanduser("~/tools/daytona-lane/dt")
LOCK = threading.Lock()
now = lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")

def dt(sd, *a, timeout=3600):
    p = subprocess.run([DT, *a], env=dict(os.environ, DT_STATE_DIR=sd), capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout + p.stderr

def shard(plan, s):
    sd = os.path.join(ROOT, "out/dt", s["name"]); out = os.path.join(ROOT, plan["out"], s["name"])
    os.makedirs(out, exist_ok=True)
    row = {"shard": s["name"], "start_utc": now(), "image": s["image"], "vcpu": s["cpu"], "mem_GiB": s["mem"], "disk_GiB": s.get("disk", 4)}
    t0 = time.time(); log = open(out + ".coord.log", "w")
    def step(key, *a):
        t = time.time(); rc, o = dt(sd, *a); row[key] = round(row.get(key, 0) + time.time() - t, 1)
        log.write(f"## {now()} {key} rc={rc}\n{o[-6000:]}\n"); log.flush()
        if rc: raise RuntimeError(f"{key} rc={rc}: {o[-800:]}")
        return o
    try:
        tq = time.time()
        while True:  # org disk quota (300 GiB, shared with other lanes): retry until a slot frees
            tc = time.time()
            rc, o = dt(sd, "create", "--lane", "t1004625-spd-" + s["name"], "--image", s["image"], "--cpu", str(s["cpu"]),
                       "--mem", str(s["mem"]), "--disk", str(s.get("disk", 4)), "--auto-stop", "15", "--auto-delete", "60")
            if rc == 0: break
            log.write(f"## {now()} create rc={rc}\n{o[-500:]}\n"); log.flush()
            if "limit exceeded" not in o or time.time() - tq > 1800: raise RuntimeError("create: " + o[-300:])
            row["cap_hits"] = row.get("cap_hits", 0) + 1
            time.sleep(15)
        row["quota_wait_s"] = round(tc - tq, 1); row["create_s"] = round(time.time() - tc, 1)
        row["sandbox"] = json.load(open(sd + "/state.json"))["id"]
        for l, r in s["files"].items():
            step("upload_s", "put", os.path.join(ROOT, l), r)
        step("setup_s", "exec", s["setup"], "--cwd", "/work")
        # detached run + poll, so a long solve does not depend on one API call
        step("solve_s", "exec", "cat > /work/run.sh <<'XEOF'\n" + s["run"] + "\nXEOF\nrm -f /work/rc; nohup setsid bash -c 'bash /work/run.sh > /work/run.log 2>&1; echo $? > /work/rc' >/dev/null 2>&1 < /dev/null &", "--cwd", "/work")
        while True:
            o = step("solve_s", "exec", f"sleep {s.get('poll',20)}; cat /work/rc 2>/dev/null || echo RUNNING", "--cwd", "/work")
            last = [x for x in o.splitlines() if x and not x.startswith("[dt")][-1]
            if last != "RUNNING": break
            if time.time() - t0 > s.get("limit", 5400): raise RuntimeError("shard time limit")
        row["rc"] = last
        step("harvest_s", "exec", "cd /work && tar -czf harvest.tgz run.log out", "--cwd", "/work")
        step("harvest_s", "get", "/work/harvest.tgz", out + "/harvest.tgz")
        subprocess.run(["tar", "-C", out, "-xzf", out + "/harvest.tgz"], check=True); os.remove(out + "/harvest.tgz")
        row["status"] = "ok" if last == "0" else "FAILED"
    except Exception as e:
        row["status"] = "ERROR " + str(e)[:600]
    finally:
        if os.path.exists(sd + "/state.json"):
            t = time.time(); rc, o = dt(sd, "delete"); row["delete_s"] = round(time.time() - t, 1)
            row["deleted"] = rc == 0
    row["end_utc"] = now(); row["total_s"] = round(time.time() - t0, 1)
    with LOCK:
        cols = ["shard","sandbox","status","rc","start_utc","end_utc","image","vcpu","mem_GiB","disk_GiB","quota_wait_s","cap_hits","create_s","upload_s","setup_s","solve_s","harvest_s","delete_s","total_s","deleted"]
        new = not os.path.exists(plan["timing"])
        with open(plan["timing"], "a", newline="") as f:
            w = csv.DictWriter(f, cols, extrasaction="ignore")
            if new: w.writeheader()
            w.writerow(row)
        print(row["shard"], row["status"], row["total_s"], flush=True)

plan = json.load(open(sys.argv[1]))
plan["timing"] = os.path.join(ROOT, plan["timing"])
t0 = time.time(); print("launch", len(plan["shards"]), "shards", now(), flush=True)
th = [threading.Thread(target=shard, args=(plan, s)) for s in plan["shards"]]
for t in th: t.start()
for t in th: t.join()
print("all done", now(), round(time.time() - t0, 1), "s")
