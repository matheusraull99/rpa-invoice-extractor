"""Entrypoint de linha de comando do InvoiceExtractor RPA."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from loguru import logger

from invoice_extractor.core import get_settings, setup_logging
from invoice_extractor.services import InvoiceProcessor


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Faz o parse dos argumentos da CLI."""
    settings = get_settings()
    parser = argparse.ArgumentParser(
        prog="invoice-extractor",
        description="Lê PDFs de faturas, valida campos e gera relatório Excel.",
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=settings.input_dir,
        help="Pasta com os PDFs de entrada (padrão: sample_data).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=settings.output_dir,
        help="Pasta de saída do relatório (padrão: output).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Função principal. Retorna o código de saída do processo."""
    settings = get_settings()
    setup_logging(settings.log_level)
    args = parse_args(argv)

    logger.info("InvoiceExtractor RPA iniciando...")
    processor = InvoiceProcessor()
    try:
        output_path, results = processor.process_directory(args.input, args.output)
    except FileNotFoundError as exc:
        logger.error("{}", exc)
        return 1

    anomalous = sum(1 for _, res in results if res.has_anomalies)
    logger.success(
        "Concluído. Relatório: {} | {} fatura(s), {} com anomalias.",
        output_path,
        len(results),
        anomalous,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
