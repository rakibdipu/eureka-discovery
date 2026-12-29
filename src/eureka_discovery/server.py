"""Minimal stdlib HTTP JSON server for `ServiceRegistry`."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Optional
from urllib.parse import parse_qs, urlparse

from .registry import ServiceRegistry


def make_handler(registry: ServiceRegistry) -> type[BaseHTTPRequestHandler]:
    class RegistryHandler(BaseHTTPRequestHandler):
        def _send_json(self, code: int, payload: Any) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            return json.loads(raw.decode("utf-8"))

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path == "/health":
                self._send_json(200, {"status": "ok"})
                return
            if parsed.path == "/services":
                self._send_json(200, registry.list_services())
                return
            if parsed.path.startswith("/services/"):
                svc_name = parsed.path[len("/services/") :]
                qs = parse_qs(parsed.query)
                tag = qs.get("tag", [None])[0]
                hits = [inst.to_dict() for inst in registry.discover(svc_name, tag=tag)]
                self._send_json(200, {"service": svc_name, "instances": hits})
                return
            self._send_json(404, {"error": "not_found"})

        def do_POST(self) -> None:  # noqa: N802
            try:
                data = self._read_json()
            except (ValueError, json.JSONDecodeError):
                self._send_json(400, {"error": "invalid_json"})
                return

            if self.path == "/register":
                required = ("service_name", "host", "port")
                if not all(k in data for k in required):
                    self._send_json(400, {"error": "missing_required_fields"})
                    return
                inst = registry.register(
                    service_name=str(data["service_name"]),
                    host=str(data["host"]),
                    port=int(data["port"]),
                    instance_id=data.get("instance_id"),
                    tags=data.get("tags"),
                    metadata=data.get("metadata"),
                    ttl_seconds=float(data.get("ttl_seconds", 30.0)),
                )
                self._send_json(201, inst.to_dict())
                return

            if self.path == "/heartbeat":
                ok = registry.heartbeat(
                    str(data.get("service_name", "")),
                    str(data.get("instance_id", "")),
                )
                self._send_json(200 if ok else 404, {"ok": ok})
                return

            if self.path == "/deregister":
                ok = registry.deregister(
                    str(data.get("service_name", "")),
                    str(data.get("instance_id", "")),
                )
                self._send_json(200 if ok else 404, {"ok": ok})
                return

            self._send_json(404, {"error": "not_found"})

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

    return RegistryHandler


def create_server(
    host: str = "127.0.0.1",
    port: int = 8761,
    registry: Optional[ServiceRegistry] = None,
) -> ThreadingHTTPServer:
    reg = registry or ServiceRegistry()
    return ThreadingHTTPServer((host, port), make_handler(reg))
