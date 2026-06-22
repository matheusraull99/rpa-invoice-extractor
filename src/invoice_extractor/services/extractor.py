"""Extrator de faturas baseado em texto/regex (PDFs com camada de texto, sem OCR)."""

from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from loguru import logger
from pypdf import PdfReader

from invoice_extractor.models import Invoice, LineItem

# --- Regex de campos de cabeçalho ------------------------------------------------
# Toleram espaçamento variável e rótulos em PT/EN.
_INVOICE_NO_RE = re.compile(
    r"(?:Invoice\s*(?:No\.?|Number)|Fatura\s*(?:N[ºo°]\.?|Numero|Número))"
    r"\s*[:#]?\s*([A-Za-z0-9\-/]+)",
    re.IGNORECASE,
)
_DATE_RE = re.compile(
    r"(?:Issue\s*Date|Date|Data\s*(?:de\s*)?Emiss[aã]o|Data)"
    r"\s*[:]?\s*(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})",
    re.IGNORECASE,
)
_VENDOR_RE = re.compile(
    r"(?:Vendor|Fornecedor|Emitente)\s*[:]?\s*(.+)",
    re.IGNORECASE,
)
_SUBTOTAL_RE = re.compile(
    r"(?:Subtotal)\s*[:]?\s*R?\$?\s*([\d.,]+)", re.IGNORECASE
)
_TAX_RE = re.compile(
    r"(?:Tax|Imposto|ICMS|Tributo)\s*[:]?\s*R?\$?\s*([\d.,]+)", re.IGNORECASE
)
# \b evita casar o "total" dentro de "Subtotal".
_TOTAL_RE = re.compile(
    r"\b(?:Total\s*Due|Grand\s*Total|Total)\s*[:]?\s*R?\$?\s*([\d.,]+)", re.IGNORECASE
)

# Linha de item: "<descrição>  <qtd>  <preço unit>  <valor>"
# Os três últimos campos são numéricos; a descrição é o resto à esquerda.
_LINE_ITEM_RE = re.compile(
    r"^(?P<desc>.+?)\s+(?P<qty>[\d.,]+)\s+(?P<unit>[\d.,]+)\s+(?P<amount>[\d.,]+)\s*$"
)

# Marcadores que delimitam a tabela de itens no texto gerado.
_ITEMS_START = "ITEMS"
_ITEMS_END = "SUMMARY"


def _to_decimal(raw: str) -> Decimal | None:
    """Converte uma string monetária (PT ou EN) em :class:`Decimal`.

    Lida com ``1.234,56`` (PT) e ``1,234.56`` (EN) detectando o separador
    decimal pela posição do último ``.``/``,``.
    """
    raw = raw.strip()
    if not raw:
        return None
    # Decide qual símbolo é o separador decimal: o que aparecer por último.
    last_dot = raw.rfind(".")
    last_comma = raw.rfind(",")
    if last_comma > last_dot:
        # Formato PT: ponto = milhar, vírgula = decimal.
        normalized = raw.replace(".", "").replace(",", ".")
    else:
        # Formato EN: vírgula = milhar, ponto = decimal.
        normalized = raw.replace(",", "")
    try:
        return Decimal(normalized).quantize(Decimal("0.01"))
    except InvalidOperation:
        logger.warning("Não foi possível converter valor monetário: {!r}", raw)
        return None


def _parse_date(raw: str) -> date | None:
    """Tenta interpretar a data em formatos ISO ou dd/mm/aaaa."""
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw.strip(), fmt).date()
        except ValueError:
            continue
    logger.warning("Data não reconhecida: {!r}", raw)
    return None


def _search_first(pattern: re.Pattern[str], text: str) -> str | None:
    """Retorna o primeiro grupo capturado de ``pattern`` em ``text``, ou ``None``."""
    match = pattern.search(text)
    return match.group(1).strip() if match else None


class InvoiceExtractor:
    """Extrai um :class:`Invoice` a partir do texto de um PDF.

    A extração é tolerante a falhas: campos ausentes viram ``None`` e itens de
    linha malformados são ignorados, deixando a validação a cargo do validador.
    """

    def extract_from_text(self, text: str, source_file: str) -> Invoice:
        """Extrai uma fatura a partir de um bloco de texto já lido do PDF."""
        invoice_number = _search_first(_INVOICE_NO_RE, text)

        raw_date = _search_first(_DATE_RE, text)
        issue_date = _parse_date(raw_date) if raw_date else None

        vendor = _search_first(_VENDOR_RE, text)

        raw_subtotal = _search_first(_SUBTOTAL_RE, text)
        subtotal = _to_decimal(raw_subtotal) if raw_subtotal else None

        raw_tax = _search_first(_TAX_RE, text)
        tax = _to_decimal(raw_tax) if raw_tax else None

        raw_total = _search_first(_TOTAL_RE, text)
        total = _to_decimal(raw_total) if raw_total else None

        line_items = self._extract_line_items(text)

        invoice = Invoice(
            source_file=source_file,
            invoice_number=invoice_number,
            issue_date=issue_date,
            vendor=vendor,
            line_items=line_items,
            subtotal=subtotal,
            tax=tax,
            total=total,
        )
        logger.debug(
            "Extraído {}: nº={} itens={} total={}",
            source_file,
            invoice_number,
            len(line_items),
            total,
        )
        return invoice

    def extract_from_pdf(self, pdf_path: Path) -> Invoice:
        """Lê o PDF em ``pdf_path`` e extrai a fatura."""
        logger.info("Lendo PDF: {}", pdf_path.name)
        reader = PdfReader(str(pdf_path))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        return self.extract_from_text(text, pdf_path.name)

    def _extract_line_items(self, text: str) -> list[LineItem]:
        """Extrai os itens de linha entre os marcadores ITEMS e SUMMARY."""
        upper = text.upper()
        start = upper.find(_ITEMS_START)
        end = upper.find(_ITEMS_END)
        if start == -1:
            return []
        block = text[start:end] if end != -1 else text[start:]

        items: list[LineItem] = []
        for line in block.splitlines():
            stripped = line.strip()
            if not stripped or stripped.upper().startswith(_ITEMS_START):
                continue
            match = _LINE_ITEM_RE.match(stripped)
            if not match:
                continue
            qty = _to_decimal(match.group("qty"))
            unit = _to_decimal(match.group("unit"))
            amount = _to_decimal(match.group("amount"))
            if qty is None or unit is None or amount is None:
                continue
            items.append(
                LineItem(
                    description=match.group("desc").strip(),
                    quantity=qty,
                    unit_price=unit,
                    amount=amount,
                )
            )
        return items
