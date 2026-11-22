"""
biologic_method.py

Biologic MPT extractor refactored as MethodProtocol implementation.
Extracts CV and OCV data from Biologic EC-Lab .mpt files.
"""

import csv
import os
from typing import List, Dict, Optional

from method_protocol import MethodProtocol, ProcessInfo, ProcessResult, ProcessCallbacks


class BiologicMethod(MethodProtocol):
    """
    Biologic MPT file extractor.

    Processes .mpt files from Biologic EC-Lab software and extracts
    CV (Cyclic Voltammetry) and OCV (Open Circuit Voltage) data to CSV.
    """

    # Hard-coded column definitions for each process
    COLUMNS = {
        "OCV": ["mode", "error", "time/s", "Ewe/V"],
        "CV": ["mode", "ox/red", "error", "control changes", "counter inc.",
               "time/s", "control/V", "Ewe/V", "<I>/mA", "cycle number", "(Q-Qo)/C", "P/W"]
    }

    def __init__(self):
        """Initialize the Biologic method."""
        self.input_encoding = 'latin-1'  # EC-Lab standard
        self.output_encoding = 'utf-8'
        self.output_delimiter = ';'
        self.use_european_decimal = True  # Comma instead of dot

    def get_name(self) -> str:
        """Return the display name of this method."""
        return "Biologic .mpt"

    def get_processes(self) -> List[ProcessInfo]:
        """Return list of available processes."""
        return [
            ProcessInfo(
                name="OCV",
                description="Open Circuit Voltage - extracts 4 columns (mode, error, time/s, Ewe/V)",
                file_extensions=[".mpt"]
            ),
            ProcessInfo(
                name="CV",
                description="Cyclic Voltammetry - extracts 12 columns including current, potential, charge",
                file_extensions=[".mpt"]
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
        Process all .mpt files in the input folder.

        Args:
            input_folder: Path to folder containing .mpt files
            selected_processes: List of process names ("CV", "OCV")
            callbacks: Optional callbacks for progress reporting
            params: Unused — this method takes no parameters

        Returns:
            Dictionary mapping process names to lists of ProcessResult objects

        Raises:
            FileNotFoundError: If input_folder does not exist
            ValueError: If selected_processes contains unknown process names
        """
        # Validate input folder
        if not os.path.isdir(input_folder):
            raise FileNotFoundError(f"Input folder does not exist: {input_folder}")

        # Validate process names
        valid_processes = {p.name for p in self.get_processes()}
        invalid = set(selected_processes) - valid_processes
        if invalid:
            raise ValueError(f"Unknown processes: {invalid}")

        # Scan for .mpt files
        mpt_files = []
        for filename in os.listdir(input_folder):
            if filename.lower().endswith('.mpt'):
                filepath = os.path.join(input_folder, filename)
                mpt_files.append(filepath)

        # Log scan results
        if callbacks and callbacks.on_log:
            callbacks.on_log(f"Found {len(mpt_files)} .mpt file(s) in {input_folder}")

        # Process each file
        results = {process: [] for process in selected_processes}
        total_files = len(mpt_files)

        for idx, filepath in enumerate(mpt_files, start=1):
            filename = os.path.basename(filepath)

            # Detect mode from file content (fallback: filename)
            detected_mode = self._detect_mode(filepath)
            if detected_mode is None:
                # File doesn't match any selected process
                if callbacks and callbacks.on_log:
                    callbacks.on_log(f"Skipped (no mode detected): {filename}")
                continue

            if detected_mode not in selected_processes:
                # File matches a mode but it's not selected
                if callbacks and callbacks.on_log:
                    callbacks.on_log(f"Skipped ({detected_mode} not selected): {filename}")
                continue

            # Notify start
            if callbacks and callbacks.on_file_start:
                callbacks.on_file_start(filename)

            # Process the file
            try:
                output_path = self._process_single_file(filepath, input_folder, detected_mode)
                result = ProcessResult(
                    input_file=filepath,
                    success=True,
                    output_file=output_path
                )
                if callbacks and callbacks.on_log:
                    callbacks.on_log(f"✓ {filename} → {os.path.basename(output_path)}")
            except Exception as e:
                result = ProcessResult(
                    input_file=filepath,
                    success=False,
                    error_message=str(e)
                )
                if callbacks and callbacks.on_log:
                    callbacks.on_log(f"✗ {filename}: {str(e)}")

            results[detected_mode].append(result)

            # Notify completion
            if callbacks and callbacks.on_file_complete:
                callbacks.on_file_complete(result)

            # Report progress
            if callbacks and callbacks.on_progress:
                callbacks.on_progress(idx, total_files)

        return results

    def _detect_mode(self, filepath: str) -> Optional[str]:
        """
        Detect process mode from the file's EC-Lab technique header.

        EC-Lab writes the technique name near the top of the .mpt file, which is
        the real source of truth (the filename may not contain "CV"/"OCV" at all).
        Falls back to the filename substring heuristic if the header is unreadable.

        Args:
            filepath: Full path to the .mpt file

        Returns:
            "CV", "OCV", or None if no mode detected
        """
        # Primary: read the technique name from the file header
        try:
            with open(filepath, 'r', encoding=self.input_encoding) as f:
                for _ in range(10):
                    line = f.readline()
                    if not line:
                        break
                    if "Open Circuit Voltage" in line:
                        return "OCV"
                    if "Cyclic Voltammetry" in line:
                        return "CV"
        except Exception:
            pass  # fall through to filename heuristic

        # Fallback: guess from the filename
        upper_name = os.path.basename(filepath).upper()
        if "OCV" in upper_name:
            return "OCV"
        elif "CV" in upper_name:
            return "CV"
        return None

    def _process_single_file(self, filepath: str, output_root: str, mode: str) -> str:
        """
        Process a single .mpt file.

        Args:
            filepath: Path to input .mpt file
            output_root: Root directory for output
            mode: Process mode ("CV" or "OCV")

        Returns:
            Path to generated CSV file

        Raises:
            ValueError: If header not found or file format invalid
            IOError: If file cannot be read or written
        """
        basename = os.path.splitext(os.path.basename(filepath))[0]
        required_cols = self.COLUMNS[mode]

        # Read file
        try:
            with open(filepath, 'r', encoding=self.input_encoding) as f:
                lines = f.readlines()
        except Exception as e:
            raise IOError(f"Cannot read file: {e}")

        # Find header line
        header_idx = None
        for i, line in enumerate(lines):
            parts = line.strip().split('\t')
            if all(col in parts for col in required_cols):
                header_idx = i
                break

        if header_idx is None:
            raise ValueError("Header not found - required columns missing")

        header_parts = lines[header_idx].strip().split('\t')
        col_indices = [header_parts.index(col) for col in required_cols]

        # Extract data rows
        rows = []
        for line in lines[header_idx + 1:]:
            stripped = line.strip()
            if not stripped:
                break  # Stop at first blank
            parts = stripped.split('\t')
            if len(parts) < len(header_parts):
                break  # Stop if row too short
            row = [self._convert_value(parts[i]) for i in col_indices]
            rows.append(row)

        if not rows:
            raise ValueError("No data rows found")

        # Write CSV
        output_dir = os.path.join(output_root, mode)
        os.makedirs(output_dir, exist_ok=True)
        trimmed_name = self._trim_basename_at_mode(basename, mode)
        output_path = os.path.join(output_dir, f"{trimmed_name}.csv")

        try:
            with open(output_path, 'w', newline='', encoding=self.output_encoding) as f:
                writer = csv.writer(f, delimiter=self.output_delimiter)
                writer.writerow(required_cols)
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

    def _trim_basename_at_mode(self, basename: str, mode: str) -> str:
        """
        Trim basename right after the mode token.

        Args:
            basename: Original filename without extension
            mode: Mode string ("CV" or "OCV")

        Returns:
            Trimmed basename (e.g., "sample_01_OCV_test" → "sample_01_OCV")
        """
        upper = basename.upper()
        idx = upper.find(mode)
        if idx == -1:
            return basename
        return basename[:idx + len(mode)]
