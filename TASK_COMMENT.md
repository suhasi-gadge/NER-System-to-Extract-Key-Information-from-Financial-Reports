GitHub Repository: <https://github.com/suhasi-gadge/NER-System-to-Extract-Key-Information-from-Financial-Reports>

I completed the Financial Report NER System task using SEC EDGAR annual-report style financial documents as the public financial-report source.

Included deliverables:

- `src/financial_ner.py` — command-line Python script for extracting `ORG`, `MONEY`, and `DATE` entities
- `data/financial_reports_50.jsonl` — 50 financial-report documents used as the input corpus
- `outputs/extracted_entities.jsonl` — structured JSON Lines output with extracted and normalized entities per document
- `outputs/ner_analysis.md` — entity frequency analysis by type, document coverage, and top normalized entities
- `README.md` — setup, execution instructions, output interpretation, and methodology
- `requirements.txt` — Python dependencies

Run command:

```bash
python src/financial_ner.py
```

The script processes 50 documents and generates both expected output files without errors.
