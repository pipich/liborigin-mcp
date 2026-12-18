# **************************************************************************** #
# Project: liborigin-mcp
# License: GNU GPL Version 3 (see LICENSE)
# Copyright (C) by the authors:
#     2026 Vitaliy Pipich <v.pipich@fz-juelich.de>
# Description: tests: the MCP server over HTTP
# **************************************************************************** #
"""liborigin-mcp over HTTP: the transport, the local and the internal mode."""

import base64
import http.client
import json
import threading

import pytest
from liborigin.mcp_http import Server, _clean, _plain, configure


@pytest.fixture
def start():
    servers = []

    def run(**config):
        server = Server(configure(dict({"bind": "127.0.0.1:0"}, **config)))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servers.append(server)
        return Client(server.server_port)

    yield run
    for server in servers:
        server.shutdown()
        server.server_close()


class Client:
    def __init__(self, port):
        self.port, self.session = port, None

    def request(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=60)
        headers = dict(
            {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}, **(headers or {})
        )
        if self.session and "Mcp-Session-Id" not in headers:
            headers["Mcp-Session-Id"] = self.session
        data = body if isinstance(body, bytes) else (json.dumps(body).encode() if body is not None else None)
        connection.request(method, path, data, headers)
        response = connection.getresponse()
        raw = response.read()
        connection.close()
        return response.status, dict(response.getheaders()), raw

    def rpc(self, method, params=None, i=1, headers=None):
        status, head, raw = self.request(
            "POST", "/mcp", {"jsonrpc": "2.0", "id": i, "method": method, "params": params or {}}, headers
        )
        return status, head, json.loads(raw) if raw else None

    def initialize(self):
        status, head, reply = self.rpc("initialize", {"protocolVersion": "2025-06-18"})
        assert status == 200 and reply["result"]["protocolVersion"] == "2025-06-18"
        self.session = head["Mcp-Session-Id"]
        assert self.request("POST", "/mcp", {"jsonrpc": "2.0", "method": "notifications/initialized"})[0] == 202
        return reply

    def tool(self, tool, **arguments):
        status, _, reply = self.rpc("tools/call", {"name": tool, "arguments": arguments})
        assert status == 200, reply
        content = reply["result"]["content"][0]["text"]
        return (content, True) if reply["result"].get("isError") else (json.loads(content), False)


def test_local(start, examples, tmp_path):
    client = start()
    assert client.rpc("tools/list")[0] == 400  # no session yet
    client.initialize()
    names = {t["name"] for t in client.rpc("tools/list")[2]["result"]["tools"]}
    assert "project_summary" in names and "upload_project" not in names
    summary, error = client.tool("project_summary", path=str(examples / "2folder-with-graphs.opj"))
    assert not error and summary["graphs"] == 2
    target = tmp_path / "x.qti"
    report, error = client.tool(
        "convert", path=str(examples / "2folder-with-graphs.opj"), format="qti", target=str(target)
    )
    assert not error and target.exists() and report["graphs"] == 2
    assert client.request("GET", "/mcp")[0] == 405
    assert client.rpc("ping", headers={"Origin": "https://evil.example"})[0] == 403
    assert client.rpc("ping", headers={"Host": "evil.example:80"})[0] == 403
    assert client.rpc("ping", headers={"Origin": "http://localhost:6274"})[0] == 200
    assert client.rpc("ping", headers={"MCP-Protocol-Version": "1999-01-01"})[0] == 400
    assert client.rpc("ping", headers={"Mcp-Session-Id": "nope"})[0] == 404
    assert client.request("POST", "/upload", b"x")[0] == 404
    assert client.request("DELETE", "/mcp")[0] == 204
    assert client.rpc("ping")[0] == 404


def test_configure():
    with pytest.raises(ValueError, match="listens on 127.0.0.1"):
        configure({"bind": "0.0.0.0:8765", "mode": "local"})
    with pytest.raises(ValueError, match="allowed_networks"):
        configure({"bind": "0.0.0.0:8765"})
    with pytest.raises(ValueError, match="unknown settings"):
        configure({"port": 1})
    assert configure({"bind": "0.0.0.0:8765", "allowed_networks": ["10.0.0.0/8"]})["mode"] == "internal"
    assert configure(bind="8000")["bind"] == "127.0.0.1:8000"


