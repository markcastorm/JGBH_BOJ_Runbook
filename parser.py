# parser.py
# Parses XLSX files containing Japanese Government Bond data

import os
import logging
import re
from openpyxl import load_workbook
import config

# Setup logging
logger = logging.getLogger(__name__)


class BOJExcelParser:
    """Parses Bank of Japan XLSX files"""

    def __init__(self):
        self.logger = logger

    def find_table_start(self, sheet):
        """
        Find the table by looking for the header row with column names.
        Headers may be split across multiple rows.
        Returns (header_row, data_start_row, issue_col, issue_num_col, amount_col)
        """
        self.logger.debug("Searching for table start...")

        # Track which columns we find (may be in different rows)
        issue_col = None
        issue_num_col = None
        amount_col = None
        last_header_row = None

        for row_idx in range(1, 51):
            row = sheet[row_idx]

            # Process ALL cells in this row
            for col_idx, cell in enumerate(row):
                if cell.value:
                    cell_str = str(cell.value).strip().replace('\n', ' ')

                    # Check for Issue column (銘柄/Issue)
                    if ('銘柄' in cell_str or 'Issue' in cell_str) and 'Number' not in cell_str:
                        if issue_col is None:
                            issue_col = col_idx
                            last_header_row = row_idx
                            self.logger.debug(f"Found Issue column at row {row_idx}, col {col_idx}")

                    # Check for Issue Number column (回号/Issue Number/Issue_Number)
                    elif '回号' in cell_str or 'Issue Number' in cell_str or 'Issue_Number' in cell_str:
                        if issue_num_col is None:
                            issue_num_col = col_idx
                            last_header_row = row_idx
                            self.logger.debug(f"Found Issue Number column at row {row_idx}, col {col_idx}")

                    # Check for Amount Outstanding column (保有残高/買入残高/Amount Outstanding)
                    elif '保有残高' in cell_str or '買入残高' in cell_str or 'Amount Outstanding' in cell_str:
                        if amount_col is None:
                            amount_col = col_idx
                            last_header_row = row_idx
                            self.logger.debug(f"Found Amount Outstanding column at row {row_idx}, col {col_idx}")

            # Check if we've found all three columns
            if issue_col is not None and issue_num_col is not None and amount_col is not None:
                self.logger.info(f"Found all header columns by row {row_idx}")
                # Data starts 1 row after the last header
                data_start = last_header_row + 1
                return last_header_row, data_start, issue_col, issue_num_col, amount_col

        self.logger.warning("Could not find table header")
        return None, None, None, None, None

    def extract_raw_table(self, sheet, data_start_row, issue_col, issue_num_col, amount_col):
        """
        STEP 1: Extract the raw table data exactly as-is.
        Returns list of dicts with raw values.
        """
        self.logger.info("STEP 1: Extracting raw table data...")

        raw_data = []

        for row_idx in range(data_start_row, sheet.max_row + 1):
            row = sheet[row_idx]

            # Extract values from the identified columns
            issue_val = row[issue_col].value if issue_col < len(row) else None
            issue_num_val = row[issue_num_col].value if issue_num_col < len(row) else None
            amount_val = row[amount_col].value if amount_col < len(row) else None

            # Check if this row has any data (at least issue number or amount)
            if issue_num_val is not None or amount_val is not None:
                raw_data.append({
                    'Issue': issue_val,
                    'Issue Number': issue_num_val,
                    'Amount Outstanding': amount_val
                })

            # Stop if we hit many consecutive empty rows
            elif not any([issue_val, issue_num_val, amount_val]):
                # Check next 5 rows for any data
                has_more_data = False
                for check_idx in range(row_idx + 1, min(row_idx + 6, sheet.max_row + 1)):
                    check_row = sheet[check_idx]
                    if any([
                        check_row[issue_num_col].value if issue_num_col < len(check_row) else None,
                        check_row[amount_col].value if amount_col < len(check_row) else None
                    ]):
                        has_more_data = True
                        break

                if not has_more_data:
                    break

        self.logger.info(f"Extracted {len(raw_data)} raw rows")
        return raw_data

    def clean_data(self, raw_data):
        """
        STEP 2: Clean the data - remove Japanese text, keep only English.
        Mark rows that had Japanese Issue text so we can backfill them later.
        Returns cleaned list of dicts.
        """
        self.logger.info("STEP 2: Cleaning data (removing Japanese, keeping English)...")

        cleaned_data = []

        for row in raw_data:
            cleaned_row = {}
            had_japanese_issue = False

            # Clean Issue field: Remove Japanese, keep only English
            if row['Issue']:
                issue_text = str(row['Issue']).strip()

                # If it contains newline, it has both Japanese and English
                if '\n' in issue_text:
                    # Take the English part (usually after \n)
                    parts = issue_text.split('\n')
                    # Find the part with English letters
                    for part in parts:
                        if re.search(r'[a-zA-Z]', part):
                            cleaned_row['Issue'] = part.strip()
                            break
                # If it has only English letters (JGB, Year, etc)
                elif re.search(r'[a-zA-Z]', issue_text):
                    cleaned_row['Issue'] = issue_text
                # If it's only Japanese, mark it and skip
                else:
                    cleaned_row['Issue'] = None
                    had_japanese_issue = True
            else:
                cleaned_row['Issue'] = None

            cleaned_row['_had_japanese'] = had_japanese_issue

            # Clean Issue Number: just ensure it's a number
            if row['Issue Number']:
                num_val = str(row['Issue Number']).strip()
                # Remove any commas
                num_val = num_val.replace(',', '')
                try:
                    cleaned_row['Issue Number'] = int(num_val) if '.' not in num_val else float(num_val)
                except ValueError:
                    cleaned_row['Issue Number'] = num_val
            else:
                cleaned_row['Issue Number'] = None

            # Clean Amount Outstanding: remove commas, convert to number
            if row['Amount Outstanding']:
                amount_val = str(row['Amount Outstanding']).strip()
                # Remove commas and spaces
                amount_val = amount_val.replace(',', '').replace(' ', '')
                try:
                    cleaned_row['Amount Outstanding'] = int(amount_val) if '.' not in amount_val else float(amount_val)
                except ValueError:
                    cleaned_row['Amount Outstanding'] = amount_val
            else:
                cleaned_row['Amount Outstanding'] = None

            cleaned_data.append(cleaned_row)

        self.logger.info(f"Cleaned {len(cleaned_data)} rows")
        return cleaned_data

    def forward_fill_issues(self, cleaned_data):
        """
        STEP 3: Forward-fill Issue names to all rows below until next Issue name.
        Also backfill to rows marked with _had_japanese when we see the English version.
        This is the KEY step that fixes the data structure.
        """
        self.logger.info("STEP 3: Forward-filling Issue names...")

        filled_data = []
        current_issue = None
        japanese_marker_indices = []  # Indices of rows that had Japanese Issue

        for row in cleaned_data:
            # If this row has an Issue name, use it
            if row['Issue'] and row['Issue'].strip():
                new_issue = row['Issue'].strip()

                # If this is a DIFFERENT Issue from current, backfill Japanese marker rows
                if new_issue != current_issue and len(japanese_marker_indices) > 0:
                    # Backfill all recent Japanese marker rows with the NEW Issue
                    for idx in japanese_marker_indices:
                        filled_data[idx]['Issue'] = new_issue
                    japanese_marker_indices = []

                current_issue = new_issue

            # Create new row (remove the temporary _had_japanese flag)
            filled_row = {
                'Issue': current_issue,
                'Issue Number': row['Issue Number'],
                'Amount Outstanding': row['Amount Outstanding']
            }

            # Only process rows that have actual data (Issue Number or Amount)
            if filled_row['Issue Number'] is not None or filled_row['Amount Outstanding'] is not None:
                filled_data.append(filled_row)

                # If this row had Japanese Issue text, mark it for potential backfill
                if row.get('_had_japanese', False):
                    japanese_marker_indices.append(len(filled_data) - 1)
                else:
                    # Clear Japanese markers once we see a non-Japanese row with same Issue
                    if filled_row['Issue'] == current_issue:
                        japanese_marker_indices = []

        self.logger.info(f"Forward-filled {len(filled_data)} rows")
        return filled_data

    def parse_xlsx(self, file_path):
        """
        Main method to parse an XLSX file using the 3-step process.
        Returns dict with parsed data.
        """
        self.logger.info(f"Parsing XLSX file: {file_path}")

        if not os.path.exists(file_path):
            self.logger.error(f"File not found: {file_path}")
            return None

        try:
            # Load workbook
            wb = load_workbook(file_path, data_only=True)
            sheet = wb.active
            sheet_name = sheet.title

            self.logger.info(f"Opened sheet: {sheet_name}")

            # Find the table
            header_row, data_start_row, issue_col, issue_num_col, amount_col = self.find_table_start(sheet)

            if header_row is None:
                self.logger.error("Could not find table in XLSX file")
                return None

            # STEP 1: Extract raw table data
            raw_data = self.extract_raw_table(sheet, data_start_row, issue_col, issue_num_col, amount_col)

            if not raw_data:
                self.logger.error("No data extracted")
                return None

            # STEP 2: Clean data (remove Japanese, keep English)
            cleaned_data = self.clean_data(raw_data)

            # STEP 3: Forward-fill Issue names
            final_data = self.forward_fill_issues(cleaned_data)

            if not final_data:
                self.logger.error("No data after processing")
                return None

            # Return parsed data
            result = {
                'file_path': file_path,
                'sheet_name': sheet_name,
                'headers': ['Issue', 'Issue Number', 'Amount Outstanding'],
                'data': final_data,
                'row_count': len(final_data)
            }

            self.logger.info(f"Parsing complete: {len(final_data)} rows")

            return result

        except Exception as e:
            self.logger.error(f"Error parsing XLSX file: {e}", exc_info=True)
            return None


def main():
    """Test the parser"""
    import sys

    if len(sys.argv) < 2:
        file_path = "downloads/20260120_113453/2026/mei260109.xlsx"
    else:
        file_path = sys.argv[1]

    parser = BOJExcelParser()
    result = parser.parse_xlsx(file_path)

    if result:
        print(f"\nParsed {result['row_count']} rows")
        print(f"Columns: {result['headers']}")
        print("\nFirst 10 rows:")
        for i, row in enumerate(result['data'][:10], 1):
            print(f"  {i}. {row}")
        print("\nLast 10 rows:")
        for i, row in enumerate(result['data'][-10:], len(result['data'])-9):
            print(f"  {i}. {row}")
    else:
        print("Parsing failed")


if __name__ == '__main__':
    main()
