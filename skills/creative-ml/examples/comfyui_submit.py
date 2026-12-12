"""Queue a ComfyUI workflow from a script (code-only: needs a running ComfyUI server, not available here).
Export your graph from the ComfyUI menu in *API format* (workflow_api.json), then patch inputs per run.
Stdlib only. Usage: python3 comfyui_submit.py workflow_api.json --set 6.text="neon moss" --set 3.seed=42
                    [--server 127.0.0.1:8188] [--out results/]
Talks to a local server only; if you use a hosted service, read its key from an env var, never from code."""
import argparse, json, os, time, urllib.parse, urllib.request, uuid


def http(server, path, data=None):
    req = urllib.request.Request(f"http://{server}{path}", data=json.dumps(data).encode() if data else None,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        return r.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("workflow"); ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--server", default="127.0.0.1:8188"); ap.add_argument("--out", default="comfy_out")
    a = ap.parse_args()
    wf = json.load(open(a.workflow))
    for s in a.set:                                     # node_id.input=value  (value parsed as JSON if possible)
        key, val = s.split("=", 1); node, inp = key.split(".", 1)
        try: val = json.loads(val)
        except json.JSONDecodeError: pass
        wf[node]["inputs"][inp] = val
    pid = json.loads(http(a.server, "/prompt", {"prompt": wf, "client_id": str(uuid.uuid4())}))["prompt_id"]
    while True:                                         # poll /history (websocket /ws?clientId= is the push option)
        hist = json.loads(http(a.server, f"/history/{pid}"))
        if pid in hist: break
        time.sleep(1.0)
    os.makedirs(a.out, exist_ok=True)
    for node in hist[pid]["outputs"].values():
        for img in node.get("images", []):
            qs = urllib.parse.urlencode({k: img[k] for k in ("filename", "subfolder", "type")})
            open(os.path.join(a.out, img["filename"]), "wb").write(http(a.server, f"/view?{qs}"))
            print("saved", img["filename"])


if __name__ == "__main__":
    main()
