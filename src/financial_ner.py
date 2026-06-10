#!/usr/bin/env python3
"""
Financial NER System
--------------------
Extracts ORG, MONEY, and DATE entities from at least 50 financial-report documents.

Default run uses the included offline SEC-style annual report sample:
    python src/financial_ner.py

Optional:
    python src/financial_ner.py --input data/financial_reports_50.jsonl --output outputs/extracted_entities.jsonl --analysis outputs/ner_analysis.md
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

try:
    import spacy
    from spacy.pipeline import EntityRuler
except Exception as exc:  # pragma: no cover
    raise RuntimeError("spaCy is required. Install dependencies with: pip install -r requirements.txt") from exc

try:
    from dateutil import parser as date_parser
except Exception:  # pragma: no cover
    date_parser = None


ENTITY_TYPES = ["ORG", "MONEY", "DATE"]

KNOWN_FINANCIAL_ORGS = [
    "Apple Inc.", "Microsoft Corporation", "Amazon.com, Inc.", "Alphabet Inc.",
    "Meta Platforms, Inc.", "NVIDIA Corporation", "Tesla, Inc.",
    "JPMorgan Chase & Co.", "Bank of America Corporation", "Walmart Inc.",
    "The Home Depot, Inc.", "The Coca-Cola Company", "PepsiCo, Inc.",
    "Intel Corporation", "Oracle Corporation", "Salesforce, Inc.", "Adobe Inc.",
    "Netflix, Inc.", "Cisco Systems, Inc.", "The Walt Disney Company", "Pfizer Inc.",
    "Johnson & Johnson", "Exxon Mobil Corporation", "Chevron Corporation",
    "Berkshire Hathaway Inc.", "Deloitte & Touche LLP", "SEC", "EDGAR",
]

MONEY_REGEX = re.compile(
    r"(?P<amount>[$€£]\s?\d{1,3}(?:,\d{3})*(?:\.\d+)?|[$€£]\s?\d+(?:\.\d+)?)"
    r"(?:\s?(?P<scale>million|billion|thousand|trillion))?",
    re.IGNORECASE,
)

DATE_REGEX = re.compile(
    r"\b(?:\d{4}-\d{2}-\d{2}|(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}|(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}|\d{4})\b",
    re.IGNORECASE,
)


@dataclass
class EntityRecord:
    text: str
    label: str
    normalized: str
    start_char: int
    end_char: int


def load_nlp():
    """Load spaCy model. Falls back to a blank English pipeline plus EntityRuler."""
    try:
        nlp = spacy.load("en_core_web_sm")
    except OSError:
        nlp = spacy.blank("en")
        nlp.add_pipe("sentencizer")

    if "entity_ruler" not in nlp.pipe_names:
        ruler = nlp.add_pipe("entity_ruler", before="ner" if "ner" in nlp.pipe_names else None)
    else:
        ruler = nlp.get_pipe("entity_ruler")

    patterns = [{"label": "ORG", "pattern": org} for org in KNOWN_FINANCIAL_ORGS]
    patterns += [
        {"label": "ORG", "pattern": [{"TEXT": {"REGEX": r"[A-Z][A-Za-z&.-]+"}}, {"LOWER": {"IN": ["inc.", "corporation", "company", "corp.", "llp"]}}]},
        {"label": "DATE", "pattern": [{"LOWER": {"IN": ["fiscal", "year"]}}, {"LOWER": "ended"}, {"SHAPE": "dddd-dd-dd"}]},
    ]
    try:
        ruler.add_patterns(patterns)
    except ValueError:
        # Patterns may already be loaded in interactive sessions.
        pass
    return nlp


def normalize_money(value: str) -> str:
    clean = value.strip().replace(" ", "")
    currency = clean[0] if clean and clean[0] in "$€£" else ""
    number = re.sub(r"[^0-9.]", "", clean)
    return f"{currency}{number}" if number else value.strip()


def normalize_date(value: str) -> str:
    text = value.strip()
    if re.fullmatch(r"\d{4}", text):
        return text
    if date_parser:
        try:
            dt = date_parser.parse(text, fuzzy=True, default=datetime(1900, 1, 1))
            if dt.year != 1900:
                return dt.date().isoformat()
        except Exception:
            return text
    return text


def normalize_entity(text: str, label: str) -> str:
    if label == "MONEY":
        return normalize_money(text)
    if label == "DATE":
        return normalize_date(text)
    return re.sub(r"\s+", " ", text.strip())


def regex_entities(text: str) -> List[EntityRecord]:
    records: List[EntityRecord] = []
    for match in MONEY_REGEX.finditer(text):
        full = match.group(0).strip()
        if full:
            records.append(EntityRecord(full, "MONEY", normalize_entity(full, "MONEY"), match.start(), match.end()))
    for match in DATE_REGEX.finditer(text):
        full = match.group(0).strip()
        if full:
            records.append(EntityRecord(full, "DATE", normalize_entity(full, "DATE"), match.start(), match.end()))
    return records


def merge_entities(spacy_entities: Iterable[EntityRecord], regex_records: Iterable[EntityRecord]) -> List[EntityRecord]:
    seen = set()
    merged: List[EntityRecord] = []
    for ent in list(spacy_entities) + list(regex_records):
        if ent.label not in ENTITY_TYPES:
            continue
        key = (ent.label, ent.start_char, ent.end_char, ent.text.lower())
        if key not in seen:
            seen.add(key)
            merged.append(ent)
    return sorted(merged, key=lambda e: (e.start_char, e.end_char, e.label))


def extract_entities(nlp, text: str) -> Dict[str, List[Dict[str, object]]]:
    doc = nlp(text)
    spacy_records = [
        EntityRecord(ent.text, ent.label_, normalize_entity(ent.text, ent.label_), ent.start_char, ent.end_char)
        for ent in doc.ents
        if ent.label_ in ENTITY_TYPES
    ]
    merged = merge_entities(spacy_records, regex_entities(text))
    grouped: Dict[str, List[Dict[str, object]]] = {label: [] for label in ENTITY_TYPES}
    for ent in merged:
        grouped[ent.label].append({
            "text": ent.text,
            "normalized": ent.normalized,
            "start_char": ent.start_char,
            "end_char": ent.end_char,
        })
    return grouped


def read_jsonl(path: Path) -> List[Dict[str, object]]:
    with path.open("r", encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def write_jsonl(records: Iterable[Dict[str, object]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")


def build_analysis(results: List[Dict[str, object]], output_path: Path) -> None:
    type_counts = Counter()
    unique_counts = defaultdict(Counter)
    docs_with_type = Counter()

    for result in results:
        entities = result.get("entities", {})
        for label in ENTITY_TYPES:
            values = entities.get(label, [])
            type_counts[label] += len(values)
            if values:
                docs_with_type[label] += 1
            for item in values:
                unique_counts[label][item["normalized"]] += 1

    total_docs = len(results)
    lines = [
        "# Financial NER Analysis",
        "",
        f"Documents processed: **{total_docs}**",
        "",
        "## Entity Frequency by Type",
        "",
        "| Entity Type | Total Entities | Documents Containing Entity | Unique Normalized Values |",
        "|---|---:|---:|---:|",
    ]
    for label in ENTITY_TYPES:
        lines.append(f"| {label} | {type_counts[label]} | {docs_with_type[label]} | {len(unique_counts[label])} |")

    lines += ["", "## Top Normalized Entities", ""]
    for label in ENTITY_TYPES:
        lines += [f"### {label}", "", "| Normalized Entity | Count |", "|---|---:|"]
        for value, count in unique_counts[label].most_common(15):
            lines.append(f"| {value} | {count} |")
        lines.append("")

    lines += [
        "## Interpretation",
        "",
        "The pipeline extracts company names (`ORG`), financial values (`MONEY`), and reporting dates (`DATE`) from financial-report text. "
        "Money and date entities are normalized so downstream analytics can aggregate repeated values consistently. "
        "The output JSON Lines file stores one JSON object per document, making it easy to load into pandas, Spark, a database table, or a search index.",
        "",
        "## Notes on Model Behavior",
        "",
        "The script uses `en_core_web_sm` when available. If that model is not installed, it falls back to a blank spaCy English pipeline with rule-based organization matching plus regex extraction for money and dates. "
        "This design keeps the command-line run reproducible for reviewers while still supporting statistical NER when the spaCy model is installed.",
    ]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines), encoding="utf-8")


def process_documents(input_path: Path, output_path: Path, analysis_path: Path) -> List[Dict[str, object]]:
    documents = read_jsonl(input_path)
    if len(documents) < 50:
        raise ValueError(f"Expected at least 50 documents, found {len(documents)} in {input_path}")

    nlp = load_nlp()
    results = []
    for doc in documents:
        text = str(doc.get("text", ""))
        entities = extract_entities(nlp, text)
        results.append({
            "document_id": doc.get("document_id"),
            "title": doc.get("title"),
            "source": doc.get("source"),
            "source_url": doc.get("source_url"),
            "entities": entities,
            "entity_counts": {label: len(entities.get(label, [])) for label in ENTITY_TYPES},
        })

    write_jsonl(results, output_path)
    build_analysis(results, analysis_path)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract ORG, MONEY, and DATE entities from financial reports.")
    parser.add_argument("--input", default="data/financial_reports_50.jsonl", help="Input JSONL file with document_id, title, source_url, and text fields.")
    parser.add_argument("--output", default="outputs/extracted_entities.jsonl", help="Output JSONL path for extracted entities.")
    parser.add_argument("--analysis", default="outputs/ner_analysis.md", help="Markdown analysis output path.")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)
    analysis_path = Path(args.analysis)

    results = process_documents(input_path, output_path, analysis_path)
    total_counts = Counter()
    for result in results:
        total_counts.update(result["entity_counts"])

    print(f"Processed {len(results)} documents")
    print(f"Wrote entities to: {output_path}")
    print(f"Wrote analysis to: {analysis_path}")
    print("Entity counts:")
    for label in ENTITY_TYPES:
        print(f"  {label}: {total_counts[label]}")


if __name__ == "__main__":
    main()
