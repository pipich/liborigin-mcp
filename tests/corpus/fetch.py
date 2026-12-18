# **************************************************************************** #
# Project: liborigin-mcp
# License: GNU GPL Version 3 (see LICENSE)
# Copyright (C) by the authors:
#     2026 Vitaliy Pipich <v.pipich@fz-juelich.de>
# Description: downloads the public corpus projects and checks their sha256
# **************************************************************************** #
"""Download the public Origin projects of manifest.json into files/ and check their sha256.

    python tests/corpus/fetch.py          download what is missing; check every file
    python tests/corpus/fetch.py --pin    record the sha256 of files without one (after adding them)

The files are data: they are read by liborigin, never run.
"""

import hashlib
import io
import json
import sys
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = HERE / "files"


def _get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "liborigin-mcp-corpus"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def path_of(entry):
    return FILES / entry["name"]


def main(argv):
    pin = "--pin" in argv
    manifest = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))
    archives, bad, changed = {}, 0, False
    for entry in manifest["files"]:
        target = path_of(entry)
        if not target.exists():
            if "member" in entry:
                if entry["url"] not in archives:
                    archives[entry["url"]] = zipfile.ZipFile(io.BytesIO(_get(entry["url"])))
                data = archives[entry["url"]].read(entry["member"])
            else:
                data = _get(entry["url"])
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        if "sha256" not in entry and pin:
            entry["sha256"], changed = digest, True
        elif entry.get("sha256") != digest:
            bad += 1
            print(f"fetch: {entry['name']}: sha256 {digest}, expected {entry.get('sha256')}", file=sys.stderr)
    if changed:
        (HERE / "manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"fetch: {len(manifest['files'])} files in {FILES}, {bad} not as expected")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
