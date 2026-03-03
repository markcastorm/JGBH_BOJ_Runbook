# config.py
# Bank of Japan - Japanese Government Bonds Data Collection Configuration

import os
from datetime import datetime

# =============================================================================
# DATA SOURCE CONFIGURATION
# =============================================================================

BASE_URL = 'https://www.boj.or.jp/en/statistics/boj/other/mei/release/index.htm'
PROVIDER_NAME = 'Bank of Japan'
DATASET_NAME = 'JGBH_BOJ'
COUNTRY = 'Japan'
CURRENCY = 'JPY'

# =============================================================================
# TIMESTAMPED FOLDERS CONFIGURATION
# =============================================================================

# Generate timestamp for this run (format: YYYYMMDD_HHMMSS)
RUN_TIMESTAMP = datetime.now().strftime('%Y%m%d_%H%M%S')

# Use timestamped folders to avoid conflicts between runs
USE_TIMESTAMPED_FOLDERS = True

# =============================================================================
# PROCESSING CONFIGURATION - DATE FILTERING
# =============================================================================

# IMPORTANT: Set ONE of the following options (set others to None):

# Option 1: Specific date (format: dd.mm.yyyy)
# Example: '09.01.2026' will download only data for January 9, 2026
TARGET_DATE = None

# Option 2: Specific year (downloads all data for that year)
# Example: 2026 will download all 2026 data
TARGET_YEAR = None

# Option 3: Specific month and year (format: mm.yyyy)
# Example: '01.2026' will download all January 2026 data
TARGET_MONTH_YEAR = None

# Option 4: Process all available years
PROCESS_ALL_YEARS = False

# If all above are None/False, will automatically get latest available data

# =============================================================================
# WEB SCRAPING SELECTORS
# =============================================================================

SELECTORS = {
    # Year links on main page
    'year_links_container': 'div.outline.mod_outer',
    'year_links': 'ul.link-list02 li a',

    # Data table on year pages
    'data_table': 'table.js-tbl',
    'table_head': 'table.js-tbl thead',
    'table_body': 'table.js-tbl tbody',
    'table_rows': 'tbody tr',

    # Table cells
    'date_cell': 'td',
    'data_link': 'a',
}

# =============================================================================
# EXCEL PARSING CONFIGURATION
# =============================================================================

# Japanese to English column mapping
COLUMN_MAPPING = {
    '銘柄': 'Issue',
    '回号': 'Issue Number',
    '買入残高': 'Amount Outstanding',
    # Alternative variations
    'Issue': 'Issue',
    'Issue_Number': 'Issue Number',
    'Amount_Outstanding': 'Amount Outstanding'
}

# Expected output columns (exact order)
OUTPUT_COLUMNS = [
    'Issue',
    'Issue Number',
    'Amount Outstanding'
]

# Japanese headers to detect (for table finding)
JAPANESE_HEADERS = ['銘柄', '回号', '買入残高']

# Unit indicator in Japanese (for detection)
UNIT_INDICATOR = '(単位:億円)'  # (100 million yen)

# =============================================================================
# METADATA STANDARD FIELDS
# =============================================================================

METADATA_DEFAULTS = {
    'FREQUENCY': 'D',  # Daily (data released periodically)
    'AGGREGATION_TYPE': 'END_OF_PERIOD',
    'UNIT_TYPE': 'LEVEL',
    'DATA_TYPE': 'CURRENCY',
    'DATA_UNIT': 'JPY 100 Million',
    'SEASONALLY_ADJUSTED': 'NSA',
    'ANNUALIZED': False,
    'PROVIDER_MEASURE_URL': BASE_URL,
    'PROVIDER': 'AfricaAI',
    'SOURCE': 'BOJ',
    'SOURCE_DESCRIPTION': PROVIDER_NAME,
    'COUNTRY': COUNTRY,
    'DATASET': DATASET_NAME
}

