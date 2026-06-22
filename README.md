# InvoiceExtractor RPA

[![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Tests](https://img.shields.io/badge/tests-15%20passing-brightgreen?logo=pytest&logoColor=white)](#testes)
[![Ruff](https://img.shields.io/badge/lint-ruff-261230?logo=ruff&logoColor=white)](https://docs.astral.sh/ruff/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

> Robô de RPA que lê PDFs de **faturas/notas**, extrai os campos estruturados,
> **valida** as regras de negócio, sinaliza anomalias e entrega um **relatório
> Excel** pronto para auditoria.

---

## Por que este projeto

No dia a dia de uma operação financeira, conferir faturas manualmente é lento,
repetitivo e sujeito a erro humano: alguém precisa abrir cada PDF, copiar número,
data, fornecedor e valores para uma planilha e ainda checar se as contas fecham.

Este projeto automatiza exatamente esse fluxo — o tipo de tarefa que um
**desenvolvedor de RPA** entrega no mundo real:

- **Lê** os PDFs de uma pasta (camada de texto, sem depender de OCR).
- **Extrai** número, data de emissão, fornecedor, itens de linha, subtotal,
  imposto e total usando expressões regulares tolerantes (PT e EN).
- **Valida** as regras de negócio: itens somam o subtotal? `subtotal + imposto`
  bate com o total? Campos obrigatórios presentes? Data parseável?
- **Sinaliza** cada inconsistência como uma anomalia estruturada (com código e
  severidade).
- **Exporta** um relatório `.xlsx` com três abas (faturas, anomalias e KPIs),
  formatado e pronto para entregar a um gestor.

Tudo roda **100% offline**, sem rede e sem dados reais: um gerador sintético
produz as faturas de exemplo (algumas propositalmente com erros) com `reportlab`.

---

## Arquitetura

```mermaid
flowchart LR
    A[PDFs em sample_data/] --> B[InvoiceExtractor\nregex + pypdf]
    B --> C[Invoice\nPydantic v2]
    C --> D[InvoiceValidator\nregras de negócio]
    D --> E[ValidationResult\nlista de anomalias]
    C --> F[ReportBuilder\nXlsxWriter]
    E --> F
    F --> G[(invoice_report_*.xlsx\nInvoices / Anomalies / Summary)]
    subgraph Orquestração
        H[InvoiceProcessor]
    end
    H -.coordena.-> B
    H -.coordena.-> D
    H -.coordena.-> F
```

Arquitetura em **camadas**, com responsabilidades isoladas e fáceis de testar:

- **`models/`** — domínio com validação Pydantic v2 (`Invoice`, `LineItem`,
  `Anomaly`, `ValidationResult`).
- **`services/`** — lógica de negócio: extração, validação, relatório e o
  orquestrador (`InvoiceProcessor`).
- **`core/`** — infraestrutura: configuração type-safe (`pydantic-settings`) e
  logging estruturado (`Loguru`).

---

## Estrutura do projeto

```
rpa-invoice-extractor/
├── src/
│   └── invoice_extractor/
│       ├── core/
│       │   ├── config.py          # Settings via pydantic-settings (.env opcional)
│       │   └── logging.py         # setup do Loguru
│       ├── models/
│       │   ├── invoice.py         # Invoice + LineItem (Pydantic v2)
│       │   └── validation.py      # Anomaly, AnomalySeverity, ValidationResult
│       ├── services/
│       │   ├── extractor.py       # extração regex/texto (pypdf)
│       │   ├── validator.py       # regras de negócio -> anomalias
│       │   ├── report.py          # relatório Excel (XlsxWriter)
│       │   └── processor.py       # orquestra o pipeline completo
│       └── main.py                # CLI (python -m invoice_extractor.main)
├── scripts/
│   └── generate_samples.py        # gera ~6 PDFs sintéticos (reportlab)
├── tests/                         # pytest (extrator, validador, relatório)
├── sample_data/                   # PDFs de exemplo (gerados)
├── output/                        # relatórios .xlsx gerados
├── pyproject.toml
├── requirements.txt
├── LICENSE
└── README.md
```

---

## Como rodar

> Pré-requisitos: **Windows 11** e **Python 3.13** disponível como `python`.
> Os comandos abaixo usam o Python do ambiente virtual diretamente
> (`./.venv/Scripts/python.exe`), sem precisar ativar o venv.

### 1. Criar o ambiente virtual e instalar dependências

```bash
python -m venv .venv
./.venv/Scripts/python.exe -m pip install --upgrade pip
./.venv/Scripts/python.exe -m pip install -r requirements.txt
./.venv/Scripts/python.exe -m pip install -e .
```

### 2. Gerar os PDFs de exemplo

```bash
./.venv/Scripts/python.exe scripts/generate_samples.py --output sample_data
```

Isso cria 6 faturas em `sample_data/` — duas corretas e quatro com anomalias
propositais (total errado, subtotal inconsistente, item de linha incoerente e
campo obrigatório ausente).

### 3. Rodar o robô

```bash
./.venv/Scripts/python.exe -m invoice_extractor.main --input sample_data --output output
```

O relatório sai em `output/invoice_report_<timestamp>.xlsx` com três abas:

| Aba         | Conteúdo                                                            |
|-------------|---------------------------------------------------------------------|
| `Invoices`  | Tabela com todas as faturas e o status (OK / ANOMALIA).             |
| `Anomalies` | Apenas as faturas com problemas, uma linha por anomalia.           |
| `Summary`   | KPIs: nº de faturas, valor total, nº com anomalias e total médio.  |

### 4. Rodar os testes e o lint

```bash
./.venv/Scripts/python.exe -m pytest
./.venv/Scripts/python.exe -m ruff check .
```

---

## Testes

A suíte cobre as três camadas principais:

- **Extrator** — parsing de cabeçalho, valores monetários (formatos PT e EN),
  itens de linha e ausência de campos.
- **Validador** — fatura boa sem anomalias vs. faturas com total errado,
  subtotal inconsistente, item de linha incoerente, sem itens e tolerância de
  arredondamento.
- **Relatório** — geração das abas esperadas, listagem completa das faturas,
  aba de anomalias só com faturas problemáticas e KPIs do resumo (lido de volta
  com `openpyxl`).

São **15 testes**, todos passando.

---

## Configuração

As configurações são type-safe via `pydantic-settings` e têm padrões sensatos
(o projeto roda sem nenhum `.env`). Para customizar, crie um `.env` na raiz:

```dotenv
INVOICE_INPUT_DIR=sample_data
INVOICE_OUTPUT_DIR=output
INVOICE_LOG_LEVEL=INFO
INVOICE_AMOUNT_TOLERANCE=0.01
```

---

## Roadmap

- [ ] Suporte a OCR (PDFs escaneados) via Tesseract como fallback opcional.
- [ ] Detecção de duplicidade de faturas (mesmo nº/fornecedor).
- [ ] Conector de entrada por e-mail/pasta monitorada (modo *watcher*).
- [ ] Exportação adicional em CSV/JSON para integração com ERPs.
- [ ] Dashboard de KPIs (tendência de valores e anomalias por fornecedor).
- [ ] Notificação automática (WhatsApp/e-mail) ao detectar anomalias críticas.
- [ ] Persistência em SQLite para histórico e comparação entre períodos.

---

## Licença

Distribuído sob a licença **MIT**. Veja [LICENSE](LICENSE).

Feito por **Matheus Raul** — peça de portfólio para a função de
**desenvolvedor de RPA** (Python · automação · Excel).
