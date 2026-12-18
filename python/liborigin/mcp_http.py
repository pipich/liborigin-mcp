# **************************************************************************** #
# Project: liborigin-mcp
# License: GNU GPL Version 3 (see LICENSE)
# Copyright (C) by the authors:
#     2026 Vitaliy Pipich <v.pipich@fz-juelich.de>
# Description: the MCP server over HTTP: local and internal mode
# **************************************************************************** #
"""liborigin-mcp over HTTP: MCP's Streamable HTTP transport at /mcp (JSON replies, no server-sent events).

    liborigin-mcp --http 8765                      local: 127.0.0.1:8765, as the stdio server (any path)
    liborigin-mcp --http 0.0.0.0:8765 --config internal.json      internal: for a network

Two modes, by the address it listens on:

local     127.0.0.1 / ::1 only. The tools read any path and write converted projects where they are told to, as over
          stdio: whoever reaches the server is a user of this computer.
internal  any other address (or "mode": "internal"). For the clients of `allowed_networks` (required), without
          accounts: the tools read projects under the configured `roots` (read-only) and uploads (upload_project, or
          POST /upload), never other paths; convert writes into the server's storage and gives a download link
          (GET /download/...). Each tool call parses in a subprocess with a time and a memory limit; uploads and
          downloads are deleted after `storage_hours`.

Both: the Origin header must be one of `allowed_origins` (local: also localhost's), the Host header the server's
(local), a session (Mcp-Session-Id from initialize) on every request after it, at most `requests_per_minute` per
client. TLS: `tls` {"cert", "key"}, or a reverse proxy (then `public_url` for the download links).

The configuration (JSON; every key optional, except allowed_networks for internal):

    {"bind": "0.0.0.0:8765", "mode": "internal", "allowed_networks": ["10.0.0.0/8"], "roots": ["/data/share"],
     "allowed_origins": [], "max_upload_mb": 50, "parse_timeout": 60, "parse_memory_mb": 2048, "max_parallel": 4,
     "requests_per_minute": 120, "storage": "/var/tmp/liborigin-mcp", "storage_hours": 1,
     "public_url": "https://origin.example.org", "tls": {"cert": "cert.pem", "key": "key.pem"}}
"""

import base64
import http.server
import ipaddress
import json
import multiprocessing
import os
import re
import secrets
import shutil
import socket
import sys
import tempfile
import threading
import time
import urllib.parse
from collections import defaultdict, deque
from pathlib import Path

from . import mcp_server

DEFAULTS = {
    "bind": "127.0.0.1:8765",
    "mode": None,
    "allowed_networks": [],
    "roots": [],
    "allowed_origins": [],
    "max_upload_mb": 50,
    "parse_timeout": 60,
    "parse_memory_mb": 2048,
    "max_parallel": 4,
    "requests_per_minute": 120,
    "storage": None,
    "storage_hours": 1,
    "public_url": None,
    "tls": None,
}
_LOOPBACK = ("127.0.0.1", "::1", "localhost")
_UPLOAD = "upload:"
_NAME = re.compile(r"[\w .+@()-]+")  # file names in the storage: no separators, no drive letters


def _clean(name, default):
    """A file name safe in the storage on every system."""
    if name.startswith(".") or not _NAME.fullmatch(name):
        name = re.sub(r"[^\w.+@()-]+", "_", name).lstrip(".")
    return name or default


def _plain(name):
    """Whether a client's file name can only name a file inside its folder: on Windows `C:x` and `a\\..` cannot."""
    return bool(_NAME.fullmatch(name)) and not name.startswith(".")


def _split_bind(bind):
    host, _, port = str(bind).rpartition(":")
    return (host.strip("[]") or "127.0.0.1"), int(port)


