from __future__ import annotations

import json
import sys
from urllib import request, error

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
ORIGIN = sys.argv[2] if len(sys.argv) > 2 else "http://localhost:3000"


def req(method: str, path: str, data: dict | None = None, headers: dict | None = None):
    body = None if data is None else json.dumps(data).encode("utf-8")
    h = headers or {}
    if data is not None:
        h["Content-Type"] = "application/json"
    r = request.Request(BASE + path, data=body, method=method, headers=h)
    try:
        with request.urlopen(r, timeout=75) as resp:
            txt = resp.read().decode("utf-8", errors="replace")
            return resp.status, dict(resp.headers), txt
    except error.HTTPError as exc:
        txt = exc.read().decode("utf-8", errors="replace")
        return exc.code, dict(exc.headers), txt


print("Checking /status")
code, headers, text = req("GET", "/status")
print(code, text[:500])
if code != 200:
    raise SystemExit(1)

print("Checking CORS preflight /api/ai/chat")
code, headers, text = req(
    "OPTIONS",
    "/api/ai/chat",
    headers={
        "Origin": ORIGIN,
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type",
    },
)
print(code, {k: v for k, v in headers.items() if k.lower().startswith("access-control")}, text[:200])
if code not in (200, 204):
    raise SystemExit(2)

print("Checking POST /api/ai/chat")
code, headers, text = req(
    "POST",
    "/api/ai/chat",
    data={"message": "حلل أقوى الأسهم المتاحة باختصار", "exchange": "ALL"},
    headers={"Origin": ORIGIN},
)
print(code, text[:1000])
if code != 200:
    raise SystemExit(3)

print("OK")
