#!/usr/bin/env python3
"""Verify the bundled native PVR addon and standard app ID in an IPK."""
import io
import json
import sys
import tarfile
import subprocess
from pathlib import Path, PurePosixPath

package = Path(sys.argv[1])
# LG IPKs can use an ar or a tar outer container.
with package.open("rb") as f:
    is_ar = f.read(8) == b"!<arch>\n"
if is_ar:
    members = subprocess.check_output(["ar", "t", str(package)], text=True).splitlines()
    data = [n for n in members if n.startswith("data.tar")]
    if len(data) != 1:
        raise SystemExit(f"Unexpected IPK data archive: {data}")
    payload = subprocess.check_output(["ar", "p", str(package), data[0]])
else:
    with tarfile.open(package, "r:*") as outer:
        data = [n for n in outer.getmembers() if PurePosixPath(n.name).name.startswith("data.tar")]
        if len(data) != 1:
            raise SystemExit(f"Unexpected IPK data archive: {data}")
        payload = outer.extractfile(data[0]).read()

with tarfile.open(fileobj=io.BytesIO(payload), mode="r:*") as archive:
    entries = archive.getmembers()
    def ends(entry, suffix):
        return PurePosixPath(entry.name).parts[-len(suffix):] == suffix
    manifests = [n for n in entries if n.isfile() and ends(n, ("pvr.hts", "addon.xml"))]
    if len(manifests) != 1:
        raise SystemExit(f"Expected bundled pvr.hts manifest, got {len(manifests)}")
    libs = [n for n in entries if n.isfile() and PurePosixPath(n.name).parent.name == "pvr.hts"
            and ".so" in PurePosixPath(n.name).name]
    if not any(archive.extractfile(n).read(4) == b"\x7fELF" for n in libs):
        raise SystemExit("No native pvr.hts ELF in IPK")
    appinfo = [n for n in entries if n.isfile() and PurePosixPath(n.name).name == "appinfo.json"]
    if not any(json.load(archive.extractfile(n)).get("id") == "org.xbmc.kodi" for n in appinfo):
        raise SystemExit("Standard Kodi application ID not found")
    print("Verified standard Kodi app ID, pvr.hts manifest and native library")
