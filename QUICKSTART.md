# JGBH_BOJ Runbook - Quick Start Guide

Get started with the Japanese Government Bonds data extraction in 5 minutes.

---

## Step 1: Install Dependencies

```bash
cd D:\Projects\SIMBA-RUNBOOKS\JGBH_BOJ_Runbook
pip install -r requirements.txt
```

---

## Step 2: Configure Date Filter

Open **[config.py](config.py)** and choose your date filter mode.

### Get Latest Data (Default)
```python
# Lines 31-43 in config.py
TARGET_DATE = None
TARGET_YEAR = None
TARGET_MONTH_YEAR = None
PROCESS_ALL_YEARS = False
```

### Get Specific Year (e.g., 2026)
```python
TARGET_DATE = None
TARGET_YEAR = 2026          # ← Change this
TARGET_MONTH_YEAR = None
PROCESS_ALL_YEARS = False
```

### Get Specific Month (e.g., January 2026)
```python
TARGET_DATE = None
TARGET_YEAR = None
TARGET_MONTH_YEAR = '01.2026'  # ← Change this (mm.yyyy)
PROCESS_ALL_YEARS = False
```

### Get Specific Date (e.g., Jan 9, 2026)
```python
TARGET_DATE = '09.01.2026'  # ← Change this (dd.mm.yyyy)
TARGET_YEAR = None
TARGET_MONTH_YEAR = None
PROCESS_ALL_YEARS = False
```

---

## Step 3: Run the Pipeline

```bash
python orchestrator.py
```

You'll see:
```
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║          Japanese Government Bonds Held by BOJ               ║
║              Bank of Japan Data Extraction                   ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝

============================================================
STEP 1: DOWNLOADING XLSX FILES
============================================================

[2026] Downloading 1 file(s)...
  [1/1] January 9, 2026
    [OK] Downloaded

============================================================
STEP 2: PARSING XLSX FILES
============================================================

[1/1] Parsing 2026 - January 9, 2026
  [OK] 150 records

============================================================
STEP 3: GENERATING OUTPUT FILES
============================================================

[1/3] Creating data CSV file...
  [OK] JGBH_BOJ_DATA_20260120_143000.csv

[2/3] Creating metadata CSV file...
  [OK] JGBH_BOJ_META_20260120_143000.csv

[3/3] Copying to 'latest' folder...
  [OK] Copied 2 file(s)

============================================================
EXECUTION SUMMARY
============================================================
Status:          SUCCESS
Files Downloaded: 1
Files Parsed:     1
Total Records:    150

Output Files:
  Data File:      output/20260120_143000/JGBH_BOJ_DATA_20260120_143000.csv
  Metadata File:  output/20260120_143000/JGBH_BOJ_META_20260120_143000.csv

Latest Folder:    output/latest
============================================================
```

---

## Step 4: View Results

### Latest Data (Always Most Recent)
```
output/latest/JGBH_BOJ_DATA_latest.csv
output/latest/JGBH_BOJ_META_latest.csv
```

### Timestamped Data (Historical)
```
output/20260120_143000/JGBH_BOJ_DATA_20260120_143000.csv
output/20260120_143000/JGBH_BOJ_META_20260120_143000.csv
```

### Data Format
```csv
Issue,Issue Number,Amount Outstanding
2-Year JGB,457,16190
2-Year JGB,458,10858
5-Year JGB,147,61427
5-Year JGB,148,68366
...
```

---

## Common Configurations

### See Browser While Running
```python
# Line 95 in config.py
HEADLESS_MODE = False
```

### Enable Detailed Logs
```python
# Line 96 in config.py
DEBUG_MODE = True
```

### Download All Available Years
```python
# Line 41 in config.py
PROCESS_ALL_YEARS = True
```

---

## Troubleshooting

### "ChromeDriver not found"
```bash
pip install webdriver-manager
```

### "No files downloaded"
- Check your date configuration
- Try `HEADLESS_MODE = False` to see browser
- Check logs: `logs/{timestamp}/jgbh_boj_{timestamp}.log`

### "Could not find table"
- Enable `DEBUG_MODE = True`
- Check logs for details
- Verify XLSX file structure

---

## Next Steps

- Read full documentation: **[README.md](README.md)**
- Modify configuration: **[config.py](config.py)**
- View logs: `logs/{timestamp}/`
- Check downloads: `downloads/{timestamp}/`

---

## File Structure

```
JGBH_BOJ_Runbook/
├── orchestrator.py    ← Run this!
├── config.py          ← Configure here
├── requirements.txt   ← Install dependencies
├── downloads/         ← XLSX files
├── output/            ← CSV files
│   └── latest/        ← Most recent data
└── logs/              ← Execution logs
```

---

**Need help?** Check logs in `logs/{timestamp}/jgbh_boj_{timestamp}.log`
