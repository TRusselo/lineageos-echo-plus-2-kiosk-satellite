#!/usr/bin/env python3
"""Publish a signed lidar release on GitHub.

usage: scripts/ci/publish.py <release> <zip>

Needs GITHUB_TOKEN with write access to the contents of GITHUB_REPO only.
The release stays a draft until every file is up and has the right size, so
an Echo never sees half of one.
"""
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

REPO = os.environ.get("GITHUB_REPO", "TRusselo/lineageos-echo-plus-2-kiosk-satellite")
API = f"https://api.github.com/repos/{REPO}"


def call(method, url, data=None, content_type="application/json", length=None):
    headers = {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
               "Accept": "application/vnd.github+json", "Content-Type": content_type}
    if length is not None:
        headers["Content-Length"] = str(length)
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(request, timeout=1800) as response:
        body = response.read()
    return json.loads(body) if body else None


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    release, image = sys.argv[1], Path(sys.argv[2])
    tag = f"lidar-{release}"
    files = [image, Path(f"{image}.sig"), Path(f"{image}.sha256")]
    for file in files:
        if not file.is_file() or not file.stat().st_size:
            sys.exit(f"ERROR: no {file}")
    for old in call("GET", f"{API}/releases?per_page=100"):
        if old["tag_name"] == tag:
            if not old["draft"]:
                sys.exit(f"ERROR: {tag} is already published")
            call("DELETE", f"{API}/releases/{old['id']}")  # an earlier run that did not finish
    draft = call("POST", f"{API}/releases", json.dumps({
        "tag_name": tag, "name": f"Echo Plus (2nd gen) {release}", "draft": True,
        "body": sys.stdin.read()}).encode())
    upload = draft["upload_url"].split("{")[0]
    for file in files:
        size = file.stat().st_size
        with file.open("rb") as stream:
            asset = call("POST", f"{upload}?name={file.name}", stream, "application/octet-stream", size)
        if asset["size"] != size or asset["state"] != "uploaded":
            sys.exit(f"ERROR: {file.name} did not upload completely")
    done = call("PATCH", f"{API}/releases/{draft['id']}", json.dumps({"draft": False}).encode())
    print(f"Published {done['html_url']}")


if __name__ == "__main__":
    try:
        main()
    except urllib.error.HTTPError as error:
        sys.exit(f"ERROR: GitHub answered {error.code} for {error.url}: {error.read().decode(errors='replace')[:500]}")
