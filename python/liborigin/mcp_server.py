# **************************************************************************** #
# Project: liborigin-mcp
# License: GNU GPL Version 3 (see LICENSE)
# Copyright (C) by the authors:
#     2026 Vitaliy Pipich <v.pipich@fz-juelich.de>
# Description: the MCP server over stdio: tools, resources
# **************************************************************************** #
"""liborigin-mcp: an MCP server (JSON-RPC 2.0) that reads Origin projects (.opj) with liborigin: over stdio, or over
HTTP (mcp_http.py, liborigin-mcp --http).

Fixed tools: no code is executed. They read projects; convert and convert_to_qti write the converted project. The
docs in liborigin/docs are served as resources.
Run it from an MCP client, e.g. Claude Code:  claude mcp add liborigin -- liborigin-mcp
"""

import json
import math
import os
import sys
from importlib import resources

from . import OriginFile, ProjectNode, _long_name, text_to_plain
from .export import convert as _convert, formats as _formats, writer as _writer
from .export.qti import opj_to_qti

PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")  # the newest first
PROTOCOL = PROTOCOLS[0]
_cache = {}  # path -> (mtime, OriginFile)
# where projects come from and converted ones go: None = this computer (any path; stdio and local HTTP), else the
# internal HTTP server's rules (mcp_http.Files: folders of the configuration, uploads, downloads)
_files = None


def _source(path):
    """The .opj file a tool reads."""
    if _files is not None:
        return _files.readable(path)
    return os.path.abspath(os.path.expanduser(path))


def _open(path):
    path = _source(path)
    if not os.path.isfile(path):
        raise ValueError(f"no such file: {path}")
    mtime = os.path.getmtime(path)
    hit = _cache.get(path)
    if hit and hit[0] == mtime:
        return hit[1]
    f = OriginFile(path)
    if not f.parse():
        raise ValueError(f"liborigin could not parse {path}")
    _cache[path] = (mtime, f)
    return f


def _windows(f, kind):
    if kind == "table":
        return [f.spread(i) for i in range(f.spreadCount())]
    if kind == "workbook":
        return [f.excel(i) for i in range(f.excelCount())]
    if kind == "matrix":
        return [f.matrix(i) for i in range(f.matrixCount())]
    if kind == "graph":
        return [f.graph(i) for i in range(f.graphCount())]
    if kind == "note":
        return [f.note(i) for i in range(f.noteCount())]
    raise ValueError(f"unknown kind {kind!r}")


def _find(f, kinds, name):
    for kind in kinds:
        for w in _windows(f, kind):
            if w.name == name:
                return kind, w
    raise ValueError(f"no {'/'.join(kinds)} window named {name!r}")


def _folders(f):
    where, folders = {}, {}
    for depth, node in f.projectTree():
        if node.type == ProjectNode.Folder:
            folders[depth] = node.name
        else:
            where[node.name] = "/".join(folders[d] for d in sorted(folders) if 0 < d < depth)
    return where


def _number(v):
    if isinstance(v, float) and not math.isfinite(v):
        return None
    return v


def _column(c):
    return {"name": c.name, "long_name": _long_name(c.comment) or None, "type": c.type.name, "rows": c.numRows}


# ---- tools ----------------------------------------------------------------------------------------------------


def project_summary(path):
    f = _open(path)
    return {
        "origin_version": f.version(),
        "tables": f.spreadCount(),
        "workbooks": f.excelCount(),
        "matrices": f.matrixCount(),
        "graphs": f.graphCount(),
        "notes": f.noteCount(),
        "functions": [
            {"name": fn.name, "formula": fn.formula, "begin": fn.begin, "end": fn.end, "points": fn.totalPoints}
            for fn in (f.function(i) for i in range(f.functionCount()))
        ],
        "results_log": bool(f.resultsLogString()),
    }


def list_windows(path, kind=None):
    f = _open(path)
    where = _folders(f)
    out = []
    for k in [kind] if kind else ["table", "workbook", "matrix", "graph", "note"]:
        for w in _windows(f, k):
            item = {"kind": k, "name": w.name, "label": w.label or None, "folder": where.get(w.name, "")}
            if k == "table":
                item["columns"], item["rows"] = len(w.columns), w.maxRows
            elif k == "workbook":
                item["sheets"] = [{"name": s.name, "columns": len(s.columns), "rows": s.maxRows} for s in w.sheets]
            elif k == "matrix":
                item["sheets"] = [{"name": s.name, "rows": s.rowCount, "columns": s.columnCount} for s in w.sheets]
            elif k == "graph":
                item["layers"] = len(w.layers)
                item["3d"] = any(layer.is3D() for layer in w.layers)
            out.append(item)
    return out


def read_table(path, name, sheet=0, max_rows=100):
    f = _open(path)
    kind, w = _find(f, ["table", "workbook"], name)
    if kind == "workbook":
        if not 0 <= sheet < len(w.sheets):
            raise ValueError(f"{name} has {len(w.sheets)} sheets")
        w = w.sheets[sheet]
    columns = []
    for c in w.columns:
        item = _column(c)
        values = c.values()
        item["values"] = [_number(v) for v in values[:max_rows]]
        item["truncated"] = len(values) > max_rows
        columns.append(item)
    return {"name": name, "sheet": sheet, "columns": columns}