def configure(config=None, bind=None):
    """The settings: DEFAULTS, the configuration, `bind` ([HOST:]PORT) last. ValueError for a configuration that
    would open more than it says (paths of this computer on a network, a network server for everyone)."""
    settings = dict(DEFAULTS)
    unknown = set(config or {}) - set(DEFAULTS)
    if unknown:
        raise ValueError(f"unknown settings: {sorted(unknown)}")
    settings.update(config or {})
    if bind:
        settings["bind"] = bind if ":" in str(bind) else f"127.0.0.1:{bind}"
    host, port = _split_bind(settings["bind"])
    loopback = host in _LOOPBACK
    mode = settings["mode"] or ("local" if loopback else "internal")
    if mode not in ("local", "internal"):
        raise ValueError(f"mode {mode!r}: local or internal")
    if mode == "local" and not loopback:
        raise ValueError(f"local mode reads any path of this computer: it listens on 127.0.0.1 or ::1 only, not {host}")
    networks = [ipaddress.ip_network(n, strict=False) for n in settings["allowed_networks"]]
    if mode == "internal" and not networks:
        raise ValueError('internal mode: give allowed_networks, the clients\' networks (e.g. ["10.0.0.0/8"])')
    if mode == "local":
        networks = [ipaddress.ip_network("127.0.0.0/8"), ipaddress.ip_network("::1/128")]
    roots = [Path(r).expanduser().resolve() for r in settings["roots"]]
    missing = [str(r) for r in roots if not r.is_dir()]
    if missing:
        raise ValueError(f"roots that are no folders: {missing}")
    settings.update(host=host, port=port, mode=mode, networks=networks, roots=roots)
    return settings


# ---- files: what the internal mode reads and writes -------------------------------------------------------------


class Files:
    """The internal mode's files: projects under `roots` and uploads; converted projects into the storage."""

    def __init__(self, roots, storage, max_bytes):
        self.roots, self.storage, self.max_bytes = [Path(r) for r in roots], Path(storage), max_bytes

    def state(self):
        return {"roots": [str(r) for r in self.roots], "storage": str(self.storage), "max_bytes": self.max_bytes}

    def readable(self, path):
        """The file of a tool's `path`: 'upload:<id>/<name>', or a path under one of the roots."""
        if path.startswith(_UPLOAD):
            ident, _, name = path[len(_UPLOAD) :].partition("/")
            if not re.fullmatch(r"[A-Za-z0-9_-]{16,}", ident) or not _plain(name):
                raise ValueError(f"not an upload: {path}")
            target = self.storage / "uploads" / ident / name
            if not target.is_file():
                raise ValueError(f"no such upload (or it expired): {path}")
            return str(target)
        resolved = Path(path).expanduser().resolve()
        for root in self.roots:
            if resolved == root or root in resolved.parents:
                return str(resolved)
        folders = ", ".join(str(r) for r in self.roots) or "no folder"
        raise PermissionError(f"{path}: this server reads projects under {folders} and uploads (upload_project) only")

    def store(self, name, data):
        """An upload: 'upload:<id>/<name>'."""
        name = _clean(os.path.basename(name or ""), "project.opj")
        if len(data) > self.max_bytes:
            raise ValueError(f"the upload has {len(data)} bytes; this server takes at most {self.max_bytes}")
        ident = secrets.token_urlsafe(16)
        folder = self.storage / "uploads" / ident
        folder.mkdir(parents=True)
        (folder / name).write_bytes(data)
        return {"file": f"{_UPLOAD}{ident}/{name}", "size": len(data)}

    def convert(self, source, format, options):
        """Convert into the storage; the report with "download" (a path on this server) instead of "target"."""
        from .export import convert, writer

        w = writer(format)
        ident = secrets.token_urlsafe(16)
        folder = self.storage / "downloads" / ident
        folder.mkdir(parents=True)
        target = folder / (_clean(Path(source).stem, "project") + w.extensions[0])
        report = convert(source, w.name, str(target), **options)
        report.pop("target", None)
        report.update(download=f"/download/{ident}/{urllib.parse.quote(target.name)}", size=target.stat().st_size)
        return report

    def projects(self, limit=2000):
        out = []
        for root in self.roots:
            for dirpath, dirnames, filenames in os.walk(root):
                dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
                out += [os.path.join(dirpath, f) for f in sorted(filenames) if f.lower().endswith(".opj")]
                if len(out) >= limit:
                    return {"projects": out[:limit], "truncated": True}
        return {"projects": out, "truncated": False}

    def clean(self, hours):
        """Delete uploads and downloads older than `hours`."""
        limit = time.time() - hours * 3600
        for kind in ("uploads", "downloads"):
            for folder in (self.storage / kind).glob("*"):
                if folder.stat().st_mtime < limit:
                    shutil.rmtree(folder, ignore_errors=True)


