"""Thin client for the Devin v3 organization API."""
from __future__ import annotations

import time
from typing import Any

import httpx

DEFAULT_BASE_URL = "https://api.devin.ai"

# status values that mean the session will not progress without someone acting
TERMINAL_STATUSES = {"exit", "error", "suspended"}
# status_detail values that mean Devin has stopped working on its own
TERMINAL_DETAILS = {
    "finished",
    "waiting_for_user",
    "waiting_for_approval",
    "inactivity",
    "usage_limit_exceeded",
    "out_of_credits",
    "out_of_quota",
    "no_quota_allocation",
    "payment_declined",
    "org_usage_limit_exceeded",
    "user_usage_limit_exceeded",
    "total_session_limit_exceeded",
    "contract_expired",
    "error",
}


class DevinAPIError(RuntimeError):
    def __init__(self, status_code: int, body: str):
        super().__init__(f"Devin API returned {status_code}: {body[:500]}")
        self.status_code = status_code


class DevinClient:
    def __init__(
        self,
        api_key: str,
        org_id: str,
        base_url: str = DEFAULT_BASE_URL,
        transport: httpx.BaseTransport | None = None,
        max_retries: int = 4,
    ):
        self.org_id = org_id
        self.max_retries = max_retries
        self._http = httpx.Client(
            base_url=base_url.rstrip("/"),
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            timeout=30.0,
            transport=transport,
        )

    def _path(self, suffix: str = "") -> str:
        return f"/v3/organizations/{self.org_id}/sessions{suffix}"

    def _request(self, method: str, url: str, **kwargs: Any) -> dict[str, Any]:
        delay = 1.0
        for attempt in range(self.max_retries + 1):
            resp = self._http.request(method, url, **kwargs)
            # retry on rate limits and transient server errors only
            if resp.status_code == 429 or resp.status_code >= 500:
                if attempt < self.max_retries:
                    retry_after = resp.headers.get("Retry-After")
                    time.sleep(float(retry_after) if retry_after else delay)
                    delay *= 2
                    continue
            if resp.status_code >= 400:
                raise DevinAPIError(resp.status_code, resp.text)
            return resp.json()
        raise AssertionError("unreachable")

    def create_session(
        self,
        prompt: str,
        *,
        title: str | None = None,
        tags: list[str] | None = None,
        repos: list[str] | None = None,
        playbook_id: str | None = None,
        max_acu_limit: int | None = None,
        structured_output_schema: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {"prompt": prompt}
        optional = {
            "title": title,
            "tags": tags,
            "repos": repos,
            "playbook_id": playbook_id,
            "max_acu_limit": max_acu_limit,
            "structured_output_schema": structured_output_schema,
        }
        body.update({k: v for k, v in optional.items() if v is not None})
        return self._request("POST", self._path(), json=body)

    def get_session(self, devin_id: str) -> dict[str, Any]:
        return self._request("GET", self._path(f"/{devin_id}"))

    def send_message(self, devin_id: str, message: str) -> dict[str, Any]:
        return self._request("POST", self._path(f"/{devin_id}/messages"), json={"message": message})

    @staticmethod
    def is_terminal(session: dict[str, Any]) -> bool:
        return session.get("status") in TERMINAL_STATUSES or session.get("status_detail") in TERMINAL_DETAILS

    def wait(self, devin_id: str, poll_seconds: float = 30, timeout_seconds: float = 3 * 3600) -> dict[str, Any]:
        deadline = time.monotonic() + timeout_seconds
        while True:
            session = self.get_session(devin_id)
            if self.is_terminal(session) or time.monotonic() > deadline:
                return session
            time.sleep(poll_seconds)

    def close(self) -> None:
        self._http.close()
