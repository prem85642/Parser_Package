# PDF to JSON Parser (Fund Factsheet Assignment)

## Objective
Python program to parse PDF fund factsheets into structured JSON.

## Features
- Extracts paragraphs, tables, charts
- Identifies sections (Fund Details, Performance, Market Update, Portfolio, Risk)
- Extracts financial metrics (NAV, AUM, Returns)
- Detects fund metadata (Fund Name, Fund Type)
- Outputs JSON with metadata (pages, timestamp, etc.)

## Files
- parser.py → Main Python script (Advanced Parser)
- extracted_fund_data.json → Sample output JSON

## Dependencies
```bash
pip install PyMuPDF pandas
```

## Run
```bash
python parser.py
```

## Example Output
```json
{
  "pages": [ { "page_number": 1, "content_blocks": [...] } ],
  "fund_metadata": {"fund_name": "360 ONE FOCUSED EQUITY FUND", "fund_type": "equity"},
  "metadata": {"total_pages": 6, "extraction_timestamp": "2025-09-17T04:21:00", "pdf_path": "Fund Factsheet.pdf"}
}
```
