"""Verified Supabase JWTs; no local signing key or simulated login in the application."""

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any
from uuid import UUID

import httpx
import jwt
from fastapi import HTTPException

from .config import Settings


@dataclass(frozen=True)
class Identity:
    user_id: str
    session_id: str
    email: str


def unauthorized() -> HTTPException:
    return HTTPException(
        401, "Sessão inválida ou expirada. Entre novamente.", headers={"WWW-Authenticate": "Bearer"}
    )


class JWKSCache:
    """Bounded refresh, trusted URL only; attacker-controlled jku/x5u are never followed."""

    def __init__(self, url: str) -> None:
        self.url = url
        self.keys: list[dict[str, Any]] = []
        self.refreshed_at = float("-inf")
        self.lock = threading.Lock()

    def __call__(self, kid: str, algorithm: str) -> jwt.PyJWK:
        with self.lock:
            now = time.monotonic()
            known = any(k.get("kid") == kid for k in self.keys)
            if now - self.refreshed_at >= 300 or (not known and now - self.refreshed_at >= 60):
                # Record attempts as well as successes to prevent unknown-kid request floods.
                self.refreshed_at = now
                try:
                    response = httpx.get(self.url, timeout=5, follow_redirects=False)
                    response.raise_for_status()
                    if len(response.content) > 262144:
                        raise ValueError("JWKS too large")
                    value = response.json()
                    self.keys = value["keys"]
                    if (
                        not isinstance(self.keys, list)
                        or len(self.keys) > 32
                        or not all(isinstance(k, dict) for k in self.keys)
                    ):
                        raise ValueError("Invalid JWKS")
                except (httpx.HTTPError, ValueError, KeyError, TypeError):
                    self.keys = []
                    raise HTTPException(
                        503, "Não foi possível validar a sessão. Tente novamente."
                    ) from None
            for key in self.keys:
                if key.get("kid") == kid and key.get("alg", algorithm) == algorithm:
                    if key.get("kty") not in {"RSA", "EC"} or key.get("use", "sig") != "sig":
                        raise unauthorized()
                    try:
                        return jwt.PyJWK.from_dict(key, algorithm=algorithm)
                    except (jwt.PyJWTError, ValueError, TypeError):
                        raise unauthorized() from None
        raise unauthorized()


class SupabaseVerifier:
    def __init__(
        self,
        settings: Settings,
        key_provider: Callable[[str, str], jwt.PyJWK] | None = None,
        user_provider: Callable[[str], dict[str, Any]] | None = None,
    ) -> None:
        self.settings = settings
        self.keys = key_provider or JWKSCache(f"{settings.jwt_issuer}/.well-known/jwks.json")
        self.user_provider = user_provider or self.fetch_user

    def fetch_user(self, token: str) -> dict[str, Any]:
        try:
            response = httpx.get(
                f"{self.settings.jwt_issuer}/user",
                timeout=5,
                follow_redirects=False,
                headers={
                    "apikey": self.settings.supabase_publishable_key,
                    "Authorization": f"Bearer {token}",
                },
            )
            if response.status_code in {401, 403}:
                raise unauthorized()
            response.raise_for_status()
            result: dict[str, Any] = response.json()
            if not isinstance(result, dict):
                raise ValueError("Invalid provider response")
            return result
        except (httpx.HTTPError, ValueError):
            raise HTTPException(503, "Serviço de contas indisponível. Tente novamente.") from None

    def verify(self, token: str) -> Identity:
        if not token or len(token) > 8192:
            raise unauthorized()
        try:
            header = jwt.get_unverified_header(token)
            algorithm = header.get("alg")
            kid = header.get("kid")
            if (
                algorithm not in {"RS256", "ES256"}
                or not isinstance(kid, str)
                or not 1 <= len(kid) <= 128
            ):
                raise unauthorized()
            key = self.keys(kid, algorithm)
            claims = jwt.decode(
                token,
                key,
                algorithms=[algorithm],
                issuer=self.settings.jwt_issuer,
                audience=self.settings.supabase_jwt_audience,
                leeway=5,
                options={"require": ["exp", "iat", "iss", "aud", "sub", "session_id", "role"]},
            )
            if claims["role"] != "authenticated":
                raise unauthorized()
            if not isinstance(claims["sub"], str) or not isinstance(claims["session_id"], str):
                raise unauthorized()
            user_id, session_id = str(UUID(claims["sub"])), str(UUID(claims["session_id"]))
        except (jwt.PyJWTError, ValueError, TypeError, KeyError):
            raise unauthorized() from None
        user = self.user_provider(token)
        if user.get("id") != user_id or not user.get("email_confirmed_at"):
            raise HTTPException(403, "Confirme seu e-mail antes de acessar a plataforma.")
        if user.get("is_anonymous") is True:
            raise unauthorized()
        return Identity(user_id=user_id, session_id=session_id, email=str(user.get("email", "")))
