# debug_excel.py - Inspect Excel file structure

from openpyxl import load_workbook
import sys

if len(sys.argv) < 2:
    print("Usage: python debug_excel.py <path_to_xlsx>")
    sys.exit(1)

file_path = sys.argv[1]
wb = load_workbook(file_path, data_only=True)
sheet = wb.active

print(f"Sheet name: {sheet.title}")
print(f"Dimensions: {sheet.dimensions}")
print()

# Print rows 1-25 with all columns that have data
for row_idx in range(1, 26):
    row = sheet[row_idx]
    values = []
    for col_idx, cell in enumerate(row[:10], start=1):  # First 10 columns
        if cell.value is not None:
            values.append(f"Col{col_idx}={repr(cell.value)}")

    if values:
        print(f"Row {row_idx:2d}: {' | '.join(values)}")
