"""Configuração type-safe via pydantic-settings (lê .env opcional)."""

from __future__ import annotations

from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configurações da aplicação.

    Todas têm valores-padrão sensatos, então o projeto roda sem nenhum ``.env``.
    Variáveis de ambiente usam o prefixo ``INVOICE_`` (ex.: ``INVOICE_LOG_LEVEL``).
    """

    model_config = SettingsConfigDict(
        env_prefix="INVOICE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    input_dir: Path = Field(default=Path("sample_data"), description="Pasta com PDFs")
    output_dir: Path = Field(default=Path("output"), description="Pasta de saída")
    log_level: str = Field(default="INFO", description="Nível do Loguru")

    # Tolerância monetária ao comparar somas (evita ruído de arredondamento).
    amount_tolerance: Decimal = Field(default=Decimal("0.01"), ge=0)


@lru_cache
def get_settings() -> Settings:
    """Retorna uma instância singleton de :class:`Settings`."""
    return Settings()