# Metadata file columns
METADATA_COLUMNS = [
    'CODE',
    'DESCRIPTION',
    'FREQUENCY',
    'MULTIPLIER',
    'AGGREGATION_TYPE',
    'UNIT_TYPE',
    'DATA_TYPE',
    'DATA_UNIT',
    'SEASONALLY_ADJUSTED',
    'ANNUALIZED',
    'PROVIDER_MEASURE_URL',
    'PROVIDER',
    'SOURCE',
    'SOURCE_DESCRIPTION',
    'COUNTRY',
    'DATASET'
]

# =============================================================================
# DATE FORMATS
# =============================================================================

# Output date format for data files
DATE_FORMAT_OUTPUT = '%Y-%m-%d'

# Datetime format for metadata
DATETIME_FORMAT_META = '%Y-%m-%d %H:%M:%S'

# Filename date format
FILENAME_DATE_FORMAT = '%Y%m%d'

# Date parsing patterns (from website)
DATE_PATTERNS = [
    '%b. %d, %Y',  # Jan. 14, 2026
    '%B %d, %Y',   # January 14, 2026
    '%b %d, %Y',   # Jan 14, 2026
]

# =============================================================================
# BROWSER CONFIGURATION
# =============================================================================

HEADLESS_MODE = False
DEBUG_MODE = True
WAIT_TIMEOUT = 20
PAGE_LOAD_DELAY = 3
DOWNLOAD_WAIT_TIME = 10  # Wait time for XLSX download

# =============================================================================
# DOWNLOAD CONFIGURATION
# =============================================================================

# Parallel downloads (faster for multiple files)
PARALLEL_DOWNLOADS = True
MAX_WORKERS = 3
DOWNLOAD_DELAY = 1.0  # Seconds between requests

# =============================================================================
# OUTPUT CONFIGURATION
# =============================================================================

# Base directories
BASE_DOWNLOAD_DIR = './downloads'
BASE_OUTPUT_DIR = './output'
BASE_LOG_DIR = './logs'

# Apply timestamping if enabled
if USE_TIMESTAMPED_FOLDERS:
    DOWNLOAD_DIR = os.path.join(BASE_DOWNLOAD_DIR, RUN_TIMESTAMP)
    OUTPUT_DIR = os.path.join(BASE_OUTPUT_DIR, RUN_TIMESTAMP)
    LOG_DIR = os.path.join(BASE_LOG_DIR, RUN_TIMESTAMP)
else:
    DOWNLOAD_DIR = BASE_DOWNLOAD_DIR
    OUTPUT_DIR = BASE_OUTPUT_DIR
    LOG_DIR = BASE_LOG_DIR

# Latest folder (always contains most recent extraction)
LATEST_OUTPUT_DIR = os.path.join(BASE_OUTPUT_DIR, 'latest')

# File naming patterns
DATA_FILE_PATTERN = 'JGBH_BOJ_DATA_{timestamp}.csv'
META_FILE_PATTERN = 'JGBH_BOJ_META_{timestamp}.csv'
ZIP_FILE_PATTERN = 'JGBH_BOJ_{timestamp}.zip'

# Log file naming
LOG_FILE_PATTERN = 'jgbh_boj_{timestamp}.log'

# =============================================================================
# LOGGING CONFIGURATION
# =============================================================================

# Log levels: DEBUG, INFO, WARNING, ERROR, CRITICAL
LOG_LEVEL = 'DEBUG' if DEBUG_MODE else 'INFO'

# Log format
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
LOG_DATE_FORMAT = '%Y-%m-%d %H:%M:%S'

# Console output
LOG_TO_CONSOLE = True
LOG_TO_FILE = True

# =============================================================================
# VALIDATION SETTINGS
# =============================================================================

# Validate that all required columns are present
REQUIRE_ALL_COLUMNS = True

# Validate data types
VALIDATE_DATA_TYPES = True

# =============================================================================
# ERROR HANDLING
# =============================================================================

# Continue processing even if some files fail
CONTINUE_ON_ERROR = True

# Maximum retries for download failures
MAX_DOWNLOAD_RETRIES = 3
RETRY_DELAY = 2.0  # Seconds between retries
