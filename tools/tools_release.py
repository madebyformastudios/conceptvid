"""Upload a file to this repo's "tools" release (created if missing). usage: python3 tools/tools_release.py <file>
env: GITHUB_TOKEN, GITHUB_REPOSITORY. Used to keep a copy of Blender inside GitHub so CI never depends on blender.org."""
import json, os, sys, urllib.error, urllib.request

path = sys.argv[1]
repo, tok = os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"]
H = {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"}


def api(url, method="GET", data=None, headers=None):
    req = urllib.request.Request(url, method=method, data=data, headers=dict(H, **(headers or {})))
    return json.load(urllib.request.urlopen(req, timeout=1800))


try:
    rel = api(f"https://api.github.com/repos/{repo}/releases/tags/tools")
except urllib.error.HTTPError as e:
    if e.code != 404:
        raise
    rel = api(f"https://api.github.com/repos/{repo}/releases", "POST",
              json.dumps({"tag_name": "tools", "name": "Tools (used by CI)", "prerelease": True,
                          "body": "Blender for the render workflow, checked against blender.org's SHA-256."}).encode())
name = os.path.basename(path)
if any(a["name"] == name for a in rel.get("assets", [])):
    print("already in tools release:", name)
    sys.exit(0)
with open(path, "rb") as fh:
    api(f"https://uploads.github.com/repos/{repo}/releases/{rel['id']}/assets?name={name}", "POST", fh.read(),
        {"Content-Type": "application/x-xz"})
print("uploaded to tools release:", name)
