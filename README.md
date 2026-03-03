# JGBH_BOJ Runbook

**Japanese Government Bonds Held by the Bank of Japan - Data Extraction Runbook**

Automated data extraction pipeline for downloading, parsing, and transforming JGB holdings data from the Bank of Japan website.

---

## Overview

This runbook extracts Japanese Government Bond (JGB) data held by the Bank of Japan (BOJ) from their official statistics website. The pipeline:

1. **Downloads** XLSX files from BOJ website using Selenium
2. **Parses** XLSX files to extract bond data with dynamic table detection
3. **Generates** clean CSV output files with English headers

### Data Source

- **Provider:** Bank of Japan (BOJ)
- **URL:** https://www.boj.or.jp/en/statistics/boj/other/mei/release/index.htm
- **Data Type:** Japanese Government Bonds holdings
- **Format:** XLSX files (weekly releases)
- **Language:** Japanese (converted to English)

---

## Architecture

Following the CHEF_NOVARTIS reference architecture:

```
JGBH_BOJ_Runbook/
├── config.py              # Central configuration
├── logger_setup.py        # Logging configuration
├── scraper.py             # Selenium web scraper
├── parser.py              # XLSX parser
├── file_generator.py      # CSV generator
├── orchestrator.py        # Main coordinator
├── requirements.txt       # Python dependencies
├── README.md              # Documentation
├── downloads/             # Downloaded XLSX files
│   ├── {timestamp}/
│   │   └── {year}/
│   │       └── meiYYMMDD.xlsx
│   └── latest/
├── output/                # Generated CSV files
│   ├── {timestamp}/
│   │   ├── JGBH_BOJ_DATA_{timestamp}.csv
│   │   └── JGBH_BOJ_META_{timestamp}.csv
│   └── latest/
│       ├── JGBH_BOJ_DATA_latest.csv
│       └── JGBH_BOJ_META_latest.csv
└── logs/                  # Execution logs
    └── {timestamp}/
        └── jgbh_boj_{timestamp}.log
```

---

## Installation

### Prerequisites

- Python 3.8+
- Chrome browser (for Selenium)
- ChromeDriver (automatically managed by webdriver-manager)

### Setup

1. **Clone or navigate to the project directory:**
   ```bash
   cd D:\Projects\SIMBA-RUNBOOKS\JGBH_BOJ_Runbook
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure the runbook:**
   Edit `config.py` to set your date filtering preferences (see Configuration section).

---

## Configuration

### Date Filtering Modes

Edit `config.py` and set **ONE** of the following options:

#### Option 1: Specific Date
Download data for a specific date:
```python
TARGET_DATE = '09.01.2026'  # Format: dd.mm.yyyy
TARGET_YEAR = None
TARGET_MONTH_YEAR = None
PROCESS_ALL_YEARS = False
```

#### Option 2: Specific Year
Download all data for a specific year:
```python
TARGET_DATE = None
TARGET_YEAR = 2026
TARGET_MONTH_YEAR = None
PROCESS_ALL_YEARS = False
```

#### Option 3: Specific Month/Year
Download all data for a specific month:
```python
TARGET_DATE = None
TARGET_YEAR = None
TARGET_MONTH_YEAR = '01.2026'  # Format: mm.yyyy
PROCESS_ALL_YEARS = False
```

#### Option 4: All Years
Download all available data:
```python
TARGET_DATE = None
TARGET_YEAR = None
TARGET_MONTH_YEAR = None
PROCESS_ALL_YEARS = True
```

#### Option 5: Latest (Default)
Automatically get the latest available data:
```python
TARGET_DATE = None
TARGET_YEAR = None
TARGET_MONTH_YEAR = None
PROCESS_ALL_YEARS = False
```

### Other Configuration Options

```python
# Browser settings
HEADLESS_MODE = False      # Set True to run without GUI
DEBUG_MODE = True          # Enable detailed logging

# Download settings
PARALLEL_DOWNLOADS = True  # Enable parallel downloads
MAX_WORKERS = 3           # Number of concurrent downloads

