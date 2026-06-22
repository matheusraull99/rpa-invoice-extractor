"""Gera PDFs de faturas sintéticas (com e sem anomalias) para testes offline.

Uso:
    python scripts/generate_samples.py [--output sample_data]

O layout textual é propositalmente simples e previsível para que o extrator
baseado em regex consiga lê-lo de volta. Nenhum dado real/proprietário é usado.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


@dataclass
class SampleLineItem:
    description: str
    quantity: Decimal
    unit_price: Decimal
    amount: Decimal


@dataclass
class SampleInvoice:
    """Definição de uma fatura sintética a ser renderizada em PDF."""

    filename: str
    invoice_number: str
    issue_date: str
    vendor: str
    items: list[SampleLineItem]
    subtotal: Decimal
    tax: Decimal
    total: Decimal
    note: str = ""
    # Quando True, omite a linha "Issue Date" (simula campo obrigatório ausente).
    omit_date: bool = False


def _money(value: Decimal) -> str:
    return f"{value:,.2f}"


def _item(desc: str, qty: str, unit: str, amount: str) -> SampleLineItem:
    """Atalho para criar um item de linha a partir de strings."""
    return SampleLineItem(desc, Decimal(qty), Decimal(unit), Decimal(amount))


def _inv(**kwargs: object) -> SampleInvoice:
    """Atalho para construir uma fatura sintética (mantém linhas curtas)."""
    return SampleInvoice(**kwargs)  # type: ignore[arg-type]


def _build_samples() -> list[SampleInvoice]:
    """Define o conjunto de ~6 faturas: algumas boas, algumas com anomalias."""
    return [
        # 1) Totalmente válida.
        _inv(
            filename="invoice_001_ok.pdf",
            invoice_number="INV-1001",
            issue_date="2026-01-15",
            vendor="Tech Solutions Ltda",
            items=[
                _item("Consultoria RPA", "10", "150.00", "1500.00"),
                _item("Licenca de software", "2", "250.00", "500.00"),
            ],
            subtotal=Decimal("2000.00"),
            tax=Decimal("200.00"),
            total=Decimal("2200.00"),
            note="Fatura totalmente consistente.",
        ),
        # 2) Válida, valores maiores.
        _inv(
            filename="invoice_002_ok.pdf",
            invoice_number="INV-1002",
            issue_date="2026-02-03",
            vendor="Cloud Brasil S.A.",
            items=[
                _item("Servidores cloud", "3", "1200.00", "3600.00"),
                _item("Suporte mensal", "1", "800.00", "800.00"),
            ],
            subtotal=Decimal("4400.00"),
            tax=Decimal("440.00"),
            total=Decimal("4840.00"),
            note="Fatura consistente.",
        ),
        # 3) ANOMALIA: subtotal + imposto != total (total errado).
        _inv(
            filename="invoice_003_bad_total.pdf",
            invoice_number="INV-1003",
            issue_date="2026-02-20",
            vendor="Robotics Co",
            items=[_item("Automacao de processos", "5", "300.00", "1500.00")],
            subtotal=Decimal("1500.00"),
            tax=Decimal("150.00"),
            total=Decimal("9999.00"),
            note="Total deliberadamente incorreto.",
        ),
        # 4) ANOMALIA: soma dos itens != subtotal.
        _inv(
            filename="invoice_004_bad_subtotal.pdf",
            invoice_number="INV-1004",
            issue_date="2026-03-01",
            vendor="EduTech",
            items=[
                _item("Treinamento", "4", "100.00", "400.00"),
                _item("Material didatico", "4", "50.00", "200.00"),
            ],
            subtotal=Decimal("999.00"),
            tax=Decimal("99.90"),
            total=Decimal("1098.90"),
            note="Subtotal não bate com a soma dos itens.",
        ),
        # 5) ANOMALIA: item de linha com qtd x unitário != valor.
        _inv(
            filename="invoice_005_bad_lineitem.pdf",
            invoice_number="INV-1005",
            issue_date="2026-03-10",
            vendor="DevHouse",
            items=[_item("Horas de desenvolvimento", "8", "120.00", "9999.00")],
            subtotal=Decimal("960.00"),
            tax=Decimal("96.00"),
            total=Decimal("1056.00"),
            note="Valor do item de linha não bate com qtd x unitário.",
        ),
        # 6) ANOMALIA: campo obrigatório ausente (data de emissão).
        _inv(
            filename="invoice_006_missing_date.pdf",
            invoice_number="INV-1006",
            issue_date="2026-03-22",
            vendor="MaintPro",
            items=[_item("Manutencao preventiva", "1", "700.00", "700.00")],
            subtotal=Decimal("700.00"),
            tax=Decimal("70.00"),
            total=Decimal("770.00"),
            note="Data de emissão ausente.",
            omit_date=True,
        ),
    ]


def _render(sample: SampleInvoice, output_dir: Path) -> Path:
    """Renderiza uma fatura sintética em PDF e retorna o caminho."""
    path = output_dir / sample.filename
    pdf = canvas.Canvas(str(path), pagesize=A4)
    width, height = A4
    x = 50
    y = height - 60

    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(x, y, "FATURA / INVOICE")
    y -= 40

    pdf.setFont("Helvetica", 11)
    pdf.drawString(x, y, f"Invoice No: {sample.invoice_number}")
    y -= 18
    if not sample.omit_date:
        pdf.drawString(x, y, f"Issue Date: {sample.issue_date}")
        y -= 18
    pdf.drawString(x, y, f"Vendor: {sample.vendor}")
    y -= 30

    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(x, y, "ITEMS")
    y -= 18
    pdf.setFont("Helvetica", 10)
    # Cada item em uma linha: descrição  qtd  unitário  valor.
    for item in sample.items:
        line = (
            f"{item.description}    "
            f"{_money(item.quantity)}    "
            f"{_money(item.unit_price)}    "
            f"{_money(item.amount)}"
        )
        pdf.drawString(x, y, line)
        y -= 16
    y -= 14

    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(x, y, "SUMMARY")
    y -= 18
    pdf.setFont("Helvetica", 11)
    pdf.drawString(x, y, f"Subtotal: {_money(sample.subtotal)}")
    y -= 16
    pdf.drawString(x, y, f"Tax: {_money(sample.tax)}")
    y -= 16
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(x, y, f"Total Due: {_money(sample.total)}")

    pdf.save()
    return path


def generate(output_dir: Path) -> list[Path]:
    """Gera todas as faturas de exemplo em ``output_dir``."""
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = [_render(sample, output_dir) for sample in _build_samples()]
    return paths


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera PDFs de faturas sintéticas.")
    parser.add_argument("--output", type=Path, default=Path("sample_data"))
    args = parser.parse_args()
    paths = generate(args.output)
    print(f"Gerados {len(paths)} PDF(s) em {args.output}:")
    for p in paths:
        print(f"  - {p.name}")


if __name__ == "__main__":
    main()
