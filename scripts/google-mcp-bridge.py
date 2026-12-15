#!/usr/bin/env python3
"""Minimal stdio -> streamable-HTTP bridge for Google Workspace MCP servers.

DSH and opencode are wired to the official servers through this bridge. It
reuses the existing google-workspace-mcp authorized-user credential file,
refreshes the access token, and forwards MCP JSON-RPC messages to one official
Google MCP endpoint.

Usage:
    bridge.py https://gmailmcp.googleapis.com/mcp/v1
    bridge.py https://calendarmcp.googleapis.com/mcp/v1
    bridge.py https://drivemcp.googleapis.com/mcp/v1

No secrets are printed. By default it selects the single authorized-user JSON
under ~/.local/share/google-workspace-mcp/credentials/. Set
GOOGLE_OAUTH_CREDENTIALS to choose a specific file when there is more than one.
"""
from __future__ import annotations

import glob
import json
import os
import sys
import time
from typing import Any

import requests

DEFAULT_CREDENTIAL_DIR = os.path.expanduser(
    "~/.local/share/google-workspace-mcp/credentials"
)
TOKEN_URL = "https://oauth2.googleapis.com/token"


class Bridge:
    def __init__(self, endpoint: str, credential_path: str):
        self.endpoint = endpoint
        self.credential_path = credential_path
        self.session = requests.Session()
        self._token: str | None = None
        self._token_expiry = 0.0
        self._client: dict[str, Any] | None = None

    def _load_client(self) -> dict[str, Any]:
        if self._client is None:
            with open(self.credential_path, "r", encoding="utf-8") as fh:
                cred = json.load(fh)
            for key in ("client_id", "client_secret", "refresh_token"):
                if not cred.get(key):
                    raise RuntimeError(f"credential file is missing {key}")
            self._client = cred
        return self._client

    def _refresh(self) -> None:
        cred = self._load_client()
        response = self.session.post(
            TOKEN_URL,
            data={
                "grant_type": "refresh_token",
                "refresh_token": cred["refresh_token"],
                "client_id": cred["client_id"],
                "client_secret": cred["client_secret"],
            },
            timeout=30,
        )
        if response.status_code != 200:
            # Never print the response body: it can contain credential-adjacent text.
            raise RuntimeError(f"token refresh failed with HTTP {response.status_code}")
        payload = response.json()
        self._token = payload["access_token"]
        self._token_expiry = time.time() + int(payload.get("expires_in", 3600))

    def _authorization(self) -> str:
        if not self._token or time.time() >= self._token_expiry - 60:
            self._refresh()
        return f"Bearer {self._token}"

    def forward(self, message: dict[str, Any]) -> dict[str, Any] | None:
        is_notification = "id" not in message
        body = json.dumps(message, separators=(",", ":"))
        for attempt in range(2):
            headers = {
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
            }
            try:
                headers["Authorization"] = self._authorization()
            except Exception:
                # tools/list is allowed unauthenticated; let the remote answer.
                pass
            response = self.session.post(
                self.endpoint, data=body, headers=headers, timeout=120, stream=True
            )
            if response.status_code == 401 and attempt == 0:
                self._token = None
                self._token_expiry = 0.0
                continue

            content_type = response.headers.get("content-type", "")
            if "text/event-stream" in content_type:
                messages = []
                for raw in response.iter_lines(decode_unicode=True):
                    if not raw or not raw.startswith("data:"):
                        continue
                    data = raw[5:].strip()
                    if not data:
                        continue
                    try:
                        messages.append(json.loads(data))
                    except json.JSONDecodeError:
                        continue
                if is_notification:
                    return None
                for item in messages:
                    if item.get("id") == message.get("id"):
                        return item
                return messages[-1] if messages else None
            else:
                text = response.text.strip()
                if not text:
                    return None
                try:
                    parsed = json.loads(text)
                except json.JSONDecodeError:
                    if is_notification:
                        return None
                    return {
                        "jsonrpc": "2.0",
                        "id": message.get("id"),
                        "error": {
                            "code": -32000,
                            "message": f"remote returned HTTP {response.status_code}",
                        },
                    }
                if is_notification:
                    return None
                return parsed

        return None


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print("usage: bridge.py <google-mcp-endpoint>", file=sys.stderr)
        return 2
    credential = os.environ.get("GOOGLE_OAUTH_CREDENTIALS")
    if not credential:
        files = sorted(glob.glob(os.path.join(DEFAULT_CREDENTIAL_DIR, "*.json")))
        if len(files) != 1:
            print(
                f"expected exactly one credential JSON under {DEFAULT_CREDENTIAL_DIR}; "
                f"found {len(files)}. Set GOOGLE_OAUTH_CREDENTIALS to choose one.",
                file=sys.stderr,
            )
            return 2
        credential = files[0]
    bridge = Bridge(sys.argv[1], credential)

    for raw in sys.stdin:
        raw = raw.strip()
        if not raw:
            continue
        try:
            message = json.loads(raw)
        except json.JSONDecodeError:
            continue
        try:
            response = bridge.forward(message)
        except Exception as exc:
            if "id" in message:
                response = {
                    "jsonrpc": "2.0",
                    "id": message.get("id"),
                    "error": {"code": -32000, "message": str(exc)},
                }
            else:
                response = None
        if response is not None:
            sys.stdout.write(json.dumps(response, separators=(",", ":")) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
