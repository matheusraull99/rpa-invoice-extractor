"""Testes do validador de faturas."""

from __future__ import annotations

from decimal import Decimal

from invoice_extractor.models import Invoice, LineItem
from invoice_extractor.services import InvoiceExtractor, InvoiceValidator


def test_good_invoice_has_no_anomalies(good_invoice: Invoice) -> None:
    result = InvoiceValidator().validate(good_invoice)
    assert result.is_valid
    assert not result.has_anomalies


def test_bad_total_detected(bad_total_invoice_text: str) -> None:
    invoice = InvoiceExtractor().extract_from_text(bad_total_invoice_text, "bad.pdf")
    result = InvoiceValidator().validate(invoice)
    assert not result.is_valid
    codes = {a.code for a in result.anomalies}
    assert "TOTAL_MISMATCH" in codes


def test_subtotal_mismatch_detected() -> None:
    invoice = Invoice(
        source_file="s.pdf",
        invoice_number="INV-1",
        issue_date=None,
        vendor="ACME",
        line_items=[
            LineItem(
                description="A",
                quantity=Decimal("1"),
                unit_price=Decimal("100"),
                amount=Decimal("100"),
            )
        ],
        subtotal=Decimal("999.00"),
        tax=Decimal("0.00"),
        total=Decimal("999.00"),
    )
    result = InvoiceValidator().validate(invoice)
    codes = {a.code for a in result.anomalies}
    assert "SUBTOTAL_MISMATCH" in codes
    # Também sinaliza ausência de data (campo obrigatório).
    assert "MISSING_FIELD" in codes


def test_line_item_mismatch_is_warning() -> None:
    invoice = Invoice(
        source_file="l.pdf",
        invoice_number="INV-2",
        issue_date=__import__("datetime").date(2026, 1, 1),
        vendor="ACME",
        line_items=[
            LineItem(
                description="A",
                quantity=Decimal("8"),
                unit_price=Decimal("120"),
                amount=Decimal("9999"),  # deveria ser 960
            )
        ],
        subtotal=Decimal("9999"),
        tax=Decimal("0"),
        total=Decimal("9999"),
    )
    result = InvoiceValidator().validate(invoice)
    line_anomalies = [a for a in result.anomalies if a.code == "LINE_ITEM_MISMATCH"]
    assert len(line_anomalies) == 1
    assert line_anomalies[0].severity.value == "WARNING"


def test_no_line_items_is_error() -> None:
    invoice = Invoice(
        source_file="e.pdf",
        invoice_number="INV-3",
        issue_date=__import__("datetime").date(2026, 1, 1),
        vendor="ACME",
        line_items=[],
        subtotal=None,
        tax=None,
        total=Decimal("10"),
    )
    result = InvoiceValidator().validate(invoice)
    assert "NO_LINE_ITEMS" in {a.code for a in result.anomalies}
    assert not result.is_valid


def test_tolerance_allows_rounding() -> None:
    invoice = Invoice(
        source_file="t.pdf",
        invoice_number="INV-4",
        issue_date=__import__("datetime").date(2026, 1, 1),
        vendor="ACME",
        line_items=[
            LineItem(
                description="A",
                quantity=Decimal("1"),
                unit_price=Decimal("100.00"),
                amount=Decimal("100.00"),
            )
        ],
        subtotal=Decimal("100.00"),
        tax=Decimal("10.00"),
        total=Decimal("110.01"),  # diferença de 0.01, dentro da tolerância
    )
    result = InvoiceValidator().validate(invoice)
    assert result.is_valid
