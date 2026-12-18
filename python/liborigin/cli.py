# **************************************************************************** #
# Project: liborigin-mcp
# License: GNU GPL Version 3 (see LICENSE)
# Copyright (C) by the authors:
#     2026 Vitaliy Pipich <v.pipich@fz-juelich.de>
# Description: the commands origin-convert and opj2qti
# **************************************************************************** #
"""The commands: origin-convert (any registered format) and opj2qti (the format qti)."""

import argparse
import json
import sys
from pathlib import Path


def main(argv=None, format=None, prog="origin-convert"):
    from .export import format_of, formats, writer

    known = ", ".join(f["format"] for f in formats())
    parser = argparse.ArgumentParser(
        prog=prog,
        description=(
            "Convert Origin projects (.opj) to QtiSAS projects (.qti): folders, worksheets, matrices, notes and graphs."
            if format
            else f"Convert Origin projects (.opj) to other formats ({known})."
        ),
    )
    parser.add_argument("source", nargs="+", help=".opj files")
    if not format:
        parser.add_argument("-f", "--format", help=f"{known}; default: from the output's suffix")
    parser.add_argument("-o", "--output", help="the target file (one source) or folder (several sources)")
    parser.add_argument("--no-results-log", action="store_true", help="leave out the Results Log note")
    args = parser.parse_args(argv)
    out = Path(args.output) if args.output else None
    folder = out is not None and (len(args.source) > 1 or out.is_dir())
    try:
        name = format or args.format or (format_of(out) if out is not None and not folder else None)
        if name is None:
            parser.error(f"give the format (-f {known.replace(', ', '|')}) or an output file")
        w = writer(name)
    except ValueError as error:
        parser.error(str(error))
    options = {"results_log": False} if args.no_results_log and "results_log" in w.options else {}
    failed = 0
    for source in args.source:
        target = None
        if out is not None:
            target = str(out / (Path(source).stem + w.extensions[0])) if folder else str(out)
        try:
            report = {"format": w.name, **w.write(source, target, **options)}
            print(json.dumps(report, ensure_ascii=False))
            for dropped in report.get("dropped", []):
                print(f"{prog}: {source}: {dropped['window']} not converted: {dropped['reason']}", file=sys.stderr)
        except (OSError, ValueError) as error:
            failed += 1
            print(f"{prog}: {source}: {error}")
    return 1 if failed else 0


def opj2qti(argv=None):
    return main(argv, format="qti", prog="opj2qti")


if __name__ == "__main__":
    raise SystemExit(main())