def read_matrix(path, name, sheet=0, corner=5):
    f = _open(path)
    _, m = _find(f, ["matrix"], name)
    if not 0 <= sheet < len(m.sheets):
        raise ValueError(f"{name} has {len(m.sheets)} sheets")
    s = m.sheets[sheet]
    data = [v for v in s.data if math.isfinite(v)]
    rows, cols = s.rowCount, s.columnCount
    return {
        "name": name,
        "sheet": s.name,
        "rows": rows,
        "columns": cols,
        "coordinates": list(s.coordinates),
        "min": min(data) if data else None,
        "max": max(data) if data else None,
        "mean": sum(data) / len(data) if data else None,
        "corner": [[_number(s.data[r * cols + c]) for c in range(min(cols, corner))] for r in range(min(rows, corner))],
    }


def _axis(a):
    return {"min": a.min, "max": a.max, "scale": a.scale}


def graph_info(path, name):
    f = _open(path)
    _, g = _find(f, ["graph"], name)
    layers = []
    for layer in g.layers:
        curves = [
            {
                "type": c.type,
                "data": c.dataName,
                "x": c.xColumnName,
                "y": c.yColumnName,
                "z": c.zColumnName or None,
                "hidden": c.hidden,
            }
            for c in layer.curves
        ]
        layers.append(
            {
                "3d": layer.is3D(),
                "x_axis": _axis(layer.xAxis),
                "y_axis": _axis(layer.yAxis),
                "curves": curves,
                "legend": text_to_plain(layer.legend.text, layer, f) or None,
                "texts": [text_to_plain(t.text, layer, f) for t in layer.texts],
            }
        )
    return {"name": g.name, "label": g.label or None, "width": g.width, "height": g.height, "layers": layers}


def read_note(path, name):
    f = _open(path)
    if name in ("ResultsLog", "Results Log"):
        return {"name": "ResultsLog", "text": f.resultsLogString()}
    _, n = _find(f, ["note"], name)
    return {"name": n.name, "text": n.text}


def convert_to_qti(path, target=None):
    if _files is not None:
        return _files.convert(_source(path), "qti", {})
    path = os.path.abspath(os.path.expanduser(path))
    if target:
        target = os.path.abspath(os.path.expanduser(target))
    _not_source(path, target or os.path.splitext(path)[0] + ".qti")
    return opj_to_qti(path, target)


def _not_source(path, target):
    from .cli import _same

    if _same(path, target):
        raise ValueError(f"{target} is the project itself; give another target")


def list_formats():
    return _formats()


def convert(path, format, target=None, overwrite=False, results_log=True):
    w = _writer(format)
    options = {"results_log": results_log} if "results_log" in w.options else {}
    if _files is not None:
        return _files.convert(_source(path), w.name, options)
    path = os.path.abspath(os.path.expanduser(path))
    target = os.path.abspath(os.path.expanduser(target)) if target else os.path.splitext(path)[0] + w.extensions[0]
    _not_source(path, target)
    if os.path.lexists(target) and not overwrite:
        raise FileExistsError(f"{target} exists; give overwrite=true to replace it")
    return _convert(path, w.name, target, **options)


_S, _I, _B = {"type": "string"}, {"type": "integer"}, {"type": "boolean"}
_PATH = {"type": "string", "description": "path of the .opj file"}
TOOLS = {
    "project_summary": (
        project_summary,
        "Origin version, window counts, functions and whether a Results Log exists.",
        {"path": _PATH},
        ["path"],
    ),
    "list_windows": (
        list_windows,
        "Windows of the project with their folder; kind = table, workbook, matrix, graph or note (all when omitted).",
        {"path": _PATH, "kind": _S},
        ["path"],
    ),
    "read_table": (
        read_table,
        "Columns (name, long name, type X/Y/error, values) of a table or a workbook sheet.",
        {"path": _PATH, "name": _S, "sheet": _I, "max_rows": _I},
        ["path", "name"],
    ),
    "read_matrix": (
        read_matrix,
        "Dimensions, coordinates, min/max/mean and the top-left corner of a matrix sheet.",
        {"path": _PATH, "name": _S, "sheet": _I, "corner": _I},
        ["path", "name"],
    ),
    "graph_info": (
        graph_info,
        "Layers of a graph: axis ranges and scales, plotted columns, legend and labels.",
        {"path": _PATH, "name": _S},
        ["path", "name"],
    ),
    "read_note": (
        read_note,
        "Text of a note window; name ResultsLog gives the Results Log.",
        {"path": _PATH, "name": _S},
        ["path", "name"],
    ),
    "list_formats": (
        list_formats,
        "The formats convert writes: name, file extensions, what each carries over "
        "(folders, tables, matrices, notes, results_log, graphs, graphs3d) and its options.",
        {},
        [],
    ),
    "convert": (
        convert,
        "Convert the project into another format (see list_formats); target defaults to the .opj "
        "path with the format's extension. An existing target is replaced only with overwrite = true. "
        "Returns what was converted, skipped and left out (dropped, with the reason).",
        {"path": _PATH, "format": _S, "target": _S, "overwrite": _B, "results_log": _B},
        ["path", "format"],
    ),
    "convert_to_qti": (
        convert_to_qti,
        "Convert the project into a QtiSAS project (.qti); target defaults to the "
        ".opj path with .qti. Returns what was converted and skipped.",
        {"path": _PATH, "target": _S},
        ["path"],
    ),
}


