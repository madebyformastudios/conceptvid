"""CI frame cache in the frame-cache release.
  python3 tools/cache_frames.py fetch out/   -> download shots the plan marked as cached
  python3 tools/cache_frames.py store out/   -> upload freshly rendered shots (best effort: never fails the run)
  python3 tools/cache_frames.py missing out/ -> print frames still missing, comma separated
Needs render_plan.json from the plan job; env GITHUB_TOKEN, GITHUB_REPOSITORY."""
import io, json, os, sys, time, urllib.error, urllib.request, zipfile

cmd, out = sys.argv[1], sys.argv[2]
plan = json.load(open("render_plan.json"))
end = json.load(open("build_info.json"))["end_frame"]
os.makedirs(out, exist_ok=True)


def call(req, tries=5):
    for i in range(tries):
        try:
            return urllib.request.urlopen(req, timeout=600).read()
        except urllib.error.HTTPError as e:
            if e.code < 500 or i == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if i == tries - 1:
                raise
        time.sleep(15 * (i + 1))


def have(f):
    p = os.path.join(out, f"f{f:04d}.png")
    return os.path.exists(p) and os.path.getsize(p) > 0


if cmd == "missing":
    print(",".join(str(f) for f in range(1, end + 1) if not have(f)))
    sys.exit(0)

repo, tok = os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"]
H = {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"}
assets, page = {}, 1
while True:
    batch = json.loads(call(urllib.request.Request(
        f"https://api.github.com/repos/{repo}/releases/{plan['release_id']}/assets?per_page=100&page={page}", headers=H)))
    assets.update({a["name"]: a["id"] for a in batch})
    if len(batch) < 100:
        break
    page += 1

if cmd == "fetch":
    for s in plan["cached"]:
        try:
            data = call(urllib.request.Request(f"https://api.github.com/repos/{repo}/releases/assets/{assets[s['zip']]}",
                                               headers=dict(H, Accept="application/octet-stream")))
            zipfile.ZipFile(io.BytesIO(data)).extractall(out)
            print("reused", s["zip"])
        except Exception as e:  # anything not fetched is rendered by the repair step
            print("could not fetch", s["zip"], e)
elif cmd == "store":
    for s in plan["missing"]:
        if s["zip"] in assets or not all(have(f) for f in range(s["start"], s["end"] + 1)):
            continue
        try:
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
                for f in range(s["start"], s["end"] + 1):
                    z.write(os.path.join(out, f"f{f:04d}.png"), f"f{f:04d}.png")
            call(urllib.request.Request(
                f"https://uploads.github.com/repos/{repo}/releases/{plan['release_id']}/assets?name={s['zip']}",
                data=buf.getvalue(), method="POST", headers=dict(H, **{"Content-Type": "application/zip"})), tries=3)
            print("cached", s["zip"], f"{len(buf.getvalue()) / 1e6:.1f} MB")
        except Exception as e:
            print("cache upload skipped", s["zip"], e)
