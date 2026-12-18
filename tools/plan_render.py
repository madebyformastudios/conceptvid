"""CI planner: which shots need rendering (not in the frame-cache release yet) and how to split their frames.
usage: python3 tools/plan_render.py <mode> <max_jobs>    env: GITHUB_TOKEN, GITHUB_REPOSITORY, GITHUB_OUTPUT
Frames are dealt round-robin (job j gets every n-th missing frame) so heavy shots spread over all runners."""
import json, math, os, sys, time, urllib.error, urllib.request

mode, max_jobs = sys.argv[1], int(sys.argv[2])
repo, tok = os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"]


def api(path, method="GET", data=None, tries=5):
    for i in range(tries):
        try:
            req = urllib.request.Request(f"https://api.github.com/repos/{repo}{path}", method=method,
                                         data=json.dumps(data).encode() if data else None,
                                         headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"})
            return json.load(urllib.request.urlopen(req, timeout=60))
        except urllib.error.HTTPError as e:
            if e.code < 500 or i == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if i == tries - 1:
                raise
        time.sleep(10 * (i + 1))


try:
    rel = api("/releases/tags/frame-cache")
except urllib.error.HTTPError as e:
    if e.code != 404:
        raise
    rel = api("/releases", "POST", {"tag_name": "frame-cache", "name": "Frame cache (used by CI)", "prerelease": True,
                                    "body": "Rendered frames per shot. CI reuses a shot when its code has not changed."})
names, page = set(), 1
while True:
    batch = api(f"/releases/{rel['id']}/assets?per_page=100&page={page}")
    names |= {a["name"] for a in batch}
    if len(batch) < 100:
        break
    page += 1

info = json.load(open("build_info.json"))
missing, cached = [], []
for s in info["shot_ranges"]:
    z = f"{mode}-{s['name']}-{s['hash']}.zip"
    if mode == "smoke":
        z = "never-cached"  # smoke tests always render
    (cached if z in names else missing).append(dict(s, zip=z))
frames = sorted(f for s in missing for f in range(s["start"], s["end"] + 1))
n = min(max_jobs, math.ceil(len(frames) / 25)) if frames else 0
matrix = {"include": [{"job": j, "frames": ",".join(map(str, frames[j::n]))} for j in range(n)]}
json.dump({"release_id": rel["id"], "missing": missing, "cached": cached}, open("render_plan.json", "w"), indent=1)
print(f"{len(cached)} shots cached, {len(missing)} to render ({len(frames)} frames on {n} runners)")
for s in missing:
    print("  render", s["name"], s["start"], s["end"])
with open(os.environ["GITHUB_OUTPUT"], "a") as fh:
    fh.write(f"matrix={json.dumps(matrix)}\n")
    fh.write(f"todo={'true' if frames else 'false'}\n")
