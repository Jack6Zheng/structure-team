"""Nose cone shape/length sweep on the V6 PDR834g .ork, nose mass auto-computed (no override).

The 834 g override is switched off; the file material (fiberglass 1850 kg/m3) is kept,
so OpenRocket computes the nose mass from shell volume (436.3 g at parabolic 1.0, 179 mm).
nose_g records that mass per case.
usage: python sweep834.py <ork copy> <out.csv> [validate]
"""
import json, subprocess, sys, time, os, csv

LIB = r"D:\AI\AI核心\AI系統\tools\openrocket-mcp-support\mcp\build\install\mcp\lib\*"
ORK, OUT = sys.argv[1], sys.argv[2]
VALIDATE = len(sys.argv) > 3 and sys.argv[3] == "validate"
BASE_MASS = 0.834          # kg, the file's override value at parabolic 1.0 / 179 mm
DEFAULT_MASS_1850 = 0.43631963402832796   # kg, OpenRocket-computed at density 1850 (same geometry)
RHO = 1850.0 * BASE_MASS / DEFAULT_MASS_1850

p = subprocess.Popen(["java", "-Duser.home=" + os.path.expanduser("~"), "-cp", LIB,
                      "info.openrocket.mcp.OpenRocketMcpServer"],
                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                     text=True, encoding="utf-8")
nid = 0
def rpc(method, params=None, notify=False):
    global nid
    msg = {"jsonrpc": "2.0", "method": method}
    if params is not None: msg["params"] = params
    if not notify:
        nid += 1; msg["id"] = nid
    p.stdin.write(json.dumps(msg) + "\n"); p.stdin.flush()
    if notify: return None
    while True:
        line = p.stdout.readline()
        if not line: raise RuntimeError("server closed")
        r = json.loads(line)
        if r.get("id") == nid:
            if "error" in r: raise RuntimeError(r["error"])
            return r["result"]

def call(name, args):
    res = rpc("tools/call", {"name": name, "arguments": args})
    txt = "".join(c.get("text", "") for c in res.get("content", []))
    if res.get("isError"): raise RuntimeError(name + ": " + txt[:500])
    return json.loads(txt)

rpc("initialize", {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "sweep834", "version": "1"}})
rpc("notifications/initialized", notify=True)
snap = call("open_or_create_document", {"path": ORK})
sid = snap["sessionId"]
snap = call("get_snapshot", {"sessionId": sid})
nose = [c for c in snap["components"] if c["alias"] == "nosecone"][0]
NOSE = nose["id"]
sim = [s for s in snap["simulations"] if s["name"].startswith("A ")][0]
SIM = sim["id"]
print("nose", nose["properties"]["name"], "sim", SIM, sim["name"], "rho_eff", round(RHO, 1), flush=True)
mat = dict(nose["properties"]["material"])

def run_sim():
    job = call("run_simulation", {"sessionId": sid, "simulationId": SIM})
    while True:
        j = call("get_job", {"jobId": job["jobId"]})
        if j["status"] not in ("running", "queued"): break
        time.sleep(0.2)
    if j["status"] != "succeeded": raise RuntimeError(j)
    return call("get_results", {"sessionId": sid, "simulationId": SIM})["summary"]

def setp(props):
    r = call("mutate", {"sessionId": sid, "requests": [{"action": "set_properties", "arguments": {
        "componentId": NOSE, "properties": props}}]})
    if not r.get("success"): raise RuntimeError(r.get("warnings"))
    return [c for c in r["snapshot"]["components"] if c["id"] == NOSE][0]["properties"]

if VALIDATE:
    s = run_sim(); print("override 834g as-is apogee", round(s["maxAltitude"], 2), flush=True)

pass  # auto mass: keep file material density
np_ = setp({"overridemass": {"enabled": False, "value": BASE_MASS}, "material": mat}  )
print("override now", np_["overridemass"], "density", np_["material"]["density"], "thick", np_.get("thickness"), [k for k in np_ if "mass" in k.lower()], flush=True)
if VALIDATE:
    s = run_sim(); print("scaled-density 179mm apogee", round(s["maxAltitude"], 2),
                         "stab", round(s["currentAerodynamics"]["stabilityCalibers"], 3), flush=True)
    p.stdin.close(); p.terminate(); sys.exit(0)

shapes = [("parabolic", 1.0), ("parabolic", 0.75), ("haack", 0.0), ("power", 0.5),
          ("ogive", 1.0), ("haack", 0.333), ("power", 0.75)]
lengths = [0.179, 0.06, 0.08, 0.10, 0.12, 0.15, 0.20, 0.25, 0.30, 0.40]
FIELDS = ["shape", "param", "length_mm", "nose_g", "apogee", "mach", "vmax", "stab_cal", "cg_m", "note"]
done = set()
if os.path.exists(OUT):
    for r in csv.DictReader(open(OUT, encoding="utf-8")):
        done.add((r["shape"], float(r["param"]), int(r["length_mm"])))
new = not os.path.exists(OUT)
with open(OUT, "a", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=FIELDS, restval="")
    if new: w.writeheader()
    for sh, prm in shapes:
        for L in lengths:
            if (sh, float(prm), round(L * 1000)) in done: continue
            pr = setp({"shape": sh, "shapeparameter": prm, "length": L})
            assert pr["shape"] == sh and abs(pr["length"] - L) < 1e-9 and not pr["overridemass"]["enabled"], pr
            row = dict(shape=sh, param=prm, length_mm=round(L * 1000), nose_g=round(pr["overridemass"]["value"] * 1000, 1))
            s = None
            for attempt in range(2):
                try:
                    s = run_sim(); break
                except RuntimeError as e:
                    err = str(e)[:120]
            if s is None:
                row["note"] = "sim failed twice: " + err
            else:
                row.update(apogee=round(s["maxAltitude"], 1), mach=round(s["maxMachNumber"], 3),
                           vmax=round(s["maxVelocity"], 1),
                           stab_cal=round(s["currentAerodynamics"]["stabilityCalibers"], 3),
                           cg_m=round(s["currentAerodynamics"]["cgLocation"], 4))
            w.writerow(row); f.flush(); print(row, flush=True)
p.stdin.close(); p.terminate()
