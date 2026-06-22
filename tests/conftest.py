"""Fixtures compartilhadas pelos testes."""

from __future__ import annotations

from decimal import Decimal

import pytest

from invoice_extractor.models import Invoice, LineItem

# Texto de uma fatura "boa" no mesmo layout que o gerador produz.
GOOD_INVOICE_TEXT = """\
FATURA / INVOICE
Invoice No: INV-1001
Issue Date: 2026-01-15
Vendor: Tech Solutions Ltda
ITEMS
Consultoria RPA    10.00    150.00    1,500.00
Licenca de software    2.00    250.00    500.00
SUMMARY
Subtotal: 2,000.00
Tax: 200.00
Total Due: 2,200.00
"""

# Texto de uma fatura com total errado (subtotal + tax != total).
BAD_TOTAL_INVOICE_TEXT = """\
FATURA / INVOICE
Invoice No: INV-1003
Issue Date: 2026-02-20
Vendor: Robotics Co
ITEMS
Automacao de processos    5.00    300.00    1,500.00
SUMMARY
Subtotal: 1,500.00
Tax: 150.00
Total Due: 9,999.00
"""


@pytest.fixture
def good_invoice_text() -> str:
    return GOOD_INVOICE_TEXT


@pytest.fixture
def bad_total_invoice_text() -> str:
    return BAD_TOTAL_INVOICE_TEXT


@pytest.fixture
def good_invoice() -> Invoice:
    """Um :class:`Invoice` válido construído diretamente (sem PDF)."""
    return Invoice(
        source_file="good.pdf",
        invoice_number="INV-1001",
        issue_date=__import__("datetime").date(2026, 1, 15),
        vendor="Tech Solutions Ltda",
        line_items=[
            LineItem(
                description="Consultoria RPA",
                quantity=Decimal("10"),
                unit_price=Decimal("150.00"),
                amount=Decimal("1500.00"),
            ),
            LineItem(
                description="Licenca",
                quantity=Decimal("2"),
                unit_price=Decimal("250.00"),
                amount=Decimal("500.00"),
            ),
        ],
        subtotal=Decimal("2000.00"),
        tax=Decimal("200.00"),
        total=Decimal("2200.00"),
    )
