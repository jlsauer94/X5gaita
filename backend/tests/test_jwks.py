import json
from unittest.mock import patch

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import HTTPException

from nqs_plus_dota_stats.config import Settings
from nqs_plus_dota_stats.jwt_auth import JWKSCache, SupabaseVerifier


def test_jwks_cache_rotation_unknown_kid_throttle_and_trusted_url() -> None:
    public = ec.generate_private_key(ec.SECP256R1()).public_key()
    first = json.loads(jwt.algorithms.ECAlgorithm.to_jwk(public)) | {"kid": "first", "alg": "ES256"}
    second = {**first, "kid": "second"}
    cache = JWKSCache("https://test.supabase.co/auth/v1/.well-known/jwks.json")
    clock = {"now": 1000.0}

    def response(*args: object, **kwargs: object) -> httpx.Response:
        return httpx.Response(
            200, json={"keys": [first, second]}, request=httpx.Request("GET", cache.url)
        )

    with (
        patch("nqs_plus_dota_stats.jwt_auth.time.monotonic", side_effect=lambda: clock["now"]),
        patch("nqs_plus_dota_stats.jwt_auth.httpx.get", side_effect=response) as get,
    ):
        assert cache("first", "ES256").key_id == "first"
        assert cache("second", "ES256").key_id == "second"
        assert get.call_count == 1
        for kid in ("unknown-a", "unknown-b"):
            with pytest.raises(HTTPException) as error:
                cache(kid, "ES256")
            assert error.value.status_code == 401
        assert get.call_count == 1
        clock["now"] += 61
        with pytest.raises(HTTPException):
            cache("unknown-c", "ES256")
        assert get.call_count == 2
        assert get.call_args.args[0] == cache.url
        assert get.call_args.kwargs["follow_redirects"] is False


def test_jwks_network_failure_and_invalid_content_fail_closed() -> None:
    for payload in (None, {"keys": ["invalid-key"]}):
        cache = JWKSCache("https://test.supabase.co/auth/v1/.well-known/jwks.json")
        with patch("nqs_plus_dota_stats.jwt_auth.httpx.get") as get:
            if payload is None:
                get.side_effect = httpx.ConnectError("not returned to user")
            else:
                get.return_value = httpx.Response(
                    200, json=payload, request=httpx.Request("GET", cache.url)
                )
            with pytest.raises(HTTPException) as error:
                cache("test", "RS256")
            assert error.value.status_code == 503
            assert "not returned" not in error.value.detail


def test_supabase_user_lookup_uses_public_key_bearer_and_timeout() -> None:
    settings = Settings(
        app_env="test",
        auth_enabled=True,
        supabase_url="https://test.supabase.co",
        supabase_publishable_key="sb_publishable_test",
    )
    verifier = SupabaseVerifier(settings)
    with patch("nqs_plus_dota_stats.jwt_auth.httpx.get") as get:
        get.return_value = httpx.Response(
            401, request=httpx.Request("GET", "https://test.supabase.co")
        )
        with pytest.raises(HTTPException) as error:
            verifier.fetch_user("synthetic-token")
        assert error.value.status_code == 401
        assert get.call_args.kwargs["headers"]["apikey"] == "sb_publishable_test"
        assert get.call_args.kwargs["headers"]["Authorization"] == "Bearer synthetic-token"
        assert get.call_args.kwargs["timeout"] == 5


def test_es256_token_is_verified_with_the_matching_public_key() -> None:
    from datetime import UTC, datetime, timedelta
    from uuid import uuid4

    settings = Settings(
        app_env="test",
        auth_enabled=True,
        supabase_url="https://test.supabase.co",
        supabase_publishable_key="sb_publishable_test",
    )
    private = ec.generate_private_key(ec.SECP256R1())
    key = jwt.PyJWK.from_dict(json.loads(jwt.algorithms.ECAlgorithm.to_jwk(private.public_key())))
    user_id, session_id = str(uuid4()), str(uuid4())
    now = datetime.now(UTC)
    token = jwt.encode(
        {
            "sub": user_id,
            "session_id": session_id,
            "iss": settings.jwt_issuer,
            "aud": "authenticated",
            "role": "authenticated",
            "iat": now,
            "exp": now + timedelta(minutes=5),
        },
        private,
        algorithm="ES256",
        headers={"kid": "ec-key"},
    )
    verifier = SupabaseVerifier(
        settings,
        lambda kid, alg: key,
        lambda token: {
            "id": user_id,
            "email": "synthetic@example.invalid",
            "email_confirmed_at": "2026-01-01Z",
        },
    )
    assert verifier.verify(token).user_id == user_id
