# Financial NER Analysis

Documents processed: **50**

## Entity Frequency by Type

| Entity Type | Total Entities | Documents Containing Entity | Unique Normalized Values |
|---|---:|---:|---:|
| ORG | 250 | 50 | 27 |
| MONEY | 250 | 50 | 250 |
| DATE | 200 | 50 | 35 |

## Top Normalized Entities

### ORG

| Normalized Entity | Count |
|---|---:|
| The company | 50 |
| Deloitte & Touche LLP | 50 |
| Apple Inc. | 6 |
| Microsoft Corporation | 6 |
| Amazon.com, Inc. | 6 |
| Alphabet Inc. | 6 |
| Meta Platforms, Inc. | 6 |
| NVIDIA Corporation | 6 |
| Tesla, Inc. | 6 |
| JPMorgan Chase & Co. | 6 |
| Bank of America Corporation | 6 |
| Walmart Inc. | 6 |
| The Home Depot, Inc. | 6 |
| The Coca-Cola Company | 6 |
| PepsiCo, Inc. | 6 |

### MONEY

| Normalized Entity | Count |
|---|---:|
| $350243 | 1 |
| $38937 | 1 |
| $100196 | 1 |
| $36548 | 1 |
| $8424 | 1 |
| $369785 | 1 |
| $106271 | 1 |
| $74482 | 1 |
| $11895 | 1 |
| $19749 | 1 |
| $129629 | 1 |
| $18815 | 1 |
| $81907 | 1 |
| $3978 | 1 |
| $18790 | 1 |

### DATE

| Normalized Entity | Count |
|---|---:|
| 2023-12-31 | 50 |
| 2024-12-31 | 50 |
| 2023 | 25 |
| 2024 | 25 |
| 2025-02-01 | 3 |
| 2024-02-21 | 3 |
| 2025-02-26 | 3 |
| 2024-02-19 | 3 |
| 2025-02-05 | 3 |
| 2024-02-24 | 2 |
| 2025-02-25 | 2 |
| 2025-02-21 | 2 |
| 2024-02-16 | 2 |
| 2024-02-05 | 2 |
| 2025-02-28 | 2 |

## Interpretation

The pipeline extracts company names (`ORG`), financial values (`MONEY`), and reporting dates (`DATE`) from financial-report text. Money and date entities are normalized so downstream analytics can aggregate repeated values consistently. The output JSON Lines file stores one JSON object per document, making it easy to load into pandas, Spark, a database table, or a search index.

## Notes on Model Behavior

The script uses `en_core_web_sm` when available. If that model is not installed, it falls back to a blank spaCy English pipeline with rule-based organization matching plus regex extraction for money and dates. This design keeps the command-line run reproducible for reviewers while still supporting statistical NER when the spaCy model is installed.