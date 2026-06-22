"""Geração do relatório Excel com XlsxWriter."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import xlsxwriter
from loguru import logger

from invoice_extractor.models import Invoice, ValidationResult

# Cabeçalhos da aba Invoices.
_INVOICE_HEADERS = [
    "Arquivo",
    "Nº Fatura",
    "Data Emissão",
    "Fornecedor",
    "Qtd Itens",
    "Subtotal",
    "Imposto",
    "Total",
    "Status",
]
_ANOMALY_HEADERS = ["Arquivo", "Código", "Severidade", "Mensagem"]


class ReportBuilder:
    """Monta um arquivo ``.xlsx`` com as abas Invoices, Anomalies e Summary.

    Usa XlsxWriter, que por padrão escreve strings via *shared strings table*
    (abordagem shared-strings-safe, sem strings inline duplicadas).
    """

    def build(
        self,
        results: list[tuple[Invoice, ValidationResult]],
        output_path: Path,
    ) -> Path:
        """Escreve o relatório em ``output_path`` e retorna o caminho."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        workbook = xlsxwriter.Workbook(str(output_path))
        try:
            fmt = self._build_formats(workbook)
            self._write_invoices_sheet(workbook, results, fmt)
            self._write_anomalies_sheet(workbook, results, fmt)
            self._write_summary_sheet(workbook, results, fmt)
        finally:
            workbook.close()
        logger.success("Relatório gerado: {}", output_path)
        return output_path

    def _build_formats(self, wb: xlsxwriter.Workbook) -> dict[str, object]:
        """Cria e retorna os formatos reutilizáveis da planilha."""
        return {
            "header": wb.add_format(
                {
                    "bold": True,
                    "font_color": "#FFFFFF",
                    "bg_color": "#1F4E78",
                    "border": 1,
                    "align": "center",
                    "valign": "vcenter",
                }
            ),
            "money": wb.add_format({"num_format": "#,##0.00", "border": 1}),
            "cell": wb.add_format({"border": 1}),
            "date": wb.add_format({"num_format": "yyyy-mm-dd", "border": 1}),
            "ok": wb.add_format({"border": 1, "font_color": "#107C10", "bold": True}),
            "bad": wb.add_format({"border": 1, "font_color": "#C00000", "bold": True}),
            "title": wb.add_format({"bold": True, "font_size": 14}),
            "kpi_label": wb.add_format(
                {"bold": True, "border": 1, "bg_color": "#DDEBF7"}
            ),
            "kpi_value": wb.add_format({"border": 1, "align": "right"}),
            "kpi_money": wb.add_format(
                {"border": 1, "align": "right", "num_format": "#,##0.00"}
            ),
        }

    def _write_header(self, sheet, headers: list[str], fmt: dict[str, object]) -> None:
        for col, title in enumerate(headers):
            sheet.write(0, col, title, fmt["header"])

    def _write_invoices_sheet(
        self,
        wb: xlsxwriter.Workbook,
        results: list[tuple[Invoice, ValidationResult]],
        fmt: dict[str, object],
    ) -> None:
        sheet = wb.add_worksheet("Invoices")
        sheet.freeze_panes(1, 0)
        self._write_header(sheet, _INVOICE_HEADERS, fmt)

        for row, (inv, res) in enumerate(results, start=1):
            sheet.write(row, 0, inv.source_file, fmt["cell"])
            sheet.write(row, 1, inv.invoice_number or "", fmt["cell"])
            if inv.issue_date is not None:
                sheet.write_datetime(row, 2, inv.issue_date, fmt["date"])
            else:
                sheet.write(row, 2, "", fmt["cell"])
            sheet.write(row, 3, inv.vendor or "", fmt["cell"])
            sheet.write_number(row, 4, len(inv.line_items), fmt["cell"])
            self._write_money(sheet, row, 5, inv.subtotal, fmt)
            self._write_money(sheet, row, 6, inv.tax, fmt)
            self._write_money(sheet, row, 7, inv.total, fmt)
            status = "OK" if res.is_valid and not res.has_anomalies else "ANOMALIA"
            style = fmt["ok"] if status == "OK" else fmt["bad"]
            sheet.write(row, 8, status, style)

        sheet.set_column(0, 0, 22)
        sheet.set_column(3, 3, 26)
        sheet.set_column(5, 7, 12)
        sheet.set_column(8, 8, 12)

    def _write_anomalies_sheet(
        self,
        wb: xlsxwriter.Workbook,
        results: list[tuple[Invoice, ValidationResult]],
        fmt: dict[str, object],
    ) -> None:
        sheet = wb.add_worksheet("Anomalies")
        sheet.freeze_panes(1, 0)
        self._write_header(sheet, _ANOMALY_HEADERS, fmt)

        row = 1
        for inv, res in results:
            if not res.has_anomalies:
                continue
            for anomaly in res.anomalies:
                sheet.write(row, 0, inv.source_file, fmt["cell"])
                sheet.write(row, 1, anomaly.code, fmt["cell"])
                severity_style = (
                    fmt["bad"] if anomaly.severity.value == "ERROR" else fmt["cell"]
                )
                sheet.write(row, 2, anomaly.severity.value, severity_style)
                sheet.write(row, 3, anomaly.message, fmt["cell"])
                row += 1

        sheet.set_column(0, 0, 22)
        sheet.set_column(1, 1, 20)
        sheet.set_column(2, 2, 12)
        sheet.set_column(3, 3, 60)

    def _write_summary_sheet(
        self,
        wb: xlsxwriter.Workbook,
        results: list[tuple[Invoice, ValidationResult]],
        fmt: dict[str, object],
    ) -> None:
        sheet = wb.add_worksheet("Summary")
        sheet.write(0, 0, "Resumo do Processamento", fmt["title"])

        count = len(results)
        totals = [inv.total for inv, _ in results if inv.total is not None]
        total_value = sum(totals, Decimal("0"))
        with_anomalies = sum(1 for _, res in results if res.has_anomalies)
        avg_total = (total_value / len(totals)) if totals else Decimal("0")

        rows: list[tuple[str, object, bool]] = [
            ("Faturas processadas", count, False),
            ("Valor total (soma)", float(total_value), True),
            ("Faturas com anomalias", with_anomalies, False),
            ("Total médio por fatura", float(avg_total), True),
        ]
        for i, (label, value, is_money) in enumerate(rows, start=2):
            sheet.write(i, 0, label, fmt["kpi_label"])
            value_fmt = fmt["kpi_money"] if is_money else fmt["kpi_value"]
            sheet.write(i, 1, value, value_fmt)

        sheet.set_column(0, 0, 26)
        sheet.set_column(1, 1, 16)

    def _write_money(
        self, sheet, row: int, col: int, value: Decimal | None, fmt: dict[str, object]
    ) -> None:
        """Escreve um valor monetário (ou célula vazia se ``None``)."""
        if value is None:
            sheet.write(row, col, "", fmt["cell"])
        else:
            sheet.write_number(row, col, float(value), fmt["money"])
