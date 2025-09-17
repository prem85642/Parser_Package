import fitz  # PyMuPDF
import json
import re
from typing import Dict, List, Any
from dataclasses import dataclass
import pandas as pd

@dataclass
class ContentBlock:
    """Data class to represent different types of content blocks"""
    type: str
    section: str
    subsection: str
    text: str
    data: Any = None

class PDFParser:
    def __init__(self, pdf_path: str):
        self.pdf_path = pdf_path
        self.doc = None
        self.extracted_data = {"pages": []}

    def open_pdf(self):
        """Open the PDF document"""
        try:
            self.doc = fitz.open(self.pdf_path)
            return True
        except Exception as e:
            print(f"Error opening PDF: {e}")
            return False

    def close_pdf(self):
        """Close the PDF document"""
        if self.doc:
            self.doc.close()

    def identify_content_type(self, text_block: str) -> str:
        """Identify the type of content block"""
        # Table detection patterns
        table_patterns = [
            r'\d+\.\d+.*\d+\.\d+',  # Numbers with decimals in rows
            r'[A-Za-z\s]+\s+\d+\.\d+\s+\d+\.\d+',  # Text followed by numbers
            r'^\s*\|.*\|\s*$',  # Pipe-separated content
        ]

        # Chart/Graph detection
        chart_patterns = [
            r'(chart|graph|figure|diagram)',
            r'(performance|returns|growth)',
            r'NAV Movement|Risk-O-Meter'
        ]

        # Header detection
        header_patterns = [
            r'^[A-Z\s]{3,}$',  # All caps text
            r'^\d+\s+.*FUND.*$',  # Fund names with numbers
            r'^.*FACTSHEET.*$'  # Factsheet headers
        ]

        text_lower = text_block.lower()

        # Check for tables
        for pattern in table_patterns:
            if re.search(pattern, text_block, re.MULTILINE):
                return "table"

        # Check for charts
        for pattern in chart_patterns:
            if re.search(pattern, text_lower):
                return "chart"

        # Check for headers
        for pattern in header_patterns:
            if re.search(pattern, text_block):
                return "header"

        return "paragraph"

    def extract_table_data(self, text_block: str) -> Dict[str, Any]:
        """Extract structured data from table text"""
        lines = text_block.strip().split('\n')
        table_data = []

        for line in lines:
            # Split by multiple spaces or tabs
            row_data = re.split(r'\s{2,}|\t', line.strip())
            if len(row_data) > 1:
                table_data.append(row_data)

        return {
            "rows": len(table_data),
            "columns": len(table_data[0]) if table_data else 0,
            "data": table_data
        }

    def identify_section(self, text: str, page_num: int) -> tuple:
        """Identify section and subsection from text"""
        section_patterns = {
            "fund_details": r"(fund|scheme|investment objective)",
            "performance": r"(performance|returns|nav|growth)",
            "portfolio": r"(portfolio|holdings|composition)",
            "market_update": r"(market update|economic|outlook)",
            "risk": r"(risk|volatility|standard deviation)",
            "expense": r"(expense|fee|cost|load)"
        }

        text_lower = text.lower()

        for section_name, pattern in section_patterns.items():
            if re.search(pattern, text_lower):
                return section_name.replace('_', ' ').title(), ""

        return "General", ""

    def clean_text(self, text: str) -> str:
        """Clean and format extracted text"""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove special characters that might cause issues
        text = re.sub(r'[^\w\s\.\,\-\%\(\)\/\:]', '', text)
        return text.strip()

    def extract_financial_data(self, text: str) -> Dict[str, Any]:
        """Extract financial metrics and data"""
        financial_data = {}

        # NAV patterns
        nav_match = re.search(r'NAV.*?(\d+\.\d+)', text)
        if nav_match:
            financial_data['nav'] = float(nav_match.group(1))

        # AUM patterns
        aum_match = re.search(r'AUM.*?(\d+\.?\d*)\s*crore', text)
        if aum_match:
            financial_data['aum_crores'] = float(aum_match.group(1))

        # Returns patterns
        returns_pattern = r'(\d+\.\d+)%?\s*(returns?|growth)'
        returns_matches = re.findall(returns_pattern, text, re.IGNORECASE)
        if returns_matches:
            financial_data['returns'] = [float(match[0]) for match in returns_matches]

        return financial_data

    def process_page(self, page_num: int) -> Dict[str, Any]:
        """Process a single page and extract structured content"""
        page = self.doc.load_page(page_num)

        # Extract text
        text = page.get_text()

        # Extract tables (if any)
        tables = []
        try:
            table_list = page.find_tables()
            for table in table_list:
                table_data = table.extract()
                tables.append({
                    "type": "table",
                    "rows": len(table_data),
                    "columns": len(table_data[0]) if table_data else 0,
                    "data": table_data
                })
        except:
            pass

        # Split text into blocks
        text_blocks = text.split('\n\n')
        content_blocks = []

        for block in text_blocks:
            if not block.strip():
                continue

            content_type = self.identify_content_type(block)
            section, subsection = self.identify_section(block, page_num)
            cleaned_text = self.clean_text(block)

            content_block = {
                "type": content_type,
                "section": section,
                "subsection": subsection,
                "text": cleaned_text
            }

            # Add specific data based on content type
            if content_type == "table":
                content_block["table_data"] = self.extract_table_data(block)
            elif content_type == "paragraph":
                financial_data = self.extract_financial_data(block)
                if financial_data:
                    content_block["financial_metrics"] = financial_data

            content_blocks.append(content_block)

        return {
            "page_number": page_num + 1,
            "content_blocks": content_blocks,
            "tables": tables,
            "total_text_length": len(text),
            "block_count": len(content_blocks)
        }

    def parse_pdf(self) -> Dict[str, Any]:
        """Main method to parse the entire PDF"""
        if not self.open_pdf():
            return {"error": "Failed to open PDF"}

        try:
            # Process each page
            for page_num in range(self.doc.page_count):
                page_data = self.process_page(page_num)
                self.extracted_data["pages"].append(page_data)

            # Add metadata
            self.extracted_data["metadata"] = {
                "total_pages": self.doc.page_count,
                "extraction_timestamp": pd.Timestamp.now().isoformat(),
                "pdf_path": self.pdf_path
            }

            # Extract fund metadata
            fund_metadata = self.extract_fund_metadata()
            self.extracted_data["fund_metadata"] = fund_metadata


        except Exception as e:
            return {"error": f"Error processing PDF: {e}"}
        finally:
            self.close_pdf()

        return self.extracted_data

    def save_to_json(self, output_path: str) -> bool:
        """Save extracted data to JSON file"""
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(self.extracted_data, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"Error saving JSON: {e}")
            return False