# Output settings
USE_TIMESTAMPED_FOLDERS = True  # Create timestamped folders
```

---

## Usage

### Run the Complete Pipeline

```bash
python orchestrator.py
```

This executes all three steps:
1. Downloads XLSX files
2. Parses XLSX files
3. Generates CSV output files

### Run Individual Components

#### Download Only
```bash
python scraper.py
```

#### Parse Only (requires downloaded files)
```bash
python parser.py path/to/file.xlsx
```

#### Generate Files Only (requires parsed data)
```bash
python file_generator.py
```

---

## Output Files

### Data File (CSV)

**Filename:** `JGBH_BOJ_DATA_{timestamp}.csv`

**Columns:**
- `Issue` - Bond type (e.g., "2-Year JGB", "5-Year JGB")
- `Issue Number` - Issue identifier
- `Amount Outstanding` - Holdings in 100 million yen

**Example:**
```csv
Issue,Issue Number,Amount Outstanding
2-Year JGB,457,16190
2-Year JGB,458,10858
5-Year JGB,147,61427
```

### Metadata File (CSV)

**Filename:** `JGBH_BOJ_META_{timestamp}.csv`

Contains metadata for each bond type with standardized fields:
- CODE, DESCRIPTION, FREQUENCY, MULTIPLIER
- AGGREGATION_TYPE, UNIT_TYPE, DATA_TYPE, DATA_UNIT
- SEASONALLY_ADJUSTED, ANNUALIZED
- PROVIDER_MEASURE_URL, PROVIDER, SOURCE
- COUNTRY, DATASET

### Latest Folder

The `output/latest/` folder always contains the most recent extraction, with filenames:
- `JGBH_BOJ_DATA_latest.csv`
- `JGBH_BOJ_META_latest.csv`

---

## Data Transformation

### Input (Japanese)

Raw XLSX file contains:
- **Japanese headers:** 銘柄 (Issue), 回号 (Issue Number), 買入残高 (Amount Outstanding)
- **Unit indicator:** (単位:億円) = "(100 million yen)"
- Data starts after header rows

### Output (English)

Clean CSV file with:
- **English headers:** Issue, Issue Number, Amount Outstanding
- **Cleaned data:** Commas removed from numbers
- **Consistent format:** Standard CSV structure

---

## Logging

### Log Levels

- **DEBUG:** Detailed execution information (DEBUG_MODE=True)
- **INFO:** General progress messages
- **WARNING:** Non-critical issues
- **ERROR:** Operation failures
- **CRITICAL:** Fatal errors

### Log Files

**Location:** `logs/{timestamp}/jgbh_boj_{timestamp}.log`

**Format:**
```
2026-01-20 14:30:00 - scraper - INFO - Navigating to https://www.boj.or.jp/...
2026-01-20 14:30:05 - scraper - INFO - Found 26 year links
2026-01-20 14:30:10 - parser - INFO - Parsing XLSX file: downloads/2026/mei260109.xlsx
2026-01-20 14:30:12 - parser - INFO - Extracted 150 data rows
```

### Console Output

Real-time progress is displayed with banners and status messages:
```
==============================================================
STEP 1: DOWNLOADING XLSX FILES
==============================================================

[2026] Downloading 1 file(s)...
  [1/1] January 9, 2026
    [OK] Downloaded
```

---

## Error Handling

### Continue on Error

By default, the pipeline continues if individual files fail:
```python
CONTINUE_ON_ERROR = True
```

Set to `False` to stop on first error.

### Retry Logic

Download failures are automatically retried:
```python
MAX_DOWNLOAD_RETRIES = 3
RETRY_DELAY = 2.0  # seconds
```

### Validation

Data validation checks:
- All required columns present
- Numeric values properly formatted
- Non-empty data rows

---

## Key Features

### Dynamic Table Detection

The parser automatically finds data tables in XLSX files without hardcoded row numbers:
- Searches for Japanese or English headers
- Detects table start dynamically
- Handles various XLSX layouts

### Flexible Date Filtering

Configure exactly what data to download:
- Specific dates, months, or years
- All historical data
- Latest available (automatic)

### Timestamped Organization

Each run creates timestamped folders:
- Prevents data conflicts
- Maintains historical records
- Easy to compare runs

### Parallel Downloads

Multiple files downloaded concurrently for faster execution.

### Caching

Downloaded files are cached to avoid redundant downloads in the same directory.

---

## Troubleshooting

### Chrome Driver Issues

**Error:** ChromeDriver not found

**Solution:** Install webdriver-manager (included in requirements.txt):
```bash
pip install webdriver-manager
```

### Table Not Found

**Error:** "Could not find table in XLSX file"

**Solution:**
- Check that XLSX file has expected structure
- Review `config.py` header detection settings
- Enable `DEBUG_MODE = True` for detailed logs

### No Files Downloaded

**Error:** "No files downloaded"

**Solution:**
- Check date configuration matches available data
- Verify website accessibility
- Review logs for specific errors
- Try `HEADLESS_MODE = False` to see browser actions

### Parsing Errors

**Error:** "Parsing failed"

**Solution:**
- Check XLSX file structure manually
- Ensure openpyxl is installed
- Check logs for specific parsing errors

---

## Architecture Patterns

### Following CHEF_NOVARTIS

This runbook follows the proven architecture from CHEF_NOVARTIS:

1. **config.py** - Centralized configuration
2. **logger_setup.py** - Consistent logging
3. **scraper.py** - Data acquisition
4. **parser.py** - Data extraction
5. **file_generator.py** - Output generation
6. **orchestrator.py** - Pipeline coordination

### Key Differences from CHEF_NOVARTIS

| Feature | CHEF_NOVARTIS | JGBH_BOJ |
|---------|---------------|----------|
| **File Format** | PDF | XLSX |
| **Parser** | pdfplumber + camelot | openpyxl |
| **Output** | Excel (DATA.xls) | CSV |
| **Table Detection** | Page scanning | Header detection |
| **Data Structure** | Complex multi-table | Simple 3-column |

---

## Support

For issues or questions:

1. Check logs in `logs/{timestamp}/`
2. Enable `DEBUG_MODE = True` in config.py
3. Review error messages in console output
4. Verify configuration settings

---

## License

This runbook is part of the SIMBA-RUNBOOKS project.

---

## Version History

- **v1.0** (2026-01-20) - Initial release
  - Selenium-based scraper
  - Dynamic XLSX parsing
  - CSV output generation
  - Flexible date filtering
  - Timestamped folder organization
