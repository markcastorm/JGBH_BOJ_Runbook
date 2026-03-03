# orchestrator.py
# Main coordinator for JGBH_BOJ data extraction pipeline

import logging
import sys
from datetime import datetime
import config
from logger_setup import setup_logging
from scraper import BOJDownloader
from parser import BOJExcelParser
from file_generator import BOJFileGenerator

# Initialize logging
logger = setup_logging()


def print_banner():
    """Display application banner"""
    banner = """
    ==============================================================

          Japanese Government Bonds Held by BOJ
              Bank of Japan Data Extraction

                     JGBH_BOJ Runbook

    ==============================================================
    """
    print(banner)


def print_configuration():
    """Display current configuration settings"""
    print(f"\n{'='*60}")
    print("CONFIGURATION")
    print(f"{'='*60}")
    print(f"Provider:        {config.PROVIDER_NAME}")
    print(f"Dataset:         {config.DATASET_NAME}")
    print(f"Base URL:        {config.BASE_URL}")
    print(f"Run Timestamp:   {config.RUN_TIMESTAMP}")
    print()

    # Date filtering mode
    if config.PROCESS_ALL_YEARS:
        print(f"Mode:            ALL YEARS")
    elif config.TARGET_DATE:
        print(f"Mode:            Specific Date")
        print(f"Target Date:     {config.TARGET_DATE}")
    elif config.TARGET_YEAR:
        print(f"Mode:            Specific Year")
        print(f"Target Year:     {config.TARGET_YEAR}")
    elif config.TARGET_MONTH_YEAR:
        print(f"Mode:            Specific Month/Year")
        print(f"Target:          {config.TARGET_MONTH_YEAR}")
    else:
        print(f"Mode:            Latest Available")

    print()
    print(f"Output Dir:      {config.OUTPUT_DIR}")
    print(f"Download Dir:    {config.DOWNLOAD_DIR}")
    print(f"Log Dir:         {config.LOG_DIR}")
    print(f"{'='*60}\n")


def main():
    """
    Main execution flow:
    1. Download XLSX files
    2. Parse XLSX files
    3. Generate CSV output files
    """

    start_time = datetime.now()

    try:
        # Print banner and configuration
        print_banner()
        print_configuration()

        logger.info("Starting JGBH_BOJ data extraction pipeline")

        # =================================================================
        # STEP 1: DOWNLOAD XLSX FILES
        # =================================================================
        print(f"\n{'#'*60}")
        print("# STEP 1: DOWNLOADING XLSX FILES")
        print(f"{'#'*60}\n")

        logger.info("STEP 1: Starting download...")

        downloader = BOJDownloader()
        downloaded_files = downloader.download_data()

        if not downloaded_files:
            logger.error("No files downloaded. Exiting.")
            print("\n[ERROR] No files were downloaded. Please check the configuration and logs.")
            sys.exit(1)

        logger.info(f"Download complete: {len(downloaded_files)} file(s)")

        # =================================================================
        # STEP 2: PARSE XLSX FILES
        # =================================================================
        print(f"\n{'#'*60}")
        print("# STEP 2: PARSING XLSX FILES")
        print(f"{'#'*60}\n")

        logger.info("STEP 2: Starting parsing...")

        parser = BOJExcelParser()
        parsed_data_list = []

        for i, file_info in enumerate(downloaded_files, 1):
            file_path = file_info['file_path']
            year = file_info['year']
            data_date = file_info['data_date']

            print(f"[{i}/{len(downloaded_files)}] Parsing {year} - {data_date}")

            parsed_data = parser.parse_xlsx(file_path)

            if parsed_data:
                parsed_data_list.append(parsed_data)
                print(f"  [OK] {parsed_data['row_count']} records\n")
            else:
                print(f"  [FAILED] Could not parse file\n")
                logger.warning(f"Failed to parse: {file_path}")

                if not config.CONTINUE_ON_ERROR:
                    logger.error("Stopping due to parse error (CONTINUE_ON_ERROR=False)")
                    sys.exit(1)

        if not parsed_data_list:
            logger.error("No files parsed successfully. Exiting.")
            print("\n[ERROR] No files were parsed successfully. Please check the logs.")
            sys.exit(1)

        logger.info(f"Parsing complete: {len(parsed_data_list)} file(s)")

        # Calculate total records
        total_records = sum(p['row_count'] for p in parsed_data_list)
        print(f"{'='*60}")
        print(f"Parsing complete: {len(parsed_data_list)} file(s), {total_records} records")
        print(f"{'='*60}\n")

        # =================================================================
        # STEP 3: GENERATE OUTPUT FILES
        # =================================================================
        print(f"\n{'#'*60}")
        print("# STEP 3: GENERATING OUTPUT FILES")
        print(f"{'#'*60}\n")

        logger.info("STEP 3: Generating output files...")

        generator = BOJFileGenerator()
        output_files = generator.generate_files(parsed_data_list)

        if not output_files:
            logger.error("Failed to generate output files. Exiting.")
            print("\n[ERROR] Failed to generate output files. Please check the logs.")
            sys.exit(1)

        logger.info("Output file generation complete")

        # =================================================================
        # SUMMARY
        # =================================================================
        end_time = datetime.now()
        duration = end_time - start_time

        print(f"\n{'='*60}")
        print("EXECUTION SUMMARY")
        print(f"{'='*60}")
        print(f"Status:          SUCCESS")
        print(f"Files Downloaded: {len(downloaded_files)}")
        print(f"Files Parsed:     {len(parsed_data_list)}")
        print(f"Total Records:    {total_records}")
        print()
        print(f"Output Files:")
        print(f"  Data File:      {output_files['data_file']}")
        if output_files.get('meta_file'):
            print(f"  Metadata File:  {output_files['meta_file']}")
        print()
        print(f"Latest Folder:    {output_files['latest_dir']}")
        print()
        print(f"Duration:         {duration}")
        print(f"Completed:        {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*60}\n")

        logger.info(f"Pipeline completed successfully in {duration}")
        logger.info(f"Total records extracted: {total_records}")

        return 0

    except KeyboardInterrupt:
        logger.warning("Execution interrupted by user")
        print("\n\n[INTERRUPTED] Execution stopped by user")
        return 1

    except Exception as e:
        logger.critical(f"Unexpected error in main execution: {e}", exc_info=True)
        print(f"\n\n[CRITICAL ERROR] {e}")
        print("Check logs for details.")
        return 1


if __name__ == '__main__':
    exit_code = main()
    sys.exit(exit_code)
