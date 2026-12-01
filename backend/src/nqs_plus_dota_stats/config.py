"""Explicit, fail-closed configuration."""

import re
from typing import Literal
from urllib.parse import urlsplit

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)

    app_env: Literal["development", "test", "production"] = "production"
    demo_mode: bool = False
    database_url: str = "sqlite:///./nqs-demo.sqlite3"
    migration_database_url: str = ""
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    auth_enabled: bool = False
    supabase_url: str = ""
    supabase_publishable_key: str = ""
    supabase_jwt_audience: str = "authenticated"
    database_request_role: str = ""

    @model_validator(mode="after")
    def forbid_production_demo(self) -> "Settings":
        if self.app_env == "production" and self.demo_mode:
            raise ValueError("DEMO_MODE não pode estar ativo em produção.")
        if self.auth_enabled:
            if self.demo_enabled and self.app_env != "test":
                raise ValueError(
                    "Contas e demo devem usar ambientes separados. Desative DEMO_MODE."
                )
            url = urlsplit(self.supabase_url)
            if url.scheme != "https" or not url.hostname or url.username or url.password:
                raise ValueError("SUPABASE_URL deve usar HTTPS, sem credenciais na URL.")
            if url.path not in {"", "/"} or url.query or url.fragment:
                raise ValueError("SUPABASE_URL deve conter somente a origem do projeto.")
            if not self.supabase_publishable_key.startswith("sb_publishable_"):
                raise ValueError("Configure somente a chave pública sb_publishable_ do Supabase.")
            if self.app_env != "test" and (
                not self.database_url.startswith("postgresql+psycopg://")
                or not self.database_request_role
            ):
                raise ValueError(
                    "Auth requer PostgreSQL e DATABASE_REQUEST_ROLE sem bypass de RLS."
                )
        if self.database_request_role and not re.fullmatch(
            r"[a-z][a-z0-9_]{0,62}", self.database_request_role
        ):
            raise ValueError("DATABASE_REQUEST_ROLE inválido.")
        return self

    @property
    def jwt_issuer(self) -> str:
        return f"{self.supabase_url.rstrip('/')}/auth/v1"

    @property
    def demo_enabled(self) -> bool:
        return self.demo_mode and self.app_env in {"development", "test"}
