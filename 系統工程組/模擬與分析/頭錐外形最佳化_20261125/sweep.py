import json, subprocess, sys, time, os, csv

LIB = r"D:\AI\AI核心\AI系統\tools\openrocket-mcp-support\mcp\build\install\mcp\lib\*"
ORK = sys.argv[1]
OUT = sys.argv[2]
NOSE = "486692e7-90d9-420c-ae80-c7f82013906e"
SIM = "sim-1"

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

rpc("initialize", {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "sweep", "version": "1"}})
rpc("notifications/initialized", notify=True)
sid = call("open_or_create_document", {"path": ORK})["sessionId"]

def run_case(shape, param, length):
    r = call("mutate", {"sessionId": sid, "requests": [{"action": "set_properties", "arguments": {
        "componentId": NOSE, "properties": {"shape": shape, "shapeparameter": param, "length": length}}}]})
    if not r.get("success"): raise RuntimeError(r.get("warnings"))
    nose = [c for c in r["snapshot"]["components"] if c["id"] == NOSE][0]["properties"]
    assert nose["shape"] == shape and abs(nose["length"] - length) < 1e-9, nose
    job = call("run_simulation", {"sessionId": sid, "simulationId": SIM})
    while True:
        j = call("get_job", {"jobId": job["jobId"]})
        if j["status"] not in ("running", "queued"): break
        time.sleep(0.2)
    if j["status"] != "succeeded": raise RuntimeError(j)
    s = call("get_results", {"sessionId": sid, "simulationId": SIM})["summary"]
    aero = s["currentAerodynamics"]
    return dict(shape=shape, param=param, length_mm=round(length * 1000),
                apogee=round(s["maxAltitude"], 1), mach=round(s["maxMachNumber"], 3),
                vmax=round(s["maxVelocity"], 1), stab_cal=round(aero["stabilityCalibers"], 3))

shapes = [("parabolic", 1.0), ("conical", 0.0), ("ogive", 1.0), ("ellipsoid", 0.0),
          ("power", 0.5), ("power", 0.75), ("parabolic", 0.5), ("parabolic", 0.75),
          ("haack", 0.0), ("haack", 0.333)]
lengths = [0.179, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50, 0.60]
if len(sys.argv) > 3:
    cfg = json.loads(sys.argv[3]); shapes = [tuple(s) for s in cfg["shapes"]]; lengths = cfg["lengths"]
rows = []
with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = None
    for sh, prm in shapes:
        for L in lengths:
            row = run_case(sh, prm, L)
            rows.append(row)
            if w is None:
                w = csv.DictWriter(f, fieldnames=list(row)); w.writeheader()
            w.writerow(row); f.flush()
            print(row, flush=True)
p.stdin.close(); p.terminate()