# Enhanced version with advanced features
class AdvancedPDFParser(PDFParser):
    def __init__(self, pdf_path: str):
        super().__init__(pdf_path)
        self.fund_name = None
        self.fund_type = None

    def extract_fund_metadata(self) -> Dict[str, Any]:
        """Extract fund-specific metadata"""
        metadata = {}

        if self.doc:
            first_page = self.doc.load_page(0)
            text = first_page.get_text()

            # Extract fund name
            fund_name_pattern = r'(\d{3}\s*ONE\s+[A-Z\s]+FUND)'
            fund_match = re.search(fund_name_pattern, text)
            if fund_match:
                metadata['fund_name'] = fund_match.group(1).strip()

            # Extract fund type
            fund_type_patterns = {
                'equity': r'equity|stock|growth',
                'debt': r'debt|bond|income',
                'hybrid': r'hybrid|balanced|mixed',
                'liquid': r'liquid|money market'
            }

            text_lower = text.lower()
            for fund_type, pattern in fund_type_patterns.items():
                if re.search(pattern, text_lower):
                    metadata['fund_type'] = fund_type
                    break

        return metadata

def main():
    """Main execution function"""
    # Configuration
    pdf_path = "360ONE-MF-May 2025.pdf.pdf"
    output_json_path = "extracted_fund_data.json"

    # Initialize parser
    parser = AdvancedPDFParser(pdf_path)

    print("Starting PDF parsing...")

    # Parse PDF
    extracted_data = parser.parse_pdf()

    if "error" in extracted_data:
        print(f"Error: {extracted_data['error']}")
        return

    # Save to JSON
    if parser.save_to_json(output_json_path):
        print(f"Successfully extracted data to {output_json_path}")
        print(f"Total pages processed: {len(extracted_data['pages'])}")

        # Print summary statistics
        total_blocks = sum(page['block_count'] for page in extracted_data['pages'])
        total_tables = sum(len(page['tables']) for page in extracted_data['pages'])

        print(f"Total content blocks: {total_blocks}")
        print(f"Total tables extracted: {total_tables}")
    else:
        print("Failed to save JSON file")

if __name__ == "__main__":
    main()