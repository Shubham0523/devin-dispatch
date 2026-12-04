"""A local stand-in for the Devin v3 sessions API, for testing the pipeline without credits.

Each GET advances a session one step: new -> running -> exit/finished.
Put "[mock:fail]" in a prompt to get an error, "[mock:blocked]" to get waiting_for_user.
Nothing here pretends to be real Devin output: URLs point at example.invalid.

Use it in-process with `MockDevin().transport()` (httpx) or over HTTP with `serve(port)`.
"""
from __future__ import annotations

import json
import re
import threading
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import httpx

SESSIONS_RE = re.compile(r"^/v3/organizations/(?P<org>[^/]+)/sessions(?:/(?P<sid>[^/]+)(?P<msg>/messages)?)?$")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class MockDevin:
    def __init__(self) -> None:
        self.sessions: dict[str, dict[str, Any]] = {}
        self._lock = threading.Lock()

    def handle(self, method: str, path: str, headers: dict[str, str], body: bytes) -> tuple[int, dict[str, Any]]:
        auth = {k.lower(): v for k, v in headers.items()}.get("authorization", "")
        if not auth.startswith("Bearer "):
            return 401, {"detail": "missing bearer token"}
        m = SESSIONS_RE.match(path)
        if not m:
            return 404, {"detail": "not found"}
        org, sid, msg = m["org"], m["sid"], m["msg"]
        with self._lock:
            if method == "POST" and not sid:
                return self._create(org, json.loads(body or b"{}"))
            s = self.sessions.get(sid or "")
            if not s:
                return 404, {"detail": "session not found"}
            if method == "GET" and not msg:
                self._advance(s)
                return 200, self._public(s)
            if method == "POST" and msg:
                s.update(status="running", status_detail="working", _mode="ok", _steps=1, updated_at=_now())
                return 200, self._public(s)
        return 405, {"detail": "method not allowed"}

    def _create(self, org: str, body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        prompt = body.get("prompt")
        if not prompt:
            return 422, {"detail": "prompt is required"}
        sid = f"devin-mock{uuid.uuid4().hex[:10]}"
        self.sessions[sid] = {
            "session_id": sid,
            "url": f"https://example.invalid/sessions/{sid}",
            "status": "new",
            "status_detail": None,
            "tags": body.get("tags", []),
            "org_id": org,
            "created_at": _now(),
            "updated_at": _now(),
            "acus_consumed": 0.0,
            "pull_requests": [],
            "structured_output": None,
            "_steps": 0,
            "_mode": "fail" if "[mock:fail]" in prompt else "blocked" if "[mock:blocked]" in prompt else "ok",
        }
        return 200, self._public(self.sessions[sid])

    @staticmethod
    def _advance(s: dict[str, Any]) -> None:
        if s["status"] in {"exit", "error"} or s["status_detail"] == "waiting_for_user":
            return
        s["_steps"] += 1
        s["acus_consumed"] = round(s["acus_consumed"] + 0.5, 2)
        s["updated_at"] = _now()
        if s["_steps"] == 1:
            s.update(status="running", status_detail="working")
        elif s["_mode"] == "fail":
            s.update(status="error", status_detail="error")
        elif s["_mode"] == "blocked":
            s.update(status="running", status_detail="waiting_for_user")
        else:
            s.update(
                status="exit",
                status_detail="finished",
                pull_requests=[{"pr_url": f"https://example.invalid/pr/{s['session_id']}", "pr_state": "open"}],
                structured_output={"summary": "mock run", "confidence": "high", "tests_passed": True, "blockers": []},
            )

    @staticmethod
    def _public(s: dict[str, Any]) -> dict[str, Any]:
        return {k: v for k, v in s.items() if not k.startswith("_")}

    def transport(self) -> httpx.MockTransport:
        def h(request: httpx.Request) -> httpx.Response:
            code, payload = self.handle(request.method, request.url.path, dict(request.headers), request.content)
            return httpx.Response(code, json=payload)

        return httpx.MockTransport(h)


def serve(port: int = 8765) -> None:
    mock = MockDevin()

    class Handler(BaseHTTPRequestHandler):
        def _reply(self) -> None:
            length = int(self.headers.get("Content-Length") or 0)
            code, payload = mock.handle(self.command, self.path, dict(self.headers), self.rfile.read(length))
            data = json.dumps(payload).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        do_GET = do_POST = _reply

    print(f"Mock Devin API on http://127.0.0.1:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
