# **************************************************************************** #
# Project: liborigin-mcp
# License: GNU GPL Version 3 (see LICENSE)
# Copyright (C) by the authors:
#     2026 Vitaliy Pipich <v.pipich@fz-juelich.de>
# Description: the regression check: every corpus project by every writer
# **************************************************************************** #
"""The regression check: every corpus project converted by every writer, its report compared with the expected one.

    python tests/corpus/check.py                    the public files (fetch.py first) against expected.json
    python tests/corpus/check.py --update           record their reports as expected
    python tests/corpus/check.py --list LIST --expected FILE [--update]
                                                    the projects in LIST (one path a line: private files kept out of
                                                    this repository) against FILE

A report is what a writer returns (counts, skipped, dropped graphs and why) without its target path; the qti writer's
.qti text and the JSON model are not compared, only what they say they converted.
"""

import argparse
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def reports(path, out):
    import liborigin

    result = {}
    for f in liborigin.formats():
        try:
            report = liborigin.convert(str(path), f["format"], str(out / f"x{f['extensions'][0]}"))
            report.pop("target", None)
            report.pop("renamed", None)  # names, not counts
        except Exception as error:  # a failure is a result too: compared like the rest
            report = {"error": f"{type(error).__name__}: {error}"}
        result[f["format"]] = report
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--list", help="a file of project paths (default: the public files of manifest.json)")
    parser.add_argument("--expected", help="the expected reports (default: expected.json here)")
    parser.add_argument("--update", action="store_true", help="write the reports as expected")
    args = parser.parse_args(argv)
    if args.list:
        if not args.expected:
            parser.error("--list needs --expected")
        projects = {p: Path(p) for p in Path(args.list).read_text(encoding="utf-8").splitlines() if p.strip()}
    else:
        from fetch import path_of

        manifest = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))
        projects = {e["name"]: path_of(e) for e in manifest["files"]}
    expected_path = Path(args.expected) if args.expected else HERE / "expected.json"
    expected = {} if args.update or not expected_path.exists() else json.loads(expected_path.read_text())

    actual, differ, missing = {}, 0, 0
    with tempfile.TemporaryDirectory() as tmp:
        for name, path in projects.items():
            if not path.exists():
                missing += 1
                print(f"check: {name}: missing (fetch.py)", file=sys.stderr)
                continue
            actual[name] = reports(path, Path(tmp))
            if not args.update and actual[name] != expected.get(name):
                differ += 1
                print(
                    f"check: {name}:\n  expected {json.dumps(expected.get(name))}\n  now      "
                    f"{json.dumps(actual[name])}",
                    file=sys.stderr,
                )
    if args.update:
        expected_path.write_text(
            json.dumps(actual, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8"
        )
    totals = {}
    for formats in actual.values():
        for key in ("graphs", "graphs3d", "curves"):
            totals[key] = totals.get(key, 0) + formats.get("qti", {}).get(key, 0)
    print(
        f"check: {len(actual)} projects, qti {totals}, {differ} differ, {missing} missing"
        + (f"; written to {expected_path}" if args.update else "")
    )
    return 1 if differ or missing else 0


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    raise SystemExit(main())
