# **************************************************************************** #
# Project: liborigin-mcp
# License: GNU GPL Version 3 (see LICENSE)
# Copyright (C) by the authors:
#     2026 Vitaliy Pipich <v.pipich@fz-juelich.de>
# Description: tests: the MCP server over stdio
# **************************************************************************** #
"""liborigin-mcp over stdio: handshake, tools, resources."""

import json
import subprocess
import sys


def _session(requests):
    lines = "".join(json.dumps(r) + "\n" for r in requests)
    run = subprocess.run(
        [sys.executable, "-m", "liborigin.mcp_server"], input=lines, capture_output=True, text=True, timeout=60
    )
    assert run.returncode == 0, run.stderr
    return {r["id"]: r for r in map(json.loads, run.stdout.splitlines())}


def _call(i, tool, **arguments):
    return {"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": tool, "arguments": arguments}}


def test_session(examples, tmp_path):
    opj = str(examples / "2folder-with-graphs.opj")
    replies = _session(
        [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            _call(3, "project_summary", path=opj),
            _call(4, "list_windows", path=opj),
            _call(5, "read_table", path=opj, name="Book1", max_rows=3),
            _call(6, "graph_info", path=opj, name="Graph2"),
            _call(7, "convert_to_qti", path=opj, target=str(tmp_path / "x.qti")),
            _call(8, "read_table", path=opj, name="nothing"),
            {"jsonrpc": "2.0", "id": 9, "method": "resources/list"},
            {
                "jsonrpc": "2.0",
                "id": 10,
                "method": "resources/read",
                "params": {"uri": "liborigin://docs/qtisas-python-api.md"},
            },
            {"jsonrpc": "2.0", "id": 11, "method": "no/such"},
            _call(12, "list_formats"),
            _call(13, "convert", path=opj, format="qti", target=str(tmp_path / "x.qti")),
            _call(14, "convert", path=opj, format="qti", target=str(tmp_path / "x.qti"), overwrite=True),
        ]
    )
    assert len(replies) == 14  # the notification gets no reply
    assert replies[1]["result"]["serverInfo"]["name"] == "liborigin"
    assert {t["name"] for t in replies[2]["result"]["tools"]} >= {"project_summary", "read_table", "convert_to_qti"}

    def content(i):
        assert not replies[i]["result"].get("isError"), replies[i]
        return json.loads(replies[i]["result"]["content"][0]["text"])

    assert content(3)["graphs"] == 2
    windows = content(4)
    assert {w["name"]: w["folder"] for w in windows if w["kind"] == "graph"} == {
        "Graph1": "2folder-with-graphs/Folder1",
        "Graph2": "2folder-with-graphs/Folder2",
    }
    table = content(5)
    assert [c["type"] for c in table["columns"]] == ["X", "Y"] and len(table["columns"][0]["values"]) == 3
    assert content(6)["layers"][0]["legend"] == "B"
    assert content(7)["graphs"] == 2 and (tmp_path / "x.qti").exists()
    assert replies[8]["result"]["isError"]
    assert any(r["uri"].endswith(".pyi") for r in replies[9]["result"]["resources"])
    assert "opj_to_qti" in replies[10]["result"]["contents"][0]["text"]
    assert replies[11]["error"]["code"] == -32601
    assert "qti" in [f["format"] for f in content(12)]
    assert replies[13]["result"]["isError"] and "overwrite" in replies[13]["result"]["content"][0]["text"]
    assert content(14)["format"] == "qti" and content(14)["graphs"] == 2
