"""
spectro_common.py

Shared spectroscopy extractor. FTIR and UV-Visible read the same text formats
and differ only in display name and output suffix, so they subclass this
instead of being two copies of the same 440 lines.
"""

import csv
import os
import re
from typing import List, Dict, Optional, Tuple

from method_protocol import MethodProtocol, ProcessInfo, ProcessResult, ProcessCallbacks

# Optional chardet for encoding detection
try:
    import chardet
    HAS_CHARDET = True
except ImportError:
    HAS_CHARDET = False


class SpectroBaseMethod(MethodProtocol):
    """
    Spectroscopy data extractor.

    Processes text-based spectroscopy files (CSV, TXT, ASC, DAT) and extracts
    wavelength + signal data to CSV. Supports various signal types:
    - Absorbance
    - Transmission
    - Intensity
    - Fluorescence
    """

    # Regex patterns for column detection
    WAVELENGTH_PATTERNS = [
        r'wave\s*length',
        r'wave\s*len',
        r'\blambda\b',
        r'\bwl\b',
        r'\bnm\b',
        r'nanometers?',
    ]

    SIGNAL_PATTERNS = {
        "Absorbance": [r'abs(?:orbance)?', r'\babs\b', r'\ba\b'],
        "Transmission": [r'trans(?:mission)?', r'%\s*t', r'\bt\b'],
        "Intensity": [r'intensity', r'signal', r'counts?', r'\bi\b'],
        "Fluorescence": [r'fluorescence', r'emission', r'\bfl\b', r'fluor'],
    }

    def __init__(self):
        """Initialize the Spectroscopy method."""
        self.output_encoding = 'utf-8'
        self.output_delimiter = ';'
        self.use_european_decimal = True  # Comma instead of dot

    # Set by subclasses.
    DISPLAY_NAME = "Spectroscopy"
    OUTPUT_SUFFIX = "spectro"

    def get_name(self) -> str:
        """Return the display name of this method."""
        return self.DISPLAY_NAME

    def get_processes(self) -> List[ProcessInfo]:
        """Return list of available processes."""
        return [
            ProcessInfo(
                name="Spectroscopy",
                description="Auto-detect and extract all signal types (Absorbance, Transmission, Intensity, Fluorescence)",
                file_extensions=[".txt", ".csv", ".asc", ".dat"]
            )
        ]

    def process_folder(
        self,
        input_folder: str,
        selected_processes: List[str],
        callbacks: Optional[ProcessCallbacks] = None,
        params: Optional[Dict] = None
    ) -> Dict[str, List[ProcessResult]]:
        """
        Process all spectroscopy files in the input folder.
        Auto-detects and extracts ALL signal types found in each file.

        Args:
            input_folder: Path to folder containing spectroscopy files
            selected_processes: Ignored (kept for compatibility, always processes all types)
            callbacks: Optional callbacks for progress reporting
            params: Optional parameters (not used by this method, kept for compatibility)

        Returns:
            Dictionary mapping "Spectroscopy" -> list of ProcessResult objects

        Raises:
            FileNotFoundError: If input_folder does not exist
        """
        # Validate input folder
        if not os.path.isdir(input_folder):
            raise FileNotFoundError(f"Input folder does not exist: {input_folder}")

        # Scan for spectroscopy files
        spectro_files = []
        valid_extensions = {'.txt', '.csv', '.asc', '.dat'}
        for filename in os.listdir(input_folder):
            ext = os.path.splitext(filename)[1].lower()
            if ext in valid_extensions:
                filepath = os.path.join(input_folder, filename)
                spectro_files.append(filepath)

        # Log scan results
        if callbacks and callbacks.on_log:
            callbacks.on_log(f"Found {len(spectro_files)} spectroscopy file(s) in {input_folder}")

        # Process each file - results stored under "Spectroscopy" key
        results = {"Spectroscopy": []}
        total_files = len(spectro_files)

        for idx, filepath in enumerate(spectro_files, start=1):
            filename = os.path.basename(filepath)

            # Detect ALL signal types from filename or file content
            detected_types = self._detect_signal_types(filepath)
            if not detected_types:
                # File doesn't contain recognizable signal types
                if callbacks and callbacks.on_log:
                    callbacks.on_log(f"Skipped (no signal type detected): {filename}")
                continue

            # Notify start
            if callbacks and callbacks.on_file_start:
                callbacks.on_file_start(filename)

            # Process the file for EACH detected signal type
            file_success = True
            file_outputs = []
            file_errors = []

            for signal_type in detected_types:
                try:
                    output_path = self._process_single_file(filepath, input_folder, signal_type)
                    file_outputs.append(output_path)
                    if callbacks and callbacks.on_log:
                        callbacks.on_log(f"  ✓ {signal_type}: {os.path.basename(output_path)}")
                except Exception as e:
                    file_success = False
                    file_errors.append(f"{signal_type}: {str(e)}")
                    if callbacks and callbacks.on_log:
                        callbacks.on_log(f"  ✗ {signal_type}: {str(e)}")

            # Create result for this file
            if file_success:
                result = ProcessResult(
                    input_file=filepath,
                    success=True,
                    output_file=", ".join(file_outputs)  # Multiple outputs
                )
            else:
                result = ProcessResult(
                    input_file=filepath,
                    success=False,
                    error_message="; ".join(file_errors)
                )

            results["Spectroscopy"].append(result)

            # Notify completion
            if callbacks and callbacks.on_file_complete:
                callbacks.on_file_complete(result)

            # Report progress
            if callbacks and callbacks.on_progress:
                callbacks.on_progress(idx, total_files)

        return results

    def _detect_encoding(self, filepath: str) -> str:
        """
        Auto-detect file encoding using chardet (if available) or fallback to UTF-8.

        Args:
            filepath: Path to file

        Returns:
            Detected encoding name (e.g., 'utf-8', 'iso-8859-1')
        """
        if not HAS_CHARDET:
            return 'utf-8'  # Fallback

        try:
            with open(filepath, 'rb') as f:
                raw_data = f.read(10000)  # Read first 10KB for detection
            detected = chardet.detect(raw_data)
            encoding = detected.get('encoding', 'utf-8')
            return encoding if encoding else 'utf-8'
        except Exception:
            return 'utf-8'  # Fallback on error

    def _detect_delimiter(self, sample_lines: List[str]) -> str:
        """
        Auto-detect delimiter from sample lines.

        Args:
            sample_lines: First few lines of the file

        Returns:
            Detected delimiter (tab, comma, semicolon, or space)
        """
        if not sample_lines:
            return '\t'  # Default to tab

        # Test first non-empty line
        test_line = None
        for line in sample_lines:
            if line.strip():
                test_line = line
                break

        if not test_line:
            return '\t'

        # Count occurrences of common delimiters
        delimiters = {
            '\t': test_line.count('\t'),
            ',': test_line.count(','),
            ';': test_line.count(';'),
            ' ': test_line.count('  ')  # Multiple spaces
        }

        # Return delimiter with highest count (must be > 0)
        max_count = 0
        detected_delim = '\t'
        for delim, count in delimiters.items():
            if count > max_count:
                max_count = count
                detected_delim = delim

        return detected_delim

    def _detect_signal_types(self, filepath: str) -> List[str]:
        """
        Detect all signal types from filename or file header.

        Args:
            filepath: Path to file

        Returns:
            List of signal type names (e.g., ["Absorbance", "Intensity"])
            Returns empty list if no signals detected
        """
        detected_types = []
        filename = os.path.basename(filepath).upper()

        # Check filename for all signal types
        for signal_type, patterns in self.SIGNAL_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, filename, re.IGNORECASE):
                    if signal_type not in detected_types:
                        detected_types.append(signal_type)
                    break

        # Also check file header (first 5 lines)
        try:
            encoding = self._detect_encoding(filepath)
            with open(filepath, 'r', encoding=encoding, errors='ignore') as f:
                header_lines = [f.readline() for _ in range(5)]

            header_text = ' '.join(header_lines).upper()

            for signal_type, patterns in self.SIGNAL_PATTERNS.items():
                if signal_type in detected_types:
                    continue  # Already detected
                for pattern in patterns:
                    if re.search(pattern, header_text, re.IGNORECASE):
                        detected_types.append(signal_type)
                        break
        except Exception:
            pass

        return detected_types

    def _find_wavelength_column(self, header_parts: List[str]) -> Optional[int]:
        """
        Find wavelength column index in header.

        Args:
            header_parts: List of column names

        Returns:
            Column index or None if not found
        """
        for i, col in enumerate(header_parts):
            col_lower = col.lower().strip()
            for pattern in self.WAVELENGTH_PATTERNS:
                if re.search(pattern, col_lower, re.IGNORECASE):
                    return i
        return None

    def _find_signal_column(self, header_parts: List[str], signal_type: str) -> Optional[int]:
        """
        Find signal column index in header.

        Args:
            header_parts: List of column names
            signal_type: Signal type (e.g., "Absorbance")

        Returns:
            Column index or None if not found
        """
        patterns = self.SIGNAL_PATTERNS.get(signal_type, [])
        for i, col in enumerate(header_parts):
            col_lower = col.lower().strip()
            for pattern in patterns:
                if re.search(pattern, col_lower, re.IGNORECASE):
                    return i
        return None

    def _process_single_file(self, filepath: str, output_root: str, signal_type: str) -> str:
        """
        Process a single spectroscopy file.

        Args:
            filepath: Path to input file
            output_root: Root directory for output
            signal_type: Signal type (e.g., "Absorbance")

        Returns:
            Path to generated CSV file

        Raises:
            ValueError: If header not found or columns not identified
            IOError: If file cannot be read or written
        """
        basename = os.path.splitext(os.path.basename(filepath))[0]

        # Detect encoding
        encoding = self._detect_encoding(filepath)

        # Read file
        try:
            with open(filepath, 'r', encoding=encoding, errors='ignore') as f:
                lines = f.readlines()
        except Exception as e:
            raise IOError(f"Cannot read file: {e}")

        if not lines:
            raise ValueError("File is empty")

        # Detect delimiter
        delimiter = self._detect_delimiter(lines[:10])

        # Find header line
        header_idx = None
        wl_col_idx = None
        signal_col_idx = None

        for i, line in enumerate(lines):
            parts = [p.strip() for p in line.strip().split(delimiter)]

            # Try to find wavelength and signal columns
            wl_idx = self._find_wavelength_column(parts)
            sig_idx = self._find_signal_column(parts, signal_type)

            if wl_idx is not None and sig_idx is not None:
                header_idx = i
                wl_col_idx = wl_idx
                signal_col_idx = sig_idx
                break

        if header_idx is None:
            raise ValueError(f"Header not found - could not identify wavelength and {signal_type} columns")

        # Extract data rows
        rows = []
        for line in lines[header_idx + 1:]:
            stripped = line.strip()
            if not stripped:
                continue  # Skip blank lines

            parts = [p.strip() for p in stripped.split(delimiter)]
            if len(parts) <= max(wl_col_idx, signal_col_idx):
                continue  # Skip if row too short

            try:
                # Extract and convert values
                wl_value = self._convert_value(parts[wl_col_idx])
                signal_value = self._convert_value(parts[signal_col_idx])
                rows.append([wl_value, signal_value])
            except (ValueError, IndexError):
                # Skip rows that can't be converted
                continue

        if not rows:
            raise ValueError("No valid data rows found")

        # Write CSV
        output_dir = os.path.join(output_root, signal_type)
        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(output_dir, f"{basename}_{self.OUTPUT_SUFFIX}.csv")

        try:
            with open(output_path, 'w', newline='', encoding=self.output_encoding) as f:
                writer = csv.writer(f, delimiter=self.output_delimiter)
                writer.writerow(["wavelength", signal_type.lower()])
                writer.writerows(rows)
        except Exception as e:
            raise IOError(f"Cannot write output file: {e}")

        return output_path

    def _convert_value(self, value: str) -> str:
        """
        Convert numeric values to European decimal format if enabled.

        Args:
            value: String value to convert

        Returns:
            Converted value (comma separator if numeric and european_decimal enabled)
        """
        if not self.use_european_decimal:
            return value

        try:
            num = float(value)
            return str(num).replace('.', ',')
        except ValueError:
            return value  # Keep non-numeric values as-is
