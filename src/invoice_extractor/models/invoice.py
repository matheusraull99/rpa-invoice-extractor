"""Modelo de domínio da fatura e seus itens de linha."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class LineItem(BaseModel):
    """Item de linha de uma fatura (uma linha da tabela de produtos/serviços)."""

    model_config = ConfigDict(frozen=True)

    description: str = Field(..., min_length=1, description="Descrição do item")
    quantity: Decimal = Field(..., ge=0, description="Quantidade")
    unit_price: Decimal = Field(..., ge=0, description="Preço unitário")
    amount: Decimal = Field(..., ge=0, description="Valor total da linha")

    @property
    def expected_amount(self) -> Decimal:
        """Valor que a linha *deveria* ter (quantidade x preço unitário)."""
        return (self.quantity * self.unit_price).quantize(Decimal("0.01"))


class Invoice(BaseModel):
    """Fatura completa extraída de um PDF.

    Campos opcionais são deixados como ``None`` quando a extração falha, para que
    o validador possa sinalizar a ausência como anomalia (em vez de quebrar).
    """

    model_config = ConfigDict(frozen=True)

    source_file: str = Field(..., description="Nome do arquivo PDF de origem")
    invoice_number: str | None = Field(None, description="Número da fatura")
    issue_date: date | None = Field(None, description="Data de emissão")
    vendor: str | None = Field(None, description="Fornecedor / emitente")
    line_items: list[LineItem] = Field(default_factory=list)
    subtotal: Decimal | None = Field(None, ge=0)
    tax: Decimal | None = Field(None, ge=0)
    total: Decimal | None = Field(None, ge=0)

    @property
    def line_items_sum(self) -> Decimal:
        """Soma dos valores dos itens de linha."""
        total = sum((item.amount for item in self.line_items), Decimal("0"))
        return total.quantize(Decimal("0.01"))
