"""Opt-in Supabase Auth adapter. Provider credentials never enter the CRR browser."""

import base64
import json
import os
import re
import secrets
from dataclasses import dataclass, field
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
from urllib.parse import urlencode
from uuid import UUID


class Unavailable(Exception):
    pass


class Denied(Exception):
    pass


@dataclass(frozen=True)
class Provider:
    url: str
    origin: str
    key: str = field(repr=False)
    google: bool = False
    demo: bool = False
    preview: bool = False

    def call(self, path, body=None, bearer=None, *, method=None):
        headers = {"apikey": self.key, "Content-Type": "application/json"}
        if bearer:
            headers["Authorization"] = "Bearer " + bearer
        connection = HTTPSConnection(self.url.removeprefix("https://"), timeout=6)
        try:
            connection.request(
                method or ("GET" if body is None else "POST"),
                "/auth/v1/" + path,
                body=json.dumps(body) if body is not None else None,
                headers=headers,
            )
            response = connection.getresponse()
            if response.status in {400, 401, 403, 422}:
                raise Denied
            if not 200 <= response.status < 300:
                raise Unavailable
            data = json.loads(response.read(65537))
            if not isinstance(data, dict):
                raise Unavailable
            return data
        except (ValueError, OSError, HTTPException, RecursionError) as exc:
            raise Unavailable from exc
        finally:
            connection.close()

    def authorize(self):
        verifier = secrets.token_urlsafe(48)
        challenge = (
            base64.urlsafe_b64encode(sha256(verifier.encode()).digest()).decode().rstrip("=")
        )
        query = urlencode(
            {
                "provider": "google",
                "redirect_to": self.origin + "/auth/callback",
                "code_challenge": challenge,
                "code_challenge_method": "s256",
            }
        )
        return verifier, self.url + "/auth/v1/authorize?" + query

    def verified(self, result):
        token = result.get("access_token")
        lifetime = result.get("expires_in")
        if not isinstance(token, str) or not token or type(lifetime) is not int or lifetime <= 0:
            raise Denied
        user = self.call("user", bearer=token)
        # Never derive authority from client metadata or a decoded, unverified JWT.
        if not user.get("email_confirmed_at") or user.get("is_anonymous"):
            raise Denied
        factors = user.get("factors") or []
        if not isinstance(factors, list) or not all(isinstance(f, dict) for f in factors):
            raise Denied
        enrolled = [f for f in factors if f.get("status") == "verified"]
        factor = next((f.get("id") for f in enrolled if f.get("factor_type") == "totp"), None)
        if enrolled and not factor:
            raise Denied
        try:
            return str(UUID(str(user.get("id")))), min(lifetime, 3600), factor
        except ValueError as exc:
            raise Denied from exc


def configuration():
    mode = os.getenv("CRR_AUTH_MODE", "development")
    url = os.getenv("CRR_SUPABASE_URL", "").rstrip("/")
    key = os.getenv("CRR_SUPABASE_PUBLISHABLE_KEY", "")
    origin = os.getenv("CRR_PUBLIC_ORIGIN", "").rstrip("/")
    google = os.getenv("CRR_GOOGLE_LOGIN", "0")
    if mode == "development" and not any((url, key, origin, google != "0")):
        return None
    if (
        mode != "supabase"
        or not re.fullmatch(r"https://[a-z0-9-]+\.supabase\.co", url)
        or not re.fullmatch(r"https://[a-z0-9.-]+", origin)
        or not re.fullmatch(r"sb_publishable_[A-Za-z0-9_-]+", key)
        or google not in {"0", "1"}
    ):
        raise RuntimeError("Invalid Nazmak identity configuration")
    return Provider(url, origin, key, google == "1")
