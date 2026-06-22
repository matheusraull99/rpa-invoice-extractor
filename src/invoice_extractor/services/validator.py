"""Validador de faturas: produz anomalias estruturadas."""

from __future__ import annotations

from decimal import Decimal

from loguru import logger

from invoice_extractor.models import Anomaly, AnomalySeverity, Invoice, ValidationResult


class InvoiceValidator:
    """Aplica regras de negócio a uma fatura e devolve as anomalias encontradas.

    Regras cobertas:
      * Campos obrigatórios presentes (nº, data, fornecedor, total).
      * Pelo menos um item de linha.
      * Cada item: quantidade x preço unitário == valor da linha.
      * Soma dos itens == subtotal.
      * subtotal + imposto == total.
      * Total positivo.
    """

    def __init__(self, tolerance: Decimal = Decimal("0.01")) -> None:
        self._tolerance = tolerance

    def validate(self, invoice: Invoice) -> ValidationResult:
        """Valida ``invoice`` e retorna o :class:`ValidationResult`."""
        anomalies: list[Anomaly] = []
        anomalies += self._check_required_fields(invoice)
        anomalies += self._check_line_items(invoice)
        anomalies += self._check_subtotal(invoice)
        anomalies += self._check_total(invoice)

        result = ValidationResult(source_file=invoice.source_file, anomalies=anomalies)
        if result.has_anomalies:
            logger.warning(
                "{}: {} anomalia(s) detectada(s)",
                invoice.source_file,
                len(anomalies),
            )
        return result

    def _close(self, a: Decimal, b: Decimal) -> bool:
        """``True`` se ``a`` e ``b`` diferem por no máximo a tolerância."""
        return abs(a - b) <= self._tolerance

    def _check_required_fields(self, inv: Invoice) -> list[Anomaly]:
        anomalies: list[Anomaly] = []
        required = {
            "invoice_number": inv.invoice_number,
            "issue_date": inv.issue_date,
            "vendor": inv.vendor,
            "total": inv.total,
        }
        for field, value in required.items():
            if value is None:
                anomalies.append(
                    Anomaly(
                        code="MISSING_FIELD",
                        severity=AnomalySeverity.ERROR,
                        message=f"Campo obrigatório ausente: {field}",
                    )
                )
        return anomalies

    def _check_line_items(self, inv: Invoice) -> list[Anomaly]:
        anomalies: list[Anomaly] = []
        if not inv.line_items:
            anomalies.append(
                Anomaly(
                    code="NO_LINE_ITEMS",
                    severity=AnomalySeverity.ERROR,
                    message="Nenhum item de linha foi extraído.",
                )
            )
            return anomalies

        for idx, item in enumerate(inv.line_items, start=1):
            if not self._close(item.amount, item.expected_amount):
                anomalies.append(
                    Anomaly(
                        code="LINE_ITEM_MISMATCH",
                        severity=AnomalySeverity.WARNING,
                        message=(
                            f"Item {idx} ({item.description}): "
                            f"qtd x unitário = {item.expected_amount}, "
                            f"mas valor informado = {item.amount}."
                        ),
                    )
                )
        return anomalies

    def _check_subtotal(self, inv: Invoice) -> list[Anomaly]:
        if inv.subtotal is None or not inv.line_items:
            return []
        items_sum = inv.line_items_sum
        if not self._close(items_sum, inv.subtotal):
            return [
                Anomaly(
                    code="SUBTOTAL_MISMATCH",
                    severity=AnomalySeverity.ERROR,
                    message=(
                        f"Soma dos itens ({items_sum}) difere do "
                        f"subtotal informado ({inv.subtotal})."
                    ),
                )
            ]
        return []

    def _check_total(self, inv: Invoice) -> list[Anomaly]:
        anomalies: list[Anomaly] = []
        if inv.total is not None and inv.total <= 0:
            anomalies.append(
                Anomaly(
                    code="NON_POSITIVE_TOTAL",
                    severity=AnomalySeverity.ERROR,
                    message=f"Total não positivo: {inv.total}.",
                )
            )
        if inv.subtotal is not None and inv.tax is not None and inv.total is not None:
            expected = (inv.subtotal + inv.tax).quantize(Decimal("0.01"))
            if not self._close(expected, inv.total):
                anomalies.append(
                    Anomaly(
                        code="TOTAL_MISMATCH",
                        severity=AnomalySeverity.ERROR,
                        message=(
                            f"subtotal + imposto = {expected}, "
                            f"mas total informado = {inv.total}."
                        ),
                    )
                )
        return anomalies
