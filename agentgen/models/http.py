from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Protocol
from urllib import error, request


@dataclass(slots=True)
class HttpResult:
    status_code: int
    body: str


class JsonTransport(Protocol):
    def post_json(
        self,
        url: str,
        headers: dict[str, str],
        payload: dict[str, Any],
        timeout: float = 60.0,
    ) -> HttpResult:
        ...


class UrllibJsonTransport:
    def post_json(
        self,
        url: str,
        headers: dict[str, str],
        payload: dict[str, Any],
        timeout: float = 60.0,
    ) -> HttpResult:
        data = json.dumps(payload).encode("utf-8")
        req = request.Request(url=url, data=data, headers=headers, method="POST")
        try:
            with request.urlopen(req, timeout=timeout) as response:
                return HttpResult(status_code=response.status, body=response.read().decode("utf-8"))
        except error.HTTPError as exc:
            body = exc.read().decode("utf-8")
            return HttpResult(status_code=exc.code, body=body)