def _worker(connection, name, arguments, files_state, memory_mb):
    """A tool call in a subprocess: liborigin parses projects from others, and a file can crash it or eat memory."""
    try:
        import resource

        limit = memory_mb * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
    except (ImportError, ValueError, OSError):  # Windows; macOS does not limit the address space
        pass
    try:
        mcp_server._files = Files(**files_state)
        connection.send(("ok", mcp_server.TOOLS[name][0](**arguments)))
    except BaseException as error:  # noqa: B036 (MemoryError too)
        connection.send(("error", f"{type(error).__name__}: {error}"))


# ---- the server ---------------------------------------------------------------------------------------------------


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, settings):
        self.settings = s = settings
        self.address_family = socket.AF_INET6 if ":" in s["host"] else socket.AF_INET
        super().__init__((s["host"], s["port"]), Handler)
        if s["tls"]:
            import ssl

            context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            context.load_cert_chain(s["tls"]["cert"], s["tls"]["key"])
            self.socket = context.wrap_socket(self.socket, server_side=True)
        self.internal = s["mode"] == "internal"
        self.sessions, self.requests, self.lock = {}, defaultdict(deque), threading.Lock()
        self.slots = threading.BoundedSemaphore(s["max_parallel"])
        self.max_bytes = int(s["max_upload_mb"] * 1024 * 1024)
        self.files, self.temporary = None, None
        if self.internal:
            if not s["storage"]:
                self.temporary = Path(tempfile.mkdtemp(prefix="liborigin-mcp-"))
            storage = Path(s["storage"]) if s["storage"] else self.temporary
            storage.mkdir(parents=True, exist_ok=True)
            self.files = Files(s["roots"], storage, self.max_bytes)
            self.tools = dict(mcp_server.TOOLS, **_internal_tools(self))
            threading.Thread(target=self._clean, daemon=True).start()
        else:
            self.tools = mcp_server.TOOLS

    def server_close(self):
        """Also deletes the temporary storage (none configured): its uploads and downloads end with the server."""
        super().server_close()
        if self.temporary:
            shutil.rmtree(self.temporary, ignore_errors=True)

    def _clean(self):
        while True:
            time.sleep(600)
            self.files.clean(self.settings["storage_hours"])
            with self.lock:
                limit = time.time() - self.settings["storage_hours"] * 3600
                for ident in [i for i, seen in self.sessions.items() if seen < limit]:
                    del self.sessions[ident]

    def call(self, name, arguments):
        """A tool call: in this process (local; upload_project, list_projects), else in a subprocess."""
        if not self.internal or name in ("upload_project", "list_projects", "list_formats"):
            return self.tools[name][0](**arguments)
        if not self.slots.acquire(timeout=self.settings["parse_timeout"]):
            raise RuntimeError("the server is busy: try again")
        try:
            context = multiprocessing.get_context("spawn")
            parent, child = context.Pipe(duplex=False)
            process = context.Process(
                target=_worker,
                daemon=True,
                args=(child, name, arguments, self.files.state(), self.settings["parse_memory_mb"]),
            )
            process.start()
            child.close()
            try:
                if not parent.poll(self.settings["parse_timeout"]):
                    raise TimeoutError(f"{name} took longer than {self.settings['parse_timeout']} s")
                status, value = parent.recv()
            except EOFError:
                raise RuntimeError("the project crashed the parser") from None
            finally:
                if process.is_alive():
                    process.kill()
                process.join(5)
            if status == "error":
                raise RuntimeError(value)
            return value
        finally:
            self.slots.release()


_TEXT = {"type": "string"}


def _internal_tools(server):
    files = server.files

    def upload_project(name, content_base64):
        try:
            data = base64.b64decode(content_base64, validate=True)
        except ValueError:
            raise ValueError("content_base64 is not base64") from None
        return files.store(name, data)

    def list_projects():
        return files.projects()

    path = {
        "type": "string",
        "description": "a project: a path under the server's folders (list_projects) or an "
        "upload ('upload:...' from upload_project)",
    }
    tools = {
        "upload_project": (
            upload_project,
            f"Upload an Origin project (its bytes base64; at most "
            f"{server.settings['max_upload_mb']} MB): returns its 'file' for the other tools' "
            f"path. Kept {server.settings['storage_hours']} h.",
            {"name": _TEXT, "content_base64": _TEXT},
            ["name", "content_base64"],
        ),
        "list_projects": (list_projects, "The Origin projects (.opj) in the server's folders.", {}, []),
    }
    for name, (function, description, properties, required) in mcp_server.TOOLS.items():
        if "path" in properties:
            properties = dict(properties, path=path)
        if name in ("convert", "convert_to_qti"):
            properties = {k: v for k, v in properties.items() if k not in ("target", "overwrite")}
            description = (
                description.split(";")[0] + ": written on the server, the reply's 'download' is its "
                "link (kept a while). Returns what was converted, skipped and left out."
            )
        tools[name] = (function, description, properties, required)
    return tools


