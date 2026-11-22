"""
method_protocol.py

Abstract protocol interface for data processing methods.
All methods in Methods/ folder must implement this protocol.
"""

import os
from abc import ABC, abstractmethod
from typing import List, Dict, Optional, Callable
from dataclasses import dataclass


@dataclass
class ProcessInfo:
    """Information about a single process within a method."""
    name: str  # Process identifier (e.g., "CV", "OCV")
    description: str  # Human-readable description
    file_extensions: List[str]  # Expected input file extensions (e.g., [".mpt"])


@dataclass
class ProcessResult:
    """Result of processing a single file."""
    input_file: str
    success: bool
    output_file: Optional[str] = None
    error_message: Optional[str] = None


class ProcessCallbacks:
    """Callbacks for progress reporting during folder processing."""

    def __init__(self):
        self.on_file_start: Optional[Callable[[str], None]] = None
        self.on_file_complete: Optional[Callable[[ProcessResult], None]] = None
        self.on_progress: Optional[Callable[[int, int], None]] = None
        self.on_log: Optional[Callable[[str], None]] = None


class MethodProtocol(ABC):
    """
    Abstract base class for all data processing methods.

    Methods must inherit from this class and implement all abstract methods.
    """

    def get_parameters_schema(self) -> Optional[Dict]:
        """Return JSON-serializable parameter schema for web forms. Override if method needs params."""
        return None

    @abstractmethod
    def get_name(self) -> str:
        """
        Return the display name of this method.

        Returns:
            Human-readable method name (e.g., "Biologic MPT Extractor")
        """
        pass

    @abstractmethod
    def get_processes(self) -> List[ProcessInfo]:
        """
        Return list of available processes in this method.

        Returns:
            List of ProcessInfo objects describing each process
        """
        pass

    def process_file(
        self,
        filepath: str,
        process: str,
        params: Optional[Dict] = None
    ) -> Optional[str]:
        """
        Process one file for one process. This is the only method most methods
        need to write — process_folder() below does the rest.

        Args:
            filepath: Full path to the input file
            process: Name of the process to apply (one of get_processes())
            params: Optional user parameters (see get_parameters_schema())

        Returns:
            Path to the output file, or None to skip this file silently
            (e.g. the file turns out not to match this process after all).

        Raises:
            Any exception — it is caught and reported as a failed ProcessResult.
        """
        raise NotImplementedError(
            "Implement process_file(), or override process_folder() if you need "
            "control over the whole folder."
        )

    def process_folder(
        self,
        input_folder: str,
        selected_processes: List[str],
        callbacks: Optional[ProcessCallbacks] = None,
        params: Optional[Dict] = None
    ) -> Dict[str, List[ProcessResult]]:
        """
        Process all applicable files in the input folder.

        The default implementation pairs each selected process with the files
        whose extension it declares in ProcessInfo.file_extensions, calls
        process_file() on each pair, and reports progress. Override it only when
        a method needs to see the folder as a whole (see tribolab_method.py).

        Args:
            input_folder: Path to folder containing input files
            selected_processes: List of process names to apply (subset of get_processes())
            callbacks: Optional callbacks for progress reporting
            params: Optional user parameters (see get_parameters_schema())

        Returns:
            Dictionary mapping process names to lists of ProcessResult objects

        Raises:
            FileNotFoundError: If input_folder does not exist
            ValueError: If selected_processes contains unknown process names
        """
        if not os.path.isdir(input_folder):
            raise FileNotFoundError(f"Input folder does not exist: {input_folder}")

        by_name = {p.name: p for p in self.get_processes()}
        unknown = set(selected_processes) - set(by_name)
        if unknown:
            raise ValueError(f"Unknown processes: {unknown}")

        def log(message: str):
            if callbacks and callbacks.on_log:
                callbacks.on_log(message)

        # Pair every selected process with the files it declares an extension for.
        filenames = sorted(os.listdir(input_folder))
        work: List[tuple] = []
        for process in selected_processes:
            extensions = {e.lower() for e in by_name[process].file_extensions}
            for filename in filenames:
                filepath = os.path.join(input_folder, filename)
                if not os.path.isfile(filepath):
                    continue
                if os.path.splitext(filename)[1].lower() in extensions:
                    work.append((process, filepath))

        log(f"Found {len(work)} file(s) to process in {input_folder}")
        results: Dict[str, List[ProcessResult]] = {p: [] for p in selected_processes}

        for index, (process, filepath) in enumerate(work, start=1):
            filename = os.path.basename(filepath)
            if callbacks and callbacks.on_file_start:
                callbacks.on_file_start(filename)

            try:
                output_file = self.process_file(filepath, process, params)
            except Exception as e:
                result = ProcessResult(
                    input_file=filepath, success=False, error_message=str(e)
                )
                log(f"✗ {filename} ({process}): {e}")
            else:
                # None means "not for me" — not a failure, so it stays out of
                # the results the user is shown.
                if output_file is None:
                    log(f"Skipped ({process}): {filename}")
                    if callbacks and callbacks.on_progress:
                        callbacks.on_progress(index, len(work))
                    continue
                result = ProcessResult(
                    input_file=filepath, success=True, output_file=output_file
                )
                log(f"✓ {filename} → {os.path.basename(output_file)}")

            results[process].append(result)
            if callbacks and callbacks.on_file_complete:
                callbacks.on_file_complete(result)
            if callbacks and callbacks.on_progress:
                callbacks.on_progress(index, len(work))

        return results