# ---- resources ------------------------------------------------------------------------------------------------


def _docs():
    return resources.files(__package__).joinpath("docs")


def _resource_list():
    index = json.loads(_docs().joinpath("index.json").read_text(encoding="utf-8"))
    out = []
    for entry in index:
        for key, mime in (("markdown", "text/markdown"), ("stub", "text/x-python")):
            if entry.get(key):
                out.append(
                    {
                        "uri": f"liborigin://docs/{entry[key]}",
                        "name": entry[key],
                        "description": entry["name"] + ": " + entry["description"],
                        "mimeType": mime,
                    }
                )
    return out


def _resource_read(uri):
    for item in _resource_list():
        if item["uri"] == uri:
            text = _docs().joinpath(item["name"]).read_text(encoding="utf-8")
            return {"contents": [{"uri": uri, "mimeType": item["mimeType"], "text": text}]}
    raise ValueError(f"unknown resource {uri}")


# ---- JSON-RPC -------------------------------------------------------------------------------------------------


def _version():
    try:
        from importlib.metadata import version

        return version("liborigin-mcp")
    except Exception:
        return "0"


INSTRUCTIONS = (
    "Reads Origin project files (.opj). Start with project_summary or list_windows; the "
    "liborigin://docs resources describe the Python API."
)


def _call(name, arguments):
    return TOOLS[name][0](**arguments)


def handle(request, tools=None, call=None, instructions=None):
    """The reply's result to one JSON-RPC request. `tools`, `call` (name, arguments → result) and `instructions`:
    another server's (the HTTP server's internal mode); default this module's."""
    tools, call = tools or TOOLS, call or _call
    method, params = request.get("method"), request.get("params") or {}
    if method == "initialize":
        asked = params.get("protocolVersion")
        return {
            "protocolVersion": asked if asked in PROTOCOLS else PROTOCOL,
            "capabilities": {"tools": {}, "resources": {}},
            "serverInfo": {"name": "liborigin", "version": _version()},
            "instructions": instructions or INSTRUCTIONS,
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {
            "tools": [
                {"name": n, "description": d, "inputSchema": {"type": "object", "properties": p, "required": r}}
                for n, (_, d, p, r) in tools.items()
            ]
        }
    if method == "tools/call":
        name = params.get("name")
        if name not in tools:
            raise LookupError(f"unknown tool {name}")
        try:
            result = call(name, params.get("arguments") or {})
            return {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False, default=str)}]}
        except Exception as e:  # tool errors go back to the model, not as protocol errors
            return {"content": [{"type": "text", "text": f"{type(e).__name__}: {e}"}], "isError": True}
    if method == "resources/list":
        return {"resources": _resource_list()}
    if method == "resources/read":
        return _resource_read(params.get("uri"))
    raise LookupError(f"method not found: {method}")


def reply(request, **options):
    """The JSON-RPC reply to a request (None for a notification)."""
    if not isinstance(request, dict) or "method" not in request:
        return {
            "jsonrpc": "2.0",
            "id": request.get("id") if isinstance(request, dict) else None,
            "error": {"code": -32600, "message": "not a JSON-RPC request"},
        }
    if "id" not in request:  # notification
        return None
    try:
        return {"jsonrpc": "2.0", "id": request["id"], "result": handle(request, **options)}
    except LookupError as e:
        return {"jsonrpc": "2.0", "id": request["id"], "error": {"code": -32601, "message": str(e)}}
    except Exception as e:
        return {"jsonrpc": "2.0", "id": request["id"], "error": {"code": -32603, "message": f"{type(e).__name__}: {e}"}}


def main(argv=None):
    import argparse

    parser = argparse.ArgumentParser(
        prog="liborigin-mcp",
        description="The liborigin MCP server: over stdio, or "
        "with --http over HTTP (local: 127.0.0.1; internal: see --config).",
    )
    parser.add_argument("--http", metavar="[HOST:]PORT", help="serve MCP over HTTP at /mcp (default host 127.0.0.1)")
    parser.add_argument("--config", help="the HTTP server's configuration (JSON; see mcp_http.py)")
    args = parser.parse_args(argv)
    if args.http or args.config:
        from .mcp_http import serve

        return serve(args.http, args.config)
    out = sys.stdout
    sys.stdout = sys.stderr  # stray prints must not corrupt the protocol stream
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            answer = reply(json.loads(line))
        except json.JSONDecodeError as e:
            answer = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(e)}}
        if answer is None:
            continue
        out.write(json.dumps(answer, ensure_ascii=False) + "\n")
        out.flush()


if __name__ == "__main__":
    raise SystemExit(main())
