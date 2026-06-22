"""Testes do extrator baseado em regex."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from invoice_extractor.services import InvoiceExtractor


def test_extract_header_fields(good_invoice_text: str) -> None:
    invoice = InvoiceExtractor().extract_from_text(good_invoice_text, "good.pdf")
    assert invoice.invoice_number == "INV-1001"
    assert invoice.issue_date == date(2026, 1, 15)
    assert invoice.vendor == "Tech Solutions Ltda"


def test_extract_monetary_fields(good_invoice_text: str) -> None:
    invoice = InvoiceExtractor().extract_from_text(good_invoice_text, "good.pdf")
    assert invoice.subtotal == Decimal("2000.00")
    assert invoice.tax == Decimal("200.00")
    assert invoice.total == Decimal("2200.00")


def test_extract_line_items(good_invoice_text: str) -> None:
    invoice = InvoiceExtractor().extract_from_text(good_invoice_text, "good.pdf")
    assert len(invoice.line_items) == 2
    first = invoice.line_items[0]
    assert first.description == "Consultoria RPA"
    assert first.quantity == Decimal("10.00")
    assert first.unit_price == Decimal("150.00")
    assert first.amount == Decimal("1500.00")


def test_extract_handles_missing_date() -> None:
    text = (
        "Invoice No: INV-9\nVendor: ACME\nITEMS\n"
        "Item A    1.00    10.00    10.00\nSUMMARY\n"
        "Subtotal: 10.00\nTax: 1.00\nTotal Due: 11.00\n"
    )
    invoice = InvoiceExtractor().extract_from_text(text, "x.pdf")
    assert invoice.issue_date is None
    assert invoice.invoice_number == "INV-9"


def test_extract_pt_format_amounts() -> None:
    # Formato PT-BR: ponto de milhar, vírgula decimal.
    text = (
        "Fatura Nº: F-1\nData Emissão: 22/03/2026\nFornecedor: Loja BR\nITEMS\n"
        "Produto    3,00    1.000,00    3.000,00\nSUMMARY\n"
        "Subtotal: 3.000,00\nImposto: 300,00\nTotal: 3.300,00\n"
    )
    invoice = InvoiceExtractor().extract_from_text(text, "br.pdf")
    assert invoice.issue_date == date(2026, 3, 22)
    assert invoice.subtotal == Decimal("3000.00")
    assert invoice.total == Decimal("3300.00")
    assert invoice.line_items[0].unit_price == Decimal("1000.00")
