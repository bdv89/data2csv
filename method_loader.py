"""
method_loader.py

Dynamic loader for method modules from the Methods/ folder.
Scans for Python files implementing MethodProtocol.
"""

import os
import sys
import importlib.util
from typing import Dict, Type, List

from method_protocol import MethodProtocol


class MethodLoader:
    """
    Scans and loads method classes from the Methods/ folder.
    """

    def __init__(self, methods_folder: str = None):
        """
        Initialize the method loader.

        Args:
            methods_folder: Path to Methods/ folder (defaults to ./Methods)
        """
        if methods_folder is None:
            script_dir = os.path.dirname(os.path.abspath(__file__))
            methods_folder = os.path.join(script_dir, "Methods")

        self.methods_folder = methods_folder
        self.loaded_methods: Dict[str, Type[MethodProtocol]] = {}
        self.load_errors: List[str] = []

    def scan_methods(self) -> Dict[str, Type[MethodProtocol]]:
        """
        Scan Methods/ folder and load all valid method classes.

        Returns:
            Dictionary mapping method display names to method classes

        Side effects:
            Populates self.load_errors with any import/validation errors
        """
        self.loaded_methods.clear()
        self.load_errors.clear()

        if not os.path.isdir(self.methods_folder):
            self.load_errors.append(f"Methods folder not found: {self.methods_folder}")
            return {}

        # Scan for .py files
        for filename in os.listdir(self.methods_folder):
            if not filename.endswith('.py') or filename.startswith('_'):
                continue  # Skip non-Python files and private modules

            filepath = os.path.join(self.methods_folder, filename)
            module_name = filename[:-3]  # Strip .py

            try:
                # Import the module dynamically
                method_class = self._load_method_from_file(filepath, module_name)
                if method_class:
                    # Instantiate to get display name
                    instance = method_class()
                    display_name = instance.get_name()
                    self.loaded_methods[display_name] = method_class

            except Exception as e:
                error_msg = f"{filename}: {type(e).__name__} - {str(e)}"
                self.load_errors.append(error_msg)

        return self.loaded_methods

    def _load_method_from_file(
        self,
        filepath: str,
        module_name: str
    ) -> Type[MethodProtocol] | None:
        """
        Load a method class from a Python file.

        Args:
            filepath: Full path to .py file
            module_name: Name to use for the module

        Returns:
            Method class if found and valid, None otherwise

        Raises:
            Various exceptions if import or validation fails
        """
        # Import module
        spec = importlib.util.spec_from_file_location(module_name, filepath)
        if spec is None or spec.loader is None:
            raise ImportError(f"Cannot load module spec from {filepath}")

        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)

        # Find MethodProtocol subclass in module
        for attr_name in dir(module):
            attr = getattr(module, attr_name)

            # Check if it's a class
            if not isinstance(attr, type):
                continue

            # Only classes defined in this file — an imported base class must
            # not be mistaken for the method itself.
            if getattr(attr, "__module__", None) != module_name:
                continue

            # Check if it's a MethodProtocol subclass (but not MethodProtocol itself)
            if issubclass(attr, MethodProtocol) and attr is not MethodProtocol:
                # Validate that it implements all abstract methods
                self._validate_method_class(attr)
                return attr

        # No valid class found
        raise ValueError("No MethodProtocol subclass found in module")

    def _validate_method_class(self, method_class: Type[MethodProtocol]) -> None:
        """
        Validate that a method class properly implements MethodProtocol.

        Args:
            method_class: Class to validate

        Raises:
            TypeError: If class has unimplemented abstract methods
            ValueError: If class methods return invalid data
        """
        # Check for abstract methods
        abstract_methods = getattr(method_class, '__abstractmethods__', set())
        if abstract_methods:
            raise TypeError(
                f"Class has unimplemented abstract methods: {abstract_methods}"
            )

        # Basic runtime validation (instantiate and call methods)
        try:
            instance = method_class()

            # Validate get_name()
            name = instance.get_name()
            if not isinstance(name, str) or not name.strip():
                raise ValueError("get_name() must return non-empty string")

            # Validate get_processes()
            processes = instance.get_processes()
            if not isinstance(processes, list) or len(processes) == 0:
                raise ValueError("get_processes() must return non-empty list")

        except Exception as e:
            raise ValueError(f"Method validation failed: {e}")

    def get_method_instance(self, display_name: str) -> MethodProtocol | None:
        """
        Get an instance of a loaded method by display name.

        Args:
            display_name: Display name returned by get_name()

        Returns:
            New instance of the method, or None if not found
        """
        method_class = self.loaded_methods.get(display_name)
        if method_class:
            return method_class()
        return None
