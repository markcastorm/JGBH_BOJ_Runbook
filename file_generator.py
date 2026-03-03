# file_generator.py
# Generates CSV output files and metadata from parsed data

import os
import csv
import logging
import shutil
from datetime import datetime
import config

# Setup logging
logger = logging.getLogger(__name__)


class BOJFileGenerator:
    """Generates CSV data and metadata files"""

    def __init__(self):
        self.logger = logger

    def create_data_file(self, parsed_data_list):
        """
        Create CSV data file from parsed data.
        parsed_data_list: list of parsed data dicts from parser

        Returns the output file path.
        """

        self.logger.info("Creating CSV data file...")

        # Create output directory
        os.makedirs(config.OUTPUT_DIR, exist_ok=True)

        # Generate output filename
        data_filename = config.DATA_FILE_PATTERN.format(timestamp=config.RUN_TIMESTAMP)
        data_file_path = os.path.join(config.OUTPUT_DIR, data_filename)

        # Collect all data rows from all parsed files
        all_data = []

        for parsed_data in parsed_data_list:
            if parsed_data and 'data' in parsed_data:
                all_data.extend(parsed_data['data'])

        if not all_data:
            self.logger.error("No data to write")
            return None

        self.logger.info(f"Total records: {len(all_data)}")

        # Write CSV file
        try:
            with open(data_file_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(
                    f,
                    fieldnames=config.OUTPUT_COLUMNS,
                    extrasaction='ignore'  # Ignore extra columns
                )

                # Write header
                writer.writeheader()

                # Write data rows
                for row in all_data:
                    writer.writerow(row)

            self.logger.info(f"Data file created: {data_file_path}")
            self.logger.info(f"Records written: {len(all_data)}")

            return data_file_path

        except Exception as e:
            self.logger.error(f"Error creating data file: {e}", exc_info=True)
            return None

    def create_meta_file(self, parsed_data_list):
        """
        Create CSV metadata file.
        Returns the metadata file path.
        """

        self.logger.info("Creating metadata file...")

        # Create output directory
        os.makedirs(config.OUTPUT_DIR, exist_ok=True)

        # Generate metadata filename
        meta_filename = config.META_FILE_PATTERN.format(timestamp=config.RUN_TIMESTAMP)
        meta_file_path = os.path.join(config.OUTPUT_DIR, meta_filename)

        # Collect unique issues from parsed data
        unique_issues = set()

        for parsed_data in parsed_data_list:
            if parsed_data and 'data' in parsed_data:
                for row in parsed_data['data']:
                    if 'Issue' in row:
                        unique_issues.add(row['Issue'])

        if not unique_issues:
            self.logger.warning("No unique issues found for metadata")
            return None

        self.logger.info(f"Unique issues: {len(unique_issues)}")

        # Create metadata rows
        meta_rows = []

        for issue in sorted(unique_issues):
            # Generate code from issue name
            code = self.generate_code(issue)

            meta_row = {
                'CODE': code,
                'DESCRIPTION': f"{issue} held by Bank of Japan",
                'FREQUENCY': config.METADATA_DEFAULTS['FREQUENCY'],
                'MULTIPLIER': '100000000',  # 100 million yen
                'AGGREGATION_TYPE': config.METADATA_DEFAULTS['AGGREGATION_TYPE'],
                'UNIT_TYPE': config.METADATA_DEFAULTS['UNIT_TYPE'],
                'DATA_TYPE': config.METADATA_DEFAULTS['DATA_TYPE'],
                'DATA_UNIT': config.METADATA_DEFAULTS['DATA_UNIT'],
                'SEASONALLY_ADJUSTED': config.METADATA_DEFAULTS['SEASONALLY_ADJUSTED'],
                'ANNUALIZED': str(config.METADATA_DEFAULTS['ANNUALIZED']),
                'PROVIDER_MEASURE_URL': config.METADATA_DEFAULTS['PROVIDER_MEASURE_URL'],
                'PROVIDER': config.METADATA_DEFAULTS['PROVIDER'],
                'SOURCE': config.METADATA_DEFAULTS['SOURCE'],
                'SOURCE_DESCRIPTION': config.METADATA_DEFAULTS['SOURCE_DESCRIPTION'],
                'COUNTRY': config.METADATA_DEFAULTS['COUNTRY'],
                'DATASET': config.METADATA_DEFAULTS['DATASET']
            }

            meta_rows.append(meta_row)

        # Write metadata CSV
        try:
            with open(meta_file_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=config.METADATA_COLUMNS)

                # Write header
                writer.writeheader()

                # Write metadata rows
                for row in meta_rows:
                    writer.writerow(row)

            self.logger.info(f"Metadata file created: {meta_file_path}")
            self.logger.info(f"Metadata records: {len(meta_rows)}")

            return meta_file_path

        except Exception as e:
            self.logger.error(f"Error creating metadata file: {e}", exc_info=True)
            return None

    def generate_code(self, issue_name):
        """
        Generate a code from issue name for metadata.
        Example: "2-Year JGB" -> "JGBH_BOJ_2Y_JGB"
        """

        # Remove spaces, hyphens, convert to uppercase
        code = issue_name.upper().replace(' ', '_').replace('-', '_')

        # Add prefix
        code = f"JGBH_BOJ_{code}"

        return code

    def copy_to_latest(self, file_paths):
        """
        Copy generated files to the 'latest' folder.
        file_paths: dict with 'data' and optionally 'meta' keys
        """

        self.logger.info("Copying files to 'latest' folder...")

        os.makedirs(config.LATEST_OUTPUT_DIR, exist_ok=True)

        copied_files = {}

        for file_type, source_path in file_paths.items():
            if source_path and os.path.exists(source_path):
                filename = os.path.basename(source_path)

                # Replace timestamp with 'latest' in filename
                latest_filename = filename.replace(config.RUN_TIMESTAMP, 'latest')
                dest_path = os.path.join(config.LATEST_OUTPUT_DIR, latest_filename)

                try:
                    shutil.copy2(source_path, dest_path)
                    self.logger.info(f"Copied {file_type}: {dest_path}")
                    copied_files[file_type] = dest_path
                except Exception as e:
                    self.logger.error(f"Error copying {file_type} file: {e}")

        return copied_files

    def generate_files(self, parsed_data_list):
        """
        Main method to generate all output files.
        Returns dict with file paths.
        """

        print(f"\n{'='*60}")
        print("Generating output files...")
        print(f"{'='*60}\n")

        # Create data file
        print("[1/3] Creating data CSV file...")
        data_file = self.create_data_file(parsed_data_list)

        if not data_file:
            self.logger.error("Failed to create data file")
            return None

        print(f"  [OK] {os.path.basename(data_file)}\n")

        # Create metadata file
        print("[2/3] Creating metadata CSV file...")
        meta_file = self.create_meta_file(parsed_data_list)

        if meta_file:
            print(f"  [OK] {os.path.basename(meta_file)}\n")
        else:
            print(f"  [SKIPPED] Metadata file\n")

        # Copy to latest folder
        print("[3/3] Copying to 'latest' folder...")
        file_paths = {
            'data': data_file,
            'meta': meta_file
        }

        copied_files = self.copy_to_latest(file_paths)

        if copied_files:
            print(f"  [OK] Copied {len(copied_files)} file(s)\n")

        print(f"{'='*60}")
        print("File generation complete")
        print(f"{'='*60}\n")

        return {
            'data_file': data_file,
            'meta_file': meta_file,
            'latest_data_file': copied_files.get('data'),
            'latest_meta_file': copied_files.get('meta'),
            'output_dir': config.OUTPUT_DIR,
            'latest_dir': config.LATEST_OUTPUT_DIR
        }


def main():
    """Test the file generator"""
    # Mock parsed data
    mock_data = [
        {
            'file_path': 'test.xlsx',
            'data': [
                {'Issue': '2-Year JGB', 'Issue Number': 457, 'Amount Outstanding': 16190},
                {'Issue': '2-Year JGB', 'Issue Number': 458, 'Amount Outstanding': 10858},
                {'Issue': '5-Year JGB', 'Issue Number': 147, 'Amount Outstanding': 61427},
            ]
        }
    ]

    generator = BOJFileGenerator()
    result = generator.generate_files(mock_data)

    if result:
        print("\nGenerated files:")
        print(f"  Data: {result['data_file']}")
        if result['meta_file']:
            print(f"  Meta: {result['meta_file']}")


if __name__ == '__main__':
    main()
