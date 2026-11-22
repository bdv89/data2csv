#!/usr/bin/env python3
"""
Test script for origalys_method.py fix for _011.CRV and _041.CRV files.
"""

import sys
import os

# Add Methods folder to path


from origalys_method import OrigalysMethod

def test_detection():
    """Test filename detection for new patterns."""
    method = OrigalysMethod()

    test_files = [
        ("test_011.CRV", "OCP"),
        ("test_041.CRV", "OCP"),
        ("test_022.CRV", "Internal Resistance"),
        ("test_052.CRV", "Internal Resistance"),
        ("test_001.CRV", "OCP"),
        ("test_002.CRV", "Internal Resistance"),
        ("test_035.CRV", "Cyclic Voltammetry"),
    ]

    print("Testing filename detection:")
    print("-" * 60)
    for filename, expected in test_files:
        detected = method._detect_measurement_type(filename)
        status = "✓" if detected == expected else "✗"
        print(f"{status} {filename:20s} → {detected:25s} (expected: {expected})")
    print()

def test_real_files():
    """Test processing real files from data_test folder."""
    method = OrigalysMethod()

    data_folder = os.path.join(os.path.dirname(__file__), 'Methods', 'implementer', 'data_test')

    if not os.path.exists(data_folder):
        print(f"⚠ Data folder not found: {data_folder}")
        return

    print(f"Processing files in: {data_folder}")
    print("-" * 60)

    # Process OCP files
    try:
        results = method.process_folder(
            input_folder=data_folder,
            selected_processes=["OCP"]
        )

        print("\nOCP Processing Results:")
        for result in results.get("OCP", []):
            status = "✓" if result.success else "✗"
            filename = os.path.basename(result.input_file)
            if result.success:
                print(f"{status} {filename}")
                print(f"   → {result.output_file}")
            else:
                print(f"{status} {filename}")
                print(f"   Error: {result.error_message}")

    except Exception as e:
        print(f"✗ Error processing folder: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_detection()
    print()
    test_real_files()