def _internal(start, root, **config):
    return start(mode="internal", allowed_networks=["127.0.0.0/8"], roots=[str(root)], **config)


def test_internal(start, examples, tmp_path):
    client = _internal(start, examples, storage=str(tmp_path / "storage"))
    client.initialize()
    tools = {t["name"]: t for t in client.rpc("tools/list")[2]["result"]["tools"]}
    assert {"upload_project", "list_projects"} <= set(tools)
    assert "target" not in tools["convert"]["inputSchema"]["properties"]
    projects, _ = client.tool("list_projects")
    assert any(p.endswith("2folder-with-graphs.opj") for p in projects["projects"])
    summary, error = client.tool("project_summary", path=str(examples / "2folder-with-graphs.opj"))
    assert not error and summary["graphs"] == 2
    message, error = client.tool("project_summary", path=str(tmp_path))  # outside the roots
    assert error and "reads projects under" in message
    data = (examples / "data+graph-7.0.opj").read_bytes()
    upload, _ = client.tool("upload_project", name="../../my data.opj", content_base64=base64.b64encode(data).decode())
    assert upload["file"].startswith("upload:") and upload["file"].endswith("/my data.opj")
    report, error = client.tool("convert", path=upload["file"], format="qti", target="/etc/x.qti")
    assert not error and "target" not in report and report["download"].startswith("http://127.0.0.1:")
    path = report["download"].split(str(client.port), 1)[1]
    status, head, raw = client.request("GET", path)
    assert status == 200 and raw.startswith(b"QtiPlot 0.9.8 project file")
    assert client.request("GET", path.rsplit("/", 1)[0] + "/..%2F..%2Fx")[0] == 404
    status, _, raw = client.request("POST", "/upload?name=b.opj", data, {"Content-Type": "application/octet-stream"})
    assert status == 200 and json.loads(raw)["file"].endswith("/b.opj")
    message, error = client.tool("project_summary", path="upload:AAAAAAAAAAAAAAAAAAAA/none.opj")
    assert error and "no such upload" in message
    for name in ("C:\\Users\\p.opj", "x\\..\\..\\p.opj", "C:p.opj", ".p.opj"):  # on Windows: out of the storage
        message, error = client.tool("project_summary", path=f"upload:AAAAAAAAAAAAAAAAAAAA/{name}")
        assert error and "not an upload" in message, name
    folder = path.rsplit("/", 1)[0]
    for name in ("C%3Akey.pem", "a%5C..%5C..%5Cx", "C%3A%5Cx"):
        assert client.request("GET", f"{folder}/{name}")[0] == 404, name


def test_storage_names():
    for name in ("C:key.pem", "C:\\x", "a\\..\\x", "../x", "a/b", ".x", "", "a\x00b"):
        assert not _plain(name) and _plain(_clean(name, "d")), name
    assert _plain("my data (2).opj") and _clean("my data (2).opj", "d") == "my data (2).opj"


def test_internal_limits(start, examples, tmp_path):
    client = _internal(start, examples, max_upload_mb=0.001, parse_timeout=0.001, requests_per_minute=8)
    client.initialize()  # 2 requests
    assert client.request("POST", "/upload", b"x" * 2000)[0] == 413
    message, error = client.tool("project_summary", path=str(examples / "crash.opj"))
    assert error and "longer than" in message
    statuses = [client.rpc("ping")[0] for _ in range(6)]
    assert statuses[-1] == 429


def test_internal_network(start, examples):
    client = start(mode="internal", allowed_networks=["10.0.0.0/8"], roots=[str(examples)])
    assert client.rpc("initialize")[0] == 403


def test_temporary_storage(examples, tmp_path):
    settings = dict(mode="internal", allowed_networks=["127.0.0.0/8"], roots=[str(examples)], bind="127.0.0.1:0")
    server = Server(configure(settings))
    temporary = server.files.storage
    assert temporary.is_dir()
    server.server_close()
    assert not temporary.exists()
    server = Server(configure(dict(settings, storage=str(tmp_path / "kept"))))
    server.server_close()
    assert (tmp_path / "kept").is_dir()
