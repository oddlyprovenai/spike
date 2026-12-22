"""Network login for `spike serve --allow-network`.

On this computer SPIKE needs no login: only programs on it can reach 127.0.0.1. Once it listens on the network, every
/api route (chats, files, Dev sessions that run commands) would be open to anyone on the same Wi-Fi, so requests
from other machines must carry the access key: the browser gets it once through `?key=` and then keeps it in an
HttpOnly cookie; programs send `Authorization: Bearer <key>`. The key is SPIKE_API_TOKEN when set, else a random one
printed at start."""
from __future__ import annotations

import hmac
import ipaddress
import secrets
from urllib.parse import urlencode

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse, Response

COOKIE = "spike_key"
PUBLIC = frozenset({"/api/health"})  # says only that SPIKE is up; load balancers and the launcher poll it


def new_key() -> str:
    return secrets.token_urlsafe(24)


def _loopback(host: str) -> bool:
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _same(given: str, key: str) -> bool:
    return bool(given) and hmac.compare_digest(given.encode(), key.encode())


def install(app: FastAPI, key: str) -> None:
    if not key:
        raise ValueError("an access key is required")

    @app.middleware("http")
    async def access_gate(request: Request, call_next) -> Response:
        client = request.client.host if request.client else ""
        if _loopback(client) or request.url.path in PUBLIC:
            return await call_next(request)
        given = request.query_params.get("key", "")
        if given and request.method == "GET":
            if not _same(given, key):
                return _refused()
            rest = [(k, v) for k, v in request.query_params.multi_items() if k != "key"]
            target = request.url.path + (f"?{urlencode(rest)}" if rest else "")
            out = RedirectResponse(target, status_code=303)  # the key leaves the address bar and the history
            out.set_cookie(COOKIE, key, httponly=True, samesite="strict", secure=request.url.scheme == "https",
                           max_age=30 * 24 * 3600)
            return out
        scheme, _, bearer = request.headers.get("authorization", "").partition(" ")
        if _same(request.cookies.get(COOKIE, ""), key) or (scheme.lower() == "bearer" and _same(bearer.strip(), key)):
            return await call_next(request)
        return _refused()


def _refused() -> Response:
    return JSONResponse({"error": {"message": "this SPIKE is on the network: open the address with ?key=<access key> "
                                              "printed when it started, or send 'Authorization: Bearer <key>'",
                                   "type": "authentication_error", "code": "access_key_required"}}, status_code=401)
