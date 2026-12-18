"""CI assemble step: store freshly rendered shots in the frame-cache release, fetch unchanged shots from it.
usage: python3 tools/cache_frames.py out/      (needs render_plan.json from the plan job; env GITHUB_TOKEN, GITHUB_REPOSITORY)"""
import io, json, os, sys, urllib.request, zipfile

out = sys.argv[1]
repo, tok = os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"]
plan = json.load(open("render_plan.json"))
H = {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"}
assets = {}
page = 1
while True:
    req = urllib.request.Request(f"https://api.github.com/repos/{repo}/releases/{plan['release_id']}/assets?per_page=100&page={page}", headers=H)
    batch = json.load(urllib.request.urlopen(req))
    assets.update({a["name"]: a["id"] for a in batch})
    if len(batch) < 100:
        break
    page += 1
os.makedirs(out, exist_ok=True)
for s in plan["missing"]:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
        for f in range(s["start"], s["end"] + 1):
            z.write(os.path.join(out, f"f{f:04d}.png"), f"f{f:04d}.png")  # raises if a frame is missing
    req = urllib.request.Request(f"https://uploads.github.com/repos/{repo}/releases/{plan['release_id']}/assets?name={s['zip']}",
                                 data=buf.getvalue(), method="POST", headers=dict(H, **{"Content-Type": "application/zip"}))
    urllib.request.urlopen(req).read()
    print("cached", s["zip"], f"{len(buf.getvalue()) / 1e6:.1f} MB")
for s in plan["cached"]:
    req = urllib.request.Request(f"https://api.github.com/repos/{repo}/releases/assets/{assets[s['zip']]}",
                                 headers=dict(H, Accept="application/octet-stream"))
    zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(req).read())).extractall(out)
    print("reused", s["zip"])
end = json.load(open("build_info.json"))["end_frame"]
gone = [f for f in range(1, end + 1) if not os.path.exists(os.path.join(out, f"f{f:04d}.png"))]
assert not gone, f"missing frames: {gone[:10]}..."
print("all", end, "frames present")
