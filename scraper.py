# scraper.py
# Downloads Japanese Government Bond XLSX files from Bank of Japan website

import os
import time
import logging
import re
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import config
import concurrent.futures
import requests

# Setup logging
logger = logging.getLogger(__name__)


class BOJDownloader:
    """Downloads XLSX files from Bank of Japan website"""

    def __init__(self):
        self.driver = None
        self.download_dir = None
        self.logger = logger

    def setup_driver(self):
        """Initialize Chrome driver with download preferences"""

        # Create download directory with timestamp
        self.download_dir = os.path.abspath(config.DOWNLOAD_DIR)
        os.makedirs(self.download_dir, exist_ok=True)

        chrome_options = Options()

        # Set download directory
        prefs = {
            "download.default_directory": self.download_dir,
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
        }
        chrome_options.add_experimental_option("prefs", prefs)

        if config.HEADLESS_MODE:
            chrome_options.add_argument('--headless')
            chrome_options.add_argument('--disable-gpu')

        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--window-size=1920,1080')

        self.driver = webdriver.Chrome(options=chrome_options)
        self.driver.set_page_load_timeout(config.WAIT_TIMEOUT)

        self.logger.info(f"Chrome driver initialized")
        self.logger.info(f"Download directory: {self.download_dir}")

    def navigate_to_main_page(self):
        """Navigate to the main statistics page"""

        self.logger.info(f"Navigating to {config.BASE_URL}")

        self.driver.get(config.BASE_URL)
        time.sleep(config.PAGE_LOAD_DELAY)

        self.logger.info("Page loaded successfully")

    def extract_year_links(self):
        """
        Extract all year links from the main page.
        Returns list of dicts with year and URL.
        """

        self.logger.info("Extracting year links...")

        try:
            # Find all year links
            year_elements = self.driver.find_elements(
                By.CSS_SELECTOR,
                config.SELECTORS['year_links']
            )

            self.logger.info(f"Found {len(year_elements)} year links")

            years = []

            for element in year_elements:
                url = element.get_attribute('href')
                text = element.text.strip()

                # Extract year from text (should be 4-digit year)
                year_match = re.search(r'(\d{4})', text)
                if year_match:
                    year = year_match.group(1)
                    years.append({
                        'year': year,
                        'url': url
                    })
                    self.logger.debug(f"Found year: {year} - {url}")

            self.logger.info(f"Extracted {len(years)} valid year links")
            return years

        except Exception as e:
            self.logger.error(f"Error extracting year links: {e}")
            return []

    def filter_years_by_config(self, years):
        """
        Filter years based on configuration.
        Returns filtered list.
        """

        # Check PROCESS_ALL_YEARS first
        if config.PROCESS_ALL_YEARS:
            self.logger.info(f"Mode: ALL YEARS - {len(years)} year(s)")
            return years

        if config.TARGET_YEAR is not None:
            # Specific year
            target_year_str = str(config.TARGET_YEAR)
            filtered = [y for y in years if y['year'] == target_year_str]
            self.logger.info(f"Mode: Specific year {config.TARGET_YEAR} - {len(filtered)} year(s)")
            return filtered

        if config.TARGET_MONTH_YEAR is not None or config.TARGET_DATE is not None:
            # Need to extract year from month/year or date
            if config.TARGET_MONTH_YEAR:
                target_year = config.TARGET_MONTH_YEAR.split('.')[-1]
            elif config.TARGET_DATE:
                target_year = config.TARGET_DATE.split('.')[-1]
            else:
                target_year = None

            if target_year:
                filtered = [y for y in years if y['year'] == target_year]
                self.logger.info(f"Mode: Date/Month filtering (year: {target_year}) - {len(filtered)} year(s)")
                return filtered

        # Default: Get latest year
        if years:
            years_sorted = sorted(years, key=lambda x: x['year'], reverse=True)
            filtered = [years_sorted[0]]
            self.logger.info(f"Mode: Latest year - {filtered[0]['year']}")
            return filtered

        return []

    def extract_data_links_from_year(self, year_url):
        """
        Navigate to a year page and extract all data download links.
        Returns list of dicts with date, data_date, and URL.
        """

        self.logger.info(f"Extracting data links from: {year_url}")

        try:
            self.driver.get(year_url)
            time.sleep(config.PAGE_LOAD_DELAY)

            # Find the data table
            table = self.driver.find_element(By.CSS_SELECTOR, config.SELECTORS['data_table'])

            # Find all rows in tbody
            rows = table.find_elements(By.CSS_SELECTOR, config.SELECTORS['table_rows'])

            self.logger.info(f"Found {len(rows)} data rows")

            data_links = []

            for row in rows:
                try:
                    cells = row.find_elements(By.TAG_NAME, 'td')
                    if len(cells) >= 2:
                        # First cell: date
                        date_text = cells[0].text.strip()

                        # Second cell: link
                        link_element = cells[1].find_element(By.TAG_NAME, 'a')
                        url = link_element.get_attribute('href')
                        link_text = link_element.text.strip()

                        # Extract "as of" date from link text
                        # Example: "as of January 9, 2026 [XLSX 29KB]"
                        data_date = self.extract_data_date(link_text)

                        data_links.append({
                            'date': date_text,
                            'data_date': data_date,
                            'url': url,
                            'link_text': link_text
                        })
                        self.logger.debug(f"Found data: {date_text} - {data_date} - {url}")

                except Exception as e:
                    self.logger.warning(f"Error extracting row data: {e}")
                    continue

            self.logger.info(f"Extracted {len(data_links)} data links")
            return data_links

        except Exception as e:
            self.logger.error(f"Error extracting data links: {e}")
            return []

    def extract_data_date(self, link_text):
        """
        Extract the data date from link text.
        Example: "as of January 9, 2026 [XLSX 29KB]" -> "January 9, 2026"
        """

        # Pattern: "as of <date>"
        match = re.search(r'as of (.+?)\s*\[', link_text)
        if match:
            return match.group(1).strip()
        return link_text

    def parse_date(self, date_str):
        """
        Parse date string into datetime object.
        Tries multiple formats.
        """

        for pattern in config.DATE_PATTERNS:
            try:
                return datetime.strptime(date_str, pattern)
            except ValueError:
                continue

        # If no pattern matches, log warning
        self.logger.warning(f"Could not parse date: {date_str}")
        return None

    def filter_data_by_config(self, data_links):
        """
        Filter data links based on TARGET_DATE or TARGET_MONTH_YEAR.
        Returns filtered list.
        """

        if config.TARGET_DATE:
            # Parse target date (dd.mm.yyyy)
            try:
                target_dt = datetime.strptime(config.TARGET_DATE, '%d.%m.%Y')
                filtered = []

                for link in data_links:
                    # Match by RELEASE DATE (the date shown in the Date column on website)
                    release_dt = self.parse_date(link['date'])
                    if release_dt and release_dt.date() == target_dt.date():
                        filtered.append(link)

                self.logger.info(f"Date filter: {config.TARGET_DATE} - {len(filtered)} file(s)")
                return filtered
            except ValueError:
                self.logger.error(f"Invalid TARGET_DATE format: {config.TARGET_DATE}")
                return []

        if config.TARGET_MONTH_YEAR:
            # Parse target month/year (mm.yyyy)
            try:
                month_str, year_str = config.TARGET_MONTH_YEAR.split('.')
                target_month = int(month_str)
                target_year = int(year_str)

                filtered = []

                for link in data_links:
                    data_dt = self.parse_date(link['data_date'])
                    if data_dt and data_dt.month == target_month and data_dt.year == target_year:
                        filtered.append(link)

                self.logger.info(f"Month filter: {config.TARGET_MONTH_YEAR} - {len(filtered)} file(s)")
                return filtered
            except ValueError:
                self.logger.error(f"Invalid TARGET_MONTH_YEAR format: {config.TARGET_MONTH_YEAR}")
                return []

        # No specific filter: return latest
        if data_links:
            # Sort by data_date descending
            sorted_links = sorted(
                data_links,
                key=lambda x: self.parse_date(x['data_date']) or datetime.min,
                reverse=True
            )
            filtered = [sorted_links[0]]
            self.logger.info(f"Mode: Latest data - {filtered[0]['data_date']}")
            return filtered

        return data_links

    def download_xlsx_direct(self, data_info, year):
        """
        Download XLSX file directly using requests.
        Returns the local file path if successful.
        """

        date_text = data_info['date']
        url = data_info['url']

        # Create year subdirectory
        year_dir = os.path.join(self.download_dir, year)
        os.makedirs(year_dir, exist_ok=True)

        # Extract filename from URL
        if '/' in url:
            filename = url.split('/')[-1]
        else:
            filename = f"data_{year}.xlsx"

        expected_file = os.path.join(year_dir, filename)

        # Check if file already exists (caching)
        if os.path.exists(expected_file) and os.path.getsize(expected_file) > 1000:
            self.logger.info(f"Cached: {year} - {filename}")
            return expected_file

        self.logger.info(f"Downloading {year} - {date_text}")

        try:
            # Download with requests
            response = requests.get(url, timeout=30, stream=True)
            response.raise_for_status()

            # Save file
            with open(expected_file, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)

            # Verify file size
            if os.path.getsize(expected_file) > 1000:
                self.logger.info(f"Downloaded: {year} - {os.path.getsize(expected_file)} bytes")
                return expected_file
            else:
                os.remove(expected_file)
                self.logger.error(f"Download failed - file too small: {year}")
                return None

        except Exception as e:
            self.logger.error(f"Download failed for {year}: {e}")
            return None

    def download_data(self):
        """
        Main method to download data files based on configuration.
        Returns list of downloaded file paths and metadata.
        """

        try:
            self.setup_driver()
            self.navigate_to_main_page()

            # Step 1: Get year links
            all_years = self.extract_year_links()

            if not all_years:
                self.logger.error("No year links found")
                return []

            # Step 2: Filter years based on configuration
            target_years = self.filter_years_by_config(all_years)

            if not target_years:
                self.logger.error("No years match the specified criteria")
                return []

            print(f"\n{'='*60}")
            print(f"Processing {len(target_years)} year(s)")
            print(f"{'='*60}\n")

            # Step 3: For each year, extract and download data links
            all_downloaded_files = []

            for year_info in target_years:
                year = year_info['year']
                year_url = year_info['url']

                print(f"\n[{year}] Extracting data links...")
                data_links = self.extract_data_links_from_year(year_url)

                if not data_links:
                    print(f"[{year}] No data links found")
                    continue

                # Filter data links based on date configuration
                filtered_links = self.filter_data_by_config(data_links)

                if not filtered_links:
                    print(f"[{year}] No data matches filter criteria")
                    continue

                print(f"[{year}] Downloading {len(filtered_links)} file(s)...")

                # Download files
                for i, link_info in enumerate(filtered_links, 1):
                    print(f"  [{i}/{len(filtered_links)}] {link_info['data_date']}")

                    file_path = self.download_xlsx_direct(link_info, year)
                    if file_path:
                        all_downloaded_files.append({
                            'year': year,
                            'date': link_info['date'],
                            'data_date': link_info['data_date'],
                            'file_path': file_path
                        })
                        print(f"    [OK] Downloaded\n")
                    else:
                        print(f"    [FAILED]\n")

                    time.sleep(config.DOWNLOAD_DELAY)

            print(f"\n{'='*60}")
            print(f"Download complete: {len(all_downloaded_files)} file(s) successful")
            print(f"{'='*60}\n")

            return all_downloaded_files

        finally:
            if self.driver:
                self.driver.quit()
                self.logger.info("Browser closed")


def main():
    """Test the downloader"""
    downloader = BOJDownloader()
    results = downloader.download_data()

    print("\nDownloaded files:")
    for result in results:
        print(f"  {result['year']} ({result['data_date']}): {result['file_path']}")


if __name__ == '__main__':
    main()
