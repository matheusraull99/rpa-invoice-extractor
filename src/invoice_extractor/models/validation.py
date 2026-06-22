"""Modelos de resultado de validação e anomalias."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class AnomalySeverity(StrEnum):
    """Severidade de uma anomalia encontrada na fatura."""

    WARNING = "WARNING"
    ERROR = "ERROR"


class Anomaly(BaseModel):
    """Uma inconsistência detectada durante a validação de uma fatura."""

    model_config = ConfigDict(frozen=True)

    code: str = Field(..., description="Código curto e estável da anomalia")
    severity: AnomalySeverity
    message: str = Field(..., description="Descrição legível para humanos")


class ValidationResult(BaseModel):
    """Resultado da validação de uma fatura: lista de anomalias encontradas."""

    source_file: str
    anomalies: list[Anomaly] = Field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        """``True`` quando não há nenhuma anomalia de severidade ERROR."""
        return not any(a.severity is AnomalySeverity.ERROR for a in self.anomalies)

    @property
    def has_anomalies(self) -> bool:
        """``True`` quando há qualquer anomalia (warning ou error)."""
        return len(self.anomalies) > 0