class Handler(http.server.BaseHTTPRequestHandler):
    server_version = "liborigin-mcp"
    protocol_version = "HTTP/1.1"

    # -- checks --
    def _client_allowed(self):
        address = ipaddress.ip_address(self.client_address[0].split("%")[0])
        if address.version == 6 and address.ipv4_mapped:
            address = address.ipv4_mapped
        return any(address in network for network in self.server.settings["networks"])

    def _origin_allowed(self):
        origin = self.headers.get("Origin")
        if not origin:
            return True
        if origin in self.server.settings["allowed_origins"]:
            return True
        host = urllib.parse.urlsplit(origin).hostname
        return not self.server.internal and host in _LOOPBACK

    def _host_allowed(self):
        """Local: the Host header names this computer (a DNS-rebinding page names its own host)."""
        if self.server.internal:
            return True
        host = urllib.parse.urlsplit("//" + (self.headers.get("Host") or "")).hostname
        return host in _LOOPBACK

    def _rate_allowed(self):
        now, window = time.time(), self.server.requests[self.client_address[0]]
        with self.server.lock:
            while window and window[0] < now - 60:
                window.popleft()
            if len(window) >= self.server.settings["requests_per_minute"]:
                return False
            window.append(now)
        return True

    def _check(self):
        if not self._client_allowed():
            return self._send(403, {"error": "this server does not serve your network"})
        if not self._origin_allowed() or not self._host_allowed():
            return self._send(403, {"error": "origin or host not allowed"})
        if not self._rate_allowed():
            return self._send(429, {"error": "too many requests: try again in a minute"})
        return True

    DRAIN_BYTES = 1 << 20

    def parse_request(self):
        self._body_read = False
        return super().parse_request()

    def _body(self, limit):
        length = int(self.headers.get("Content-Length") or 0)
        if length > limit:
            self._send(413, {"error": f"at most {limit} bytes"})
            return None
        self._body_read = True
        return self.rfile.read(length)

    def _drain(self):
        """Read an unread request body (at most DRAIN_BYTES, 2 s) before an error response: closing a socket with
        unread data makes Windows reset the connection, and the client loses the response."""
        if getattr(self, "_body_read", True):
            return
        self._body_read = True
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return
        if not 0 < length <= self.DRAIN_BYTES:
            return
        timeout = self.connection.gettimeout()
        try:
            self.connection.settimeout(2)
            while length > 0:
                chunk = self.rfile.read(min(length, 65536))
                if not chunk:
                    break
                length -= len(chunk)
        except OSError:
            pass
        finally:
            self.connection.settimeout(timeout)

    def _send(self, status, body=None, headers=None, raw=None, content_type="application/json"):
        data = raw if raw is not None else (b"" if body is None else json.dumps(body, ensure_ascii=False).encode())
        if status >= 400:
            self._drain()
        self.send_response(status)
        if status >= 400:  # the request's body may be unread: no next request on this connection
            self.send_header("Connection", "close")
            self.close_connection = True
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        if data or status not in (202, 204):
            self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if data and self.command != "HEAD":
            self.wfile.write(data)
        return False

    def log_message(self, format, *args):
        sys.stderr.write(f"liborigin-mcp {self.client_address[0]} {format % args}\n")

    # -- MCP --
    def _session(self, messages):
        """The request's session: required after initialize; None when it is an initialize."""
        ident = self.headers.get("Mcp-Session-Id")
        if any(isinstance(m, dict) and m.get("method") == "initialize" for m in messages):
            return None
        if not ident:
            self._send(400, {"error": "Mcp-Session-Id missing: initialize first"})
            return False
        with self.server.lock:
            if ident not in self.server.sessions:
                self._send(404, {"error": "unknown or expired session: initialize again"})
                return False
            self.server.sessions[ident] = time.time()
        return ident

    def do_POST(self):
        path = urllib.parse.urlsplit(self.path).path
        if path == "/upload":
            return self._upload()
        if path != "/mcp":
            return self._send(404, {"error": "MCP is at /mcp"})
        if not self._check():
            return
        version = self.headers.get("MCP-Protocol-Version")
        if version and version not in mcp_server.PROTOCOLS:
            return self._send(400, {"error": f"protocol version {version} not supported"})
        body = self._body(self.server.max_bytes * 4 // 3 + 65536)  # an upload's base64 and the message around it
        if body is None:
            return
        try:
            message = json.loads(body)
        except ValueError as error:
            return self._send(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(error)}})
        messages = message if isinstance(message, list) else [message]
        session = self._session(messages)
        if session is False:
            return
        headers = {}
        if session is None:
            session = secrets.token_urlsafe(24)
            with self.server.lock:
                self.server.sessions[session] = time.time()
            headers["Mcp-Session-Id"] = session
        replies = [
            r
            for r in (
                mcp_server.reply(m, tools=self.server.tools, call=self._call, instructions=self._instructions())
                for m in messages
            )
            if r
        ]
        if not replies:
            return self._send(202, headers=headers)
        self._send(200, replies if isinstance(message, list) else replies[0], headers)

    def _instructions(self):
        if not self.server.internal:
            return None
        return (
            "Reads Origin project files (.opj) on this server: list_projects gives those in its folders; "
            "upload_project takes one of yours. Start with project_summary or list_windows; convert gives a "
            "download link. The liborigin://docs resources describe the Python API."
        )

    def _call(self, name, arguments):
        result = self.server.call(name, arguments)
        if isinstance(result, dict) and isinstance(result.get("download"), str):
            result["download"] = self._base_url() + result["download"]
        return result

    def _base_url(self):
        if self.server.settings["public_url"]:
            return self.server.settings["public_url"].rstrip("/")
        scheme = "https" if self.server.settings["tls"] else "http"
        host = self.headers.get("Host") or f"{self.server.settings['host']}:{self.server.server_port}"
        return f"{scheme}://{host}"

    def do_GET(self):
        path = urllib.parse.urlsplit(self.path).path
        if path == "/mcp":
            return self._send(405, {"error": "no server-sent events: POST to /mcp"}, {"Allow": "POST, DELETE"})
        if path.startswith("/download/") and self.server.internal:
            if not self._check():
                return
            match = re.fullmatch(r"/download/([A-Za-z0-9_-]{16,})/([^/]+)", path)
            name = urllib.parse.unquote(match.group(2)) if match else ""
            if not _plain(name):
                return self._send(404, {"error": "no such download (or it expired)"})
            target = self.server.files.storage / "downloads" / match.group(1) / name
            if not target.is_file():
                return self._send(404, {"error": "no such download (or it expired)"})
            return self._send(
                200,
                raw=target.read_bytes(),
                content_type="application/octet-stream",
                headers={"Content-Disposition": f'attachment; filename="{target.name}"'},
            )
        return self._send(404, {"error": "MCP is at /mcp"})

    def do_DELETE(self):
        if urllib.parse.urlsplit(self.path).path != "/mcp":
            return self._send(404, {"error": "MCP is at /mcp"})
        if not self._check():
            return
        with self.server.lock:
            found = self.server.sessions.pop(self.headers.get("Mcp-Session-Id") or "", None)
        self._send(204 if found else 404)

    def _upload(self):
        """POST /upload?name=project.opj with the file's bytes: {"file": "upload:..."} for the tools' path."""
        if not self.server.internal:
            return self._send(404, {"error": "uploads: internal mode only (local tools read paths)"})
        if not self._check():
            return
        data = self._body(self.server.max_bytes)
        if data is None:
            return
        name = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get("name", ["project.opj"])[0]
        try:
            self._send(200, self.server.files.store(name, data))
        except ValueError as error:
            self._send(413, {"error": str(error)})


def serve(bind=None, config_path=None):
    config = json.loads(Path(config_path).read_text(encoding="utf-8")) if config_path else {}
    try:
        settings = configure(config, bind)
    except ValueError as error:
        print(f"liborigin-mcp: {error}", file=sys.stderr)
        return 2
    server = Server(settings)
    scheme = "https" if settings["tls"] else "http"
    print(
        f"liborigin-mcp: {settings['mode']} MCP server at {scheme}://{settings['host']}:{server.server_port}/mcp"
        + (
            f", projects under {[str(r) for r in settings['roots']]}, storage {server.files.storage}"
            if server.internal
            else ""
        ),
        file=sys.stderr,
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0
