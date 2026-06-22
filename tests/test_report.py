"""Testes da geração de relatório Excel (lido de volta com openpyxl)."""

from __future__ import annotations

from pathlib import Path

import openpyxl

from invoice_extractor.models import Invoice
from invoice_extractor.services import InvoiceExtractor, InvoiceValidator, ReportBuilder


def _build_results(
    good_invoice: Invoice, bad_total_invoice_text: str
) -> list[tuple[Invoice, object]]:
    validator = InvoiceValidator()
    bad = InvoiceExtractor().extract_from_text(bad_total_invoice_text, "bad.pdf")
    return [
        (good_invoice, validator.validate(good_invoice)),
        (bad, validator.validate(bad)),
    ]


def test_report_has_expected_sheets(
    tmp_path: Path, good_invoice: Invoice, bad_total_invoice_text: str
) -> None:
    results = _build_results(good_invoice, bad_total_invoice_text)
    out = tmp_path / "report.xlsx"
    ReportBuilder().build(results, out)

    wb = openpyxl.load_workbook(out)
    assert wb.sheetnames == ["Invoices", "Anomalies", "Summary"]


def test_invoices_sheet_lists_all(
    tmp_path: Path, good_invoice: Invoice, bad_total_invoice_text: str
) -> None:
    results = _build_results(good_invoice, bad_total_invoice_text)
    out = tmp_path / "report.xlsx"
    ReportBuilder().build(results, out)

    wb = openpyxl.load_workbook(out)
    ws = wb["Invoices"]
    # 1 cabeçalho + 2 faturas.
    assert ws.max_row == 3
    assert ws.cell(row=1, column=1).value == "Arquivo"


def test_anomalies_sheet_only_problem_invoices(
    tmp_path: Path, good_invoice: Invoice, bad_total_invoice_text: str
) -> None:
    results = _build_results(good_invoice, bad_total_invoice_text)
    out = tmp_path / "report.xlsx"
    ReportBuilder().build(results, out)

    wb = openpyxl.load_workbook(out)
    ws = wb["Anomalies"]
    # A fatura boa não deve aparecer; apenas linhas da fatura ruim.
    files = {ws.cell(row=r, column=1).value for r in range(2, ws.max_row + 1)}
    assert "good.pdf" not in files
    assert "bad.pdf" in files


def test_summary_kpis(
    tmp_path: Path, good_invoice: Invoice, bad_total_invoice_text: str
) -> None:
    results = _build_results(good_invoice, bad_total_invoice_text)
    out = tmp_path / "report.xlsx"
    ReportBuilder().build(results, out)

    wb = openpyxl.load_workbook(out)
    ws = wb["Summary"]
    labels = {ws.cell(row=r, column=1).value for r in range(1, ws.max_row + 1)}
    assert "Faturas processadas" in labels
    assert "Faturas com anomalias" in labels
    # Linha "Faturas processadas" = 2 (linha 3 da planilha, base nas nossas escritas).
    assert ws.cell(row=3, column=2).value == 2
