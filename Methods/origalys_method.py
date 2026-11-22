"""
origalys_method.py

Origalys electrochemical data processor.
Processes .CRV files from Origalys instruments for OCP, IR, CA, and CV measurements.
"""

import os

from method_protocol import MethodProtocol, ProcessInfo, ProcessResult, ProcessCallbacks
from typing import List, Dict, Optional
import pandas as pd
import re
import chardet


class OrigalysMethod(MethodProtocol):
    """
    Origalys electrochemical data processor.

    Processes .CRV files for:
    - OCP: Open Circuit Potential
    - IR: Internal Resistance
    - CA: Chrono Amperometry
    - CV: Cyclic Voltammetry (splits forward/backward sweeps)
    """

    # Column name mappings based on file type
    COLUMN_NAME_MAP = {
        '1.CRV': ['Open Circuit Potential', ['Times', 'OCP (V)', 'OCV (V)']],
        '11.CRV': ['Open Circuit Potential', ['Times', 'OCP (V)', 'OCV (V)']],  # Alternative OCP format
        '2.CRV': ['Internal Resistance', ['Times', 'RI (Ohm)']],
        '22.CRV': ['Internal Resistance', ['Times', 'RI (Ohm)']],  # Alternative IR format
        '4.CRV': ['Chrono Amperometry', ['Times (s)', 'Current (A)', 'Potential vs Ref (V)', 'Unknown', 'Potential vs Aux (V)']],
        '41.CRV': ['Open Circuit Potential', ['Times', 'OCP (V)', 'OCV (V)']],  # Alternative OCP format
        '5.CRV': ['Pot. CV 4 limits', ['Potential vs Ref (V)', 'Current (A)', 'Unknown 1', 'Unknown 2', 'Cycle', 'Potential vs Aux (V)']],
        '52.CRV': ['Internal Resistance', ['Times', 'RI (Ohm)']],  # Alternative IR format
    }

    def get_name(self) -> str:
        """Return method name for GUI display."""
        return "Origalys Electrochemical"

    def get_processes(self) -> List[ProcessInfo]:
        """Return list of available processes."""
        return [
            ProcessInfo(
                name="OCP",
                description="Open Circuit Potential - extracts OCP and OCV time-series data",
                file_extensions=[".CRV"]
            ),
            ProcessInfo(
                name="Internal Resistance",
                description="Internal Resistance - extracts resistance measurements over time",
                file_extensions=[".CRV"]
            ),
            ProcessInfo(
                name="Chrono Amperometry",
                description="Chrono-amperometric analysis - current and potential vs time",
                file_extensions=[".CRV"]
            ),
            ProcessInfo(
                name="Cyclic Voltammetry",
                description="Cyclic voltammetry - splits forward/backward sweeps into separate datasets",
                file_extensions=[".CRV"]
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
        Process all .CRV files in the input folder.

        Files are filtered by filename pattern (_XX1.CRV, _XX2.CRV, etc.)
        and processed according to their type.

        Args:
            input_folder: Path to folder containing .CRV files
            selected_processes: List of process names to apply
            callbacks: Optional callbacks for progress reporting
            params: Optional parameters (not used by this method)

        Returns:
            Dictionary mapping process names to lists of ProcessResult objects
        """
        # Validate inputs
        if not os.path.isdir(input_folder):
            raise FileNotFoundError(f"Input folder does not exist: {input_folder}")

        valid_processes = [p.name for p in self.get_processes()]
        for process in selected_processes:
            if process not in valid_processes:
                raise ValueError(f"Unknown process: {process}")

        # Initialize results
        results = {process: [] for process in selected_processes}

        # Scan folder for .CRV files
        crv_files = [f for f in os.listdir(input_folder) if f.upper().endswith('.CRV')]

        total_files = len(crv_files)
        processed = 0

        for filename in crv_files:
            # Detect measurement type from filename
            meas_type = self._detect_measurement_type(filename)

            # Skip if not in selected processes
            if meas_type not in selected_processes:
                continue

            filepath = os.path.join(input_folder, filename)

            # Callback: file start
            if callbacks and callbacks.on_file_start:
                callbacks.on_file_start(filename)

            # Process file
            try:
                measurement_type, df = self._parse_crv_file(input_folder, filename)

                # Route to appropriate processor
                if meas_type == "OCP":
                    output_path = self._process_ocp(df, input_folder, filename)
                elif meas_type == "Internal Resistance":
                    output_path = self._process_ir(df, input_folder, filename)
                elif meas_type == "Chrono Amperometry":
                    output_path = self._process_ca(df, input_folder, filename)
                elif meas_type == "Cyclic Voltammetry":
                    output_path = self._process_cv(df, input_folder, filename)
                else:
                    raise ValueError(f"Unknown measurement type: {meas_type}")

                result = ProcessResult(
                    input_file=filepath,
                    success=True,
                    output_file=output_path
                )

            except Exception as e:
                result = ProcessResult(
                    input_file=filepath,
                    success=False,
                    error_message=str(e)
                )

            results[meas_type].append(result)
            processed += 1

            # Callback: file complete
            if callbacks and callbacks.on_file_complete:
                callbacks.on_file_complete(result)

            # Callback: progress
            if callbacks and callbacks.on_progress:
                callbacks.on_progress(processed, total_files)

        return results

    def _detect_measurement_type(self, filename: str) -> str:
        """
        Detect measurement type from filename pattern _XXY.CRV or _XXYY.CRV
        where last digit Y = 1 (OCP), 2 (IR), 4 (CA), 5 (CV)
        Examples: _011.CRV, _041.CRV, _001.CRV, _035.CRV
        """
        match = re.search(r'_(\d{2,3})\.CRV$', filename, re.IGNORECASE)
        if match:
            digits = match.group(1)
            last_digit = digits[-1]  # Extract last digit only
            type_map = {
                '1': 'OCP',
                '2': 'Internal Resistance',
                '4': 'Chrono Amperometry',
                '5': 'Cyclic Voltammetry'
            }
            return type_map.get(last_digit, 'Unknown')
        return 'Unknown'

    def _parse_crv_file(self, folder_path: str, filename: str) -> tuple:
        """
        Parse .CRV file and assign column names based on file type.

        Returns:
            (measurement_type_str, dataframe)
        """
        filepath = os.path.join(folder_path, filename)

        # Detect encoding
        with open(filepath, 'rb') as f:
            result = chardet.detect(f.read())

        if not result or not result['encoding']:
            raise ValueError(f"Could not detect encoding for {filename}")

        # Read CSV with detected encoding
        data = pd.read_csv(filepath, encoding=result['encoding'], on_bad_lines='skip')

        # Skip first 8 header rows
        data_df = data[8:]
        data_column = data.columns.values[0]
        df_crv = data_df[data_column].str.split('\t', expand=True)

        # Convert to float
        df = df_crv.astype(float)

        # Assign column names based on file type
        # Extract last 2-3 digits before .CRV extension
        match = re.search(r'_(\d{2,3})\.CRV$', filename, re.IGNORECASE)
        if match:
            suffix = match.group(1) + '.CRV'
            # Try exact match first
            if suffix in self.COLUMN_NAME_MAP:
                meas_type, columns = self.COLUMN_NAME_MAP[suffix]
                if len(columns) == df.shape[1]:
                    df.columns = columns
                    return (meas_type, df)
                else:
                    # Column count mismatch - assign as many as possible
                    df.columns = columns[:df.shape[1]]
                    return (meas_type, df)

        # Fallback: try old pattern matching (for backwards compatibility)
        for key, (meas_type, columns) in self.COLUMN_NAME_MAP.items():
            if filename.upper().endswith(key):
                if len(columns) == df.shape[1]:
                    df.columns = columns
                    return (meas_type, df)
                else:
                    # Column count mismatch - assign as many as possible
                    df.columns = columns[:df.shape[1]]
                    return (meas_type, df)

        raise ValueError(f"No column mapping found for file: {filename}")

    def _process_ocp(self, df: pd.DataFrame, folder_path: str, filename: str) -> str:
        """Process OCP file and export to CSV."""
        output_dir = os.path.join(folder_path, "OCP")
        os.makedirs(output_dir, exist_ok=True)

        output_filename = os.path.splitext(filename)[0] + "_OCP.csv"
        output_path = os.path.join(output_dir, output_filename)

        # Export raw data in European CSV format
        df.to_csv(output_path, sep=';', index=False, encoding='utf-8')

        return output_path

    def _process_ir(self, df: pd.DataFrame, folder_path: str, filename: str) -> str:
        """Process Internal Resistance file and export to CSV."""
        output_dir = os.path.join(folder_path, "IR")
        os.makedirs(output_dir, exist_ok=True)

        output_filename = os.path.splitext(filename)[0] + "_IR.csv"
        output_path = os.path.join(output_dir, output_filename)

        # Export raw data
        df.to_csv(output_path, sep=';', index=False, encoding='utf-8')

        return output_path

    def _process_ca(self, df: pd.DataFrame, folder_path: str, filename: str) -> str:
        """Process Chrono Amperometry file and export to CSV."""
        output_dir = os.path.join(folder_path, "CA")
        os.makedirs(output_dir, exist_ok=True)

        output_filename = os.path.splitext(filename)[0] + "_CA.csv"
        output_path = os.path.join(output_dir, output_filename)

        # Export raw data
        df.to_csv(output_path, sep=';', index=False, encoding='utf-8')

        return output_path

    def _process_cv(self, df: pd.DataFrame, folder_path: str, filename: str) -> str:
        """
        Process Cyclic Voltammetry file.
        Splits into 4 datasets: aller_1, retour_1, aller_2, retour_2
        """
        output_dir = os.path.join(folder_path, "CV")
        os.makedirs(output_dir, exist_ok=True)

        # Split CV data into cycles
        try:
            cycles = self._split_cv_cycles(df)

            # Export each cycle as separate CSV
            base_filename = os.path.splitext(filename)[0]
            cycle_names = ['aller_1', 'retour_1', 'aller_2', 'retour_2']

            output_files = []
            for cycle_df, cycle_name in zip(cycles, cycle_names):
                if not cycle_df.empty:
                    output_filename = f"{base_filename}_{cycle_name}_CV.csv"
                    output_path = os.path.join(output_dir, output_filename)
                    cycle_df.to_csv(output_path, sep=';', index=False, encoding='utf-8')
                    output_files.append(output_path)

            # Return first output file (or directory if multiple)
            return output_files[0] if output_files else output_dir

        except Exception as e:
            # If splitting fails, export raw data
            output_filename = os.path.splitext(filename)[0] + "_CV.csv"
            output_path = os.path.join(output_dir, output_filename)
            df.to_csv(output_path, sep=';', index=False, encoding='utf-8')
            return output_path

    def _split_cv_cycles(self, cv_data: pd.DataFrame) -> List[pd.DataFrame]:
        """
        Split CV data into forward/backward sweeps.

        Returns:
            [aller_1, retour_1, aller_2, retour_2]
        """
        aller_1_split_value = None
        aller_2_split_value = None

        # Find split values for aller and retour
        try:
            aller_1_split_value = cv_data[
                (cv_data['Potential vs Ref (V)'] == cv_data[cv_data['Cycle'] == 1]['Potential vs Ref (V)'].max()) &
                (cv_data['Cycle'] == 1)
            ].index.values[0]
        except IndexError:
            pass

        try:
            aller_2_split_value = cv_data[
                (cv_data['Potential vs Ref (V)'] == cv_data[cv_data['Cycle'] == 2]['Potential vs Ref (V)'].max()) &
                (cv_data['Cycle'] == 2)
            ].index.values[0]
        except IndexError:
            pass

        # Select data for each cycle
        if aller_1_split_value is not None:
            aller_1 = cv_data[cv_data.index <= aller_1_split_value][['Potential vs Ref (V)', 'Current (A)', 'Potential vs Aux (V)']]
            retour_1 = cv_data[(cv_data.index > aller_1_split_value) & (cv_data['Cycle'] == 1)][['Potential vs Ref (V)', 'Current (A)', 'Potential vs Aux (V)']]
        else:
            aller_1 = pd.DataFrame(columns=['Potential vs Ref (V)', 'Current (A)', 'Potential vs Aux (V)'])
            retour_1 = pd.DataFrame(columns=['Potential vs Ref (V)', 'Current (A)', 'Potential vs Aux (V)'])

        if aller_2_split_value is not None:
            aller_2 = cv_data[(cv_data.index <= aller_2_split_value) & (cv_data['Cycle'] == 2)][['Potential vs Ref (V)', 'Current (A)', 'Potential vs Aux (V)']]
            retour_2 = cv_data[cv_data.index > aller_2_split_value][['Potential vs Ref (V)', 'Current (A)', 'Potential vs Aux (V)']]
        else:
            aller_2 = pd.DataFrame(columns=['Potential vs Ref (V)', 'Current (A)', 'Potential vs Aux (V)'])
            retour_2 = pd.DataFrame(columns=['Potential vs Ref (V)', 'Current (A)', 'Potential vs Aux (V)'])

        return [aller_1, retour_1, aller_2, retour_2]
