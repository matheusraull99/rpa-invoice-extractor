"""Orquestrador: lê uma pasta de PDFs, extrai, valida e gera o relatório."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from loguru import logger

from invoice_extractor.models import Invoice, ValidationResult
from invoice_extractor.services.extractor import InvoiceExtractor
from invoice_extractor.services.report import ReportBuilder
from invoice_extractor.services.validator import InvoiceValidator


class InvoiceProcessor:
    """Encapsula o pipeline completo de processamento de faturas."""

    def __init__(
        self,
        extractor: InvoiceExtractor | None = None,
        validator: InvoiceValidator | None = None,
        report_builder: ReportBuilder | None = None,
    ) -> None:
        self.extractor = extractor or InvoiceExtractor()
        self.validator = validator or InvoiceValidator()
        self.report_builder = report_builder or ReportBuilder()

    def process_directory(
        self, input_dir: Path, output_dir: Path
    ) -> tuple[Path, list[tuple[Invoice, ValidationResult]]]:
        """Processa todos os PDFs de ``input_dir`` e gera o relatório.

        Retorna o caminho do ``.xlsx`` e a lista de (fatura, resultado).
        """
        pdfs = sorted(input_dir.glob("*.pdf"))
        if not pdfs:
            raise FileNotFoundError(f"Nenhum PDF encontrado em: {input_dir}")

        logger.info("Encontrados {} PDF(s) em {}", len(pdfs), input_dir)
        results: list[tuple[Invoice, ValidationResult]] = []
        for pdf in pdfs:
            invoice = self.extractor.extract_from_pdf(pdf)
            validation = self.validator.validate(invoice)
            results.append((invoice, validation))

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = output_dir / f"invoice_report_{timestamp}.xlsx"
        self.report_builder.build(results, output_path)

        anomalous = sum(1 for _, res in results if res.has_anomalies)
        logger.info(
            "Processamento concluído: {} fatura(s), {} com anomalias.",
            len(results),
            anomalous,
        )
        return output_path, results
