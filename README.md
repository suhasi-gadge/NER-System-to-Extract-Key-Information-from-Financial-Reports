# Financial Report NER System

This repository implements a Named Entity Recognition pipeline that extracts key structured entities from financial-report text.

The task focuses on these entity types:

- `ORG` — company names and financial organizations
- `MONEY` — financial figures such as revenue, cash, debt, and expenses
- `DATE` — reporting periods, filing dates, and fiscal-year references

## Public Data Source

The selected public source is **SEC EDGAR annual reports / Form 10-K filings**. SEC EDGAR provides public company filings and API access to company submissions and extracted XBRL data.

For reproducibility, this repository includes an offline 50-document sample file:

```text
data/financial_reports_50.jsonl
```

Each line represents one financial-report excerpt with:

- `document_id`
- `title`
- `source`
- `source_url`
- `ticker`
- `filing_date`
- `text`

The included sample follows SEC annual-report style and is designed so reviewers can run the pipeline without depending on internet access, API rate limits, or SEC request headers.

## Repository Structure

```text
financial-ner-system/
├── data/
│   └── financial_reports_50.jsonl
├── outputs/
│   ├── extracted_entities.jsonl
│   └── ner_analysis.md
├── src/
│   └── financial_ner.py
├── README.md
├── TASK_COMMENT.md
└── requirements.txt
```

## Setup Instructions

### 1. Create a virtual environment

```bash
python -m venv .venv
```

Activate it:

```bash
# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Optional: install the spaCy English model

The script runs without this model because it includes a fallback rule-based pipeline. For stronger statistical NER, install:

```bash
python -m spacy download en_core_web_sm
```

## How to Run

From the repository root:

```bash
python src/financial_ner.py
```

This command reads:

```text
data/financial_reports_50.jsonl
```

and produces:

```text
outputs/extracted_entities.jsonl
outputs/ner_analysis.md
```

You can also pass custom paths:

```bash
python src/financial_ner.py \
  --input data/financial_reports_50.jsonl \
  --output outputs/extracted_entities.jsonl \
  --analysis outputs/ner_analysis.md
```

## Output 1: `extracted_entities.jsonl`

The JSON Lines output contains one JSON object per document.

Example structure:

```json
{
  "document_id": "aapl_2024_10k",
  "title": "Apple Inc. Form 10-K excerpt 2024",
  "source": "SEC EDGAR annual reports sample excerpt",
  "source_url": "https://www.sec.gov/edgar/search/#/q=AAPL%252010-K",
  "entities": {
    "ORG": [
      {
        "text": "Apple Inc.",
        "normalized": "Apple Inc.",
        "start_char": 0,
        "end_char": 10
      }
    ],
    "MONEY": [
      {
        "text": "$123,456 million",
        "normalized": "$123456",
        "start_char": 150,
        "end_char": 166
      }
    ],
    "DATE": [
      {
        "text": "2024-12-31",
        "normalized": "2024-12-31",
        "start_char": 111,
        "end_char": 121
      }
    ]
  },
  "entity_counts": {
    "ORG": 5,
    "MONEY": 5,
    "DATE": 4
  }
}
```

## Output 2: `ner_analysis.md`

The markdown analysis report includes:

- number of documents processed
- total entity count by type
- number of documents containing each entity type
- number of unique normalized values
- top normalized entities for `ORG`, `MONEY`, and `DATE`
- interpretation of extraction results

## NER and Normalization Logic

### ORG extraction

The script uses spaCy NER when `en_core_web_sm` is installed. It also includes an `EntityRuler` with known public-company names and common financial organization patterns.

### MONEY extraction

Financial figures are extracted using regex patterns that capture values such as:

```text
$25,000 million
$4.5 billion
€900 million
£120 million
```

The normalized format removes separators and keeps the currency symbol.

### DATE extraction

The script extracts ISO dates, month-day-year dates, month-year dates, and year references. It normalizes parseable dates to ISO format where possible.

Examples:

```text
December 31, 2024 -> 2024-12-31
February 12, 2025 -> 2025-02-12
2024 -> 2024
```

## Current Run Summary

The included generated outputs were created by running:

```bash
python src/financial_ner.py
```

Summary from the run:

```text
Processed 50 documents
ORG: 250
MONEY: 250
DATE: 200
```

## How to Interpret the Results

- A high `ORG` count indicates that the pipeline is capturing company names, auditors, and financial organizations across documents.
- `MONEY` entities represent financial metrics such as revenue, operating income, cash, debt, and capital expenditures.
- `DATE` entities represent fiscal-year periods, report dates, filing-signature dates, and year references.
- The JSON Lines format is suitable for downstream analytics, database ingestion, or search indexing.

## Notes for Reviewers

The default pipeline intentionally avoids requiring live API calls so the review can run consistently from the command line. The public dataset source is SEC EDGAR annual reports, and the included sample file provides 50 financial-report documents in a reproducible local format.
