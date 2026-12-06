#!/usr/bin/env python3
"""Assemble the flasher site.

    tools/build_site.py OUT_DIR [--ewt DIR]

Reads catalog.json and writes a static site to OUT_DIR:

  index.html      the page (copied from web/)
  catalog.json    the catalog the page reads, with every build pointing at a manifest
  firmware/       images this site hosts itself
  manifests/      ESP Web Tools manifests for those images
  ewt/            ESP Web Tools, when --ewt gives the folder to copy from

A build in catalog.json is one of two kinds:

  "manifest": URL   the firmware's own repository already publishes a manifest and
                    image (for example on its GitHub Pages site). The page loads it
                    from there, so a new release needs nothing from this site.

  "release": {...}  the repository only publishes release assets. Browsers cannot
                    fetch those across origins, so this script downloads the latest
                    release's image and writes a manifest for it here. The site has
                    to be rebuilt to pick up a new release.

Needs the GitHub CLI (gh) on PATH for "release" builds. For a private repository,
set GH_TOKEN to a token that can read its releases.
"""
import argparse
import fnmatch
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def gh_json(*args):
    out = subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout
    return json.loads(out)


def host_release(fw, build, chip_family, out):
    """Download the latest release image and write a manifest for it. Returns the manifest path."""
    spec = build["release"]
    repo, pattern = spec["repo"], spec["asset"]
    rel = gh_json("release", "view", "--repo", repo, "--json", "tagName,assets")
    tag = rel["tagName"]
    names = [a["name"] for a in rel["assets"] if fnmatch.fnmatch(a["name"], pattern)]
    if len(names) != 1:
        sys.exit(f"{repo} {tag}: expected one asset matching {pattern!r}, found {names}")

    slug = f"{fw['id']}-{build['hardware']}"
    fw_dir = out / "firmware"
    fw_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["gh", "release", "download", tag, "--repo", repo, "--pattern", names[0],
         "--dir", str(fw_dir), "--clobber"],
        check=True,
    )
    image = fw_dir / f"{slug}-full.bin"
    (fw_dir / names[0]).replace(image)

    name = fw["name"] + (f" ({build['role']})" if build.get("role") else "")
    manifest = {
        "name": name,
        "version": tag.removeprefix("v"),
        "new_install_prompt_erase": True,
        # Image paths are resolved against the manifest's own URL.
        "builds": [{"chipFamily": chip_family,
                    "parts": [{"path": f"../firmware/{image.name}", "offset": 0}]}],
    }
    man_dir = out / "manifests"
    man_dir.mkdir(parents=True, exist_ok=True)
    (man_dir / f"{slug}.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"hosted  {slug}: {repo} {tag} ({image.stat().st_size} bytes)")
    return f"manifests/{slug}.json"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("out", type=Path)
    ap.add_argument("--ewt", type=Path, help="folder holding ESP Web Tools' dist/web files")
    args = ap.parse_args()

    catalog = json.loads((ROOT / "catalog.json").read_text())
    hardware = catalog["hardware"]
    out = args.out
    out.mkdir(parents=True, exist_ok=True)

    for fw in catalog["firmware"]:
        for build in fw["builds"]:
            hw = build["hardware"]
            if hw not in hardware:
                sys.exit(f"{fw['id']}: unknown hardware {hw!r}")
            if "release" in build:
                build["manifest"] = host_release(fw, build, hardware[hw]["chipFamily"], out)
                del build["release"]
            elif "manifest" in build:
                print(f"linked  {fw['id']}-{hw}: {build['manifest']}")
            else:
                sys.exit(f"{fw['id']}-{hw}: needs a manifest or a release")

    (out / "catalog.json").write_text(json.dumps(catalog, indent=2) + "\n")
    shutil.copy(ROOT / "web" / "index.html", out / "index.html")
    (out / ".nojekyll").touch()
    if args.ewt:
        shutil.copytree(args.ewt, out / "ewt", dirs_exist_ok=True)
    print(f"site written to {out}")


if __name__ == "__main__":
    main()
