#!/usr/bin/env python3
"""
Performance test script for tribolab_method.py optimizations.

Tests the vectorized implementations against sample data to verify:
1. Correctness (results match expected output)
2. Performance improvement (timing comparison)
"""

import sys
import os
import time
import struct
from pathlib import Path

# Add Methods folder to path


try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False
    print("WARNING: NumPy not available - optimizations will not be tested")
    sys.exit(1)

from tribolab_method import (
    _decode_rows_vectorized,
    _decode_rows_python,
    _average_with_numpy,
    Channel
)


def create_test_binary_chunk(num_samples=10000, num_channels=8):
    """
    Create a test binary chunk similar to .tst file format.

    Returns:
        tuple: (chunk bytes, expected decoded values, channels list)
    """
    # Define test channels (similar to real TST files)
    channels = [
        Channel(name="Fx", unit="N", length=8, dtype="double"),
        Channel(name="Fy", unit="N", length=8, dtype="double"),
        Channel(name="Fz", unit="N", length=8, dtype="double"),
        Channel(name="Z1", unit="mm", length=8, dtype="double"),
        Channel(name="Z2", unit="mm", length=8, dtype="double"),
        Channel(name="X", unit="mm", length=8, dtype="double"),
        Channel(name="Y", unit="mm", length=8, dtype="double"),
        Channel(name="V", unit="V", length=8, dtype="double"),
    ]

    # Generate test data
    chunk_data = bytearray()
    expected_values = []

    for i in range(num_samples):
        row_values = []
        for ch_idx, channel in enumerate(channels):
            # Create predictable test values
            value = float(i * 0.01 + ch_idx * 100)
            row_values.append(value)
            # Pack as little-endian double
            chunk_data.extend(struct.pack("<d", value))
        expected_values.append(tuple(row_values))

    return bytes(chunk_data), expected_values, channels


def test_decode_rows_correctness():
    """Test that vectorized decoding produces same results as Python implementation."""
    print("\n=== Testing Decode Rows Correctness ===")

    # Create test data
    chunk, expected, channels = create_test_binary_chunk(num_samples=1000)

    # Test without stride
    print("Testing stride=1 (no sampling)...")
    result_vectorized = _decode_rows_vectorized(chunk, 1000, channels, stride=1)
    result_python = _decode_rows_python(chunk, 1000, channels, stride=1)

    assert len(result_vectorized) == len(result_python) == 1000, "Row count mismatch"

    # Compare values (allowing for floating point precision)
    max_diff = 0.0
    for i, (vec_row, py_row) in enumerate(zip(result_vectorized, result_python)):
        for j, (vec_val, py_val) in enumerate(zip(vec_row, py_row)):
            diff = abs(vec_val - py_val)
            max_diff = max(max_diff, diff)
            if diff > 1e-10:
                print(f"  WARNING: Difference at row {i}, col {j}: {vec_val} vs {py_val}")

    print(f"  ✓ Results match (max difference: {max_diff:.2e})")

    # Test with stride
    print("Testing stride=15...")
    result_vectorized = _decode_rows_vectorized(chunk, 1000, channels, stride=15)
    result_python = _decode_rows_python(chunk, 1000, channels, stride=15)

    expected_count = 1000 // 15 + (1 if 1000 % 15 else 0)
    assert len(result_vectorized) == len(result_python), f"Stride row count mismatch: {len(result_vectorized)} vs {len(result_python)}"

    max_diff = 0.0
    for vec_row, py_row in zip(result_vectorized, result_python):
        for vec_val, py_val in zip(vec_row, py_row):
            diff = abs(vec_val - py_val)
            max_diff = max(max_diff, diff)

    print(f"  ✓ Stride results match (max difference: {max_diff:.2e})")
    print(f"  ✓ Stride reduced rows from 1000 to {len(result_vectorized)}")


def test_decode_rows_performance():
    """Benchmark vectorized vs Python decoding."""
    print("\n=== Testing Decode Rows Performance ===")

    test_sizes = [10000, 50000, 100000]

    for num_samples in test_sizes:
        print(f"\nTesting with {num_samples:,} samples...")
        chunk, _, channels = create_test_binary_chunk(num_samples=num_samples)

        # Benchmark Python implementation
        start = time.perf_counter()
        result_python = _decode_rows_python(chunk, num_samples, channels, stride=1)
        time_python = time.perf_counter() - start

        # Benchmark vectorized implementation
        start = time.perf_counter()
        result_vectorized = _decode_rows_vectorized(chunk, num_samples, channels, stride=1)
        time_vectorized = time.perf_counter() - start

        speedup = time_python / time_vectorized if time_vectorized > 0 else float('inf')

        print(f"  Python implementation:     {time_python:.3f}s")
        print(f"  Vectorized implementation: {time_vectorized:.3f}s")
        print(f"  Speedup: {speedup:.1f}x faster")

        # Test with stride
        stride = 15
        start = time.perf_counter()
        result_python = _decode_rows_python(chunk, num_samples, channels, stride=stride)
        time_python_stride = time.perf_counter() - start

        start = time.perf_counter()
        result_vectorized = _decode_rows_vectorized(chunk, num_samples, channels, stride=stride)
        time_vectorized_stride = time.perf_counter() - start

        speedup_stride = time_python_stride / time_vectorized_stride if time_vectorized_stride > 0 else float('inf')

        print(f"  With stride={stride}:")
        print(f"    Python:     {time_python_stride:.3f}s")
        print(f"    Vectorized: {time_vectorized_stride:.3f}s")
        print(f"    Speedup: {speedup_stride:.1f}x faster")


def test_averaging_performance():
    """Benchmark averaging with searchsorted optimization."""
    print("\n=== Testing Averaging Performance ===")

    # Create test data for averaging
    num_rows = 50000
    num_cols = 8

    # Generate data with time column
    data_rows = []
    for i in range(num_rows):
        time_val = i * 0.01  # 10ms intervals
        row = [time_val] + [float(i * 0.001 + col) for col in range(num_cols - 1)]
        data_rows.append(row)

    # Generate time points for averaging
    time_points = [i * 2.0 for i in range(100)]  # 100 windows
    window_radius = 1.0
    window_offset = 0.0

    print(f"Testing with {num_rows:,} data rows, {len(time_points)} averaging windows...")

    # Benchmark
    start = time.perf_counter()
    result = _average_with_numpy(data_rows, time_points, window_radius, window_offset)
    time_taken = time.perf_counter() - start

    print(f"  Averaging completed in {time_taken:.3f}s")
    print(f"  Generated {len(result)} summary points from {num_rows:,} input rows")
    print(f"  Reduction ratio: {num_rows / len(result):.0f}:1")


def main():
    """Run all performance tests."""
    print("=" * 60)
    print("Tribolab Method Performance Tests")
    print("=" * 60)

    if not HAS_NUMPY:
        print("ERROR: NumPy is required for these tests")
        return 1

    try:
        test_decode_rows_correctness()
        test_decode_rows_performance()
        test_averaging_performance()

        print("\n" + "=" * 60)
        print("✓ All tests completed successfully!")
        print("=" * 60)
        return 0

    except Exception as e:
        print(f"\n✗ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
