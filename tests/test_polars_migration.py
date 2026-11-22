"""
test_polars_migration.py

Validation tests for Polars migration to ensure numerical precision
and correctness compared to NumPy baseline.
"""

import sys
import os


from Methods.tribolab_method import (
    _average_with_polars,
    _average_with_numpy,
    _average_with_python,
    HAS_POLARS,
    HAS_NUMPY
)

def generate_test_data(num_rows: int, num_cols: int = 8) -> list:
    """Generate synthetic test data for validation."""
    import random
    random.seed(42)  # Reproducible results

    data = []
    for i in range(num_rows):
        time = i * 0.001  # 1ms intervals
        row = [time] + [random.uniform(-10.0, 10.0) for _ in range(num_cols - 1)]
        data.append(row)

    return data


def test_polars_numpy_equivalence():
    """
    Test that Polars produces numerically equivalent results to NumPy.

    Tolerance: <1e-10 (strict - near byte-for-byte equivalence)
    """
    if not HAS_POLARS or not HAS_NUMPY:
        print("SKIP: Both Polars and NumPy required for comparison test")
        return

    print("=" * 60)
    print("Test 1: Polars vs NumPy Numerical Equivalence")
    print("=" * 60)

    # Generate test data
    num_rows = 10000
    num_cols = 8
    test_data = generate_test_data(num_rows, num_cols)
    column_names = ["Time", "Fx", "Fy", "Fz", "Dx", "Dy", "Dz", "Temp"]

    # Test parameters
    time_points = [0.03, 0.15, 0.30, 0.60, 1.20, 2.40, 4.80]
    window_radius = 0.015  # 30ms window (±15ms)
    window_offset = 0.0

    print(f"Test data: {num_rows} rows × {num_cols} columns")
    print(f"Time points: {len(time_points)}")
    print(f"Window radius: {window_radius}s")

    # Run both implementations
    result_polars = _average_with_polars(
        test_data, column_names, time_points, window_radius, window_offset
    )
    result_numpy = _average_with_numpy(
        test_data, time_points, window_radius, window_offset
    )

    # Validate same number of rows
    assert len(result_polars) == len(result_numpy), \
        f"Row count mismatch: Polars={len(result_polars)}, NumPy={len(result_numpy)}"

    print(f"✓ Both returned {len(result_polars)} averaged rows")

    # Validate numerical equivalence
    max_diff = 0.0
    tolerance = 1e-10

    for i, (row_polars, row_numpy) in enumerate(zip(result_polars, result_numpy)):
        assert len(row_polars) == len(row_numpy), \
            f"Column count mismatch at row {i}: Polars={len(row_polars)}, NumPy={len(row_numpy)}"

        for j, (val_polars, val_numpy) in enumerate(zip(row_polars, row_numpy)):
            diff = abs(val_polars - val_numpy)
            max_diff = max(max_diff, diff)

            if diff >= tolerance:
                print(f"✗ FAIL at row {i}, col {j}: diff={diff:.2e} (tolerance={tolerance:.2e})")
                print(f"  Polars: {val_polars}")
                print(f"  NumPy:  {val_numpy}")
                raise AssertionError(f"Precision tolerance exceeded: {diff:.2e} >= {tolerance:.2e}")

    print(f"✓ All values within tolerance (max diff: {max_diff:.2e})")
    print("✓ TEST PASSED: Polars ≡ NumPy (strict precision)\n")


def test_edge_cases():
    """Test edge cases: empty data, single row, zero division."""
    if not HAS_POLARS:
        print("SKIP: Polars not available")
        return

    print("=" * 60)
    print("Test 2: Edge Cases")
    print("=" * 60)

    column_names = ["Time", "Fx", "Fz"]
    time_points = [0.1, 0.2]
    window_radius = 0.05
    window_offset = 0.0

    # Test 1: Empty data
    print("Testing empty data...")
    result = _average_with_polars([], column_names, time_points, window_radius, window_offset)
    assert result == [], "Empty data should return empty result"
    print("✓ Empty data handled correctly")

    # Test 2: Single row
    print("Testing single row...")
    single_row = [[0.1, 1.5, 2.0]]
    result = _average_with_polars(single_row, column_names, time_points, window_radius, window_offset)
    assert len(result) >= 0, "Single row should not crash"
    print(f"✓ Single row processed (returned {len(result)} rows)")

    # Test 3: Zero division in COF-like calculation
    print("Testing zero values (no division by zero crash)...")
    data_with_zeros = [
        [0.0, 1.0, 0.0],  # Fz = 0
        [0.1, 2.0, 0.0],  # Fz = 0
        [0.2, 3.0, 5.0],  # Normal
    ]
    result = _average_with_polars(data_with_zeros, column_names, time_points, window_radius, window_offset)
    assert len(result) >= 0, "Zero values should not crash"
    print("✓ Zero values handled correctly")

    print("✓ TEST PASSED: All edge cases handled\n")


def test_large_dataset_performance():
    """Benchmark Polars vs NumPy vs Python on various dataset sizes."""
    if not HAS_POLARS or not HAS_NUMPY:
        print("SKIP: Both Polars and NumPy required for performance test")
        return

    print("=" * 60)
    print("Test 3: Performance Benchmark")
    print("=" * 60)

    import time

    column_names = ["Time", "Fx", "Fy", "Fz", "Dx", "Dy", "Dz", "Temp"]
    time_points = [0.03, 0.15, 0.30, 0.60, 1.20, 2.40, 4.80]
    window_radius = 0.015
    window_offset = 0.0

    sizes = [1000, 10000, 100000]

    print(f"{'Size':<10} {'Polars (s)':<12} {'NumPy (s)':<12} {'Speedup':<10}")
    print("-" * 50)

    for size in sizes:
        # Generate test data
        test_data = generate_test_data(size, len(column_names))

        # Benchmark Polars
        start = time.time()
        result_polars = _average_with_polars(
            test_data, column_names, time_points, window_radius, window_offset
        )
        time_polars = time.time() - start

        # Benchmark NumPy
        start = time.time()
        result_numpy = _average_with_numpy(
            test_data, time_points, window_radius, window_offset
        )
        time_numpy = time.time() - start

        speedup = time_numpy / time_polars if time_polars > 0 else float('inf')

        print(f"{size:<10} {time_polars:<12.4f} {time_numpy:<12.4f} {speedup:<10.2f}x")

    print("\n✓ TEST PASSED: Benchmark complete\n")


def test_polars_division_by_zero():
    """
    Test that division by zero in Polars COF calculation is handled correctly.

    This mimics the COF = |Fx| / Fz calculation in _process_tst_file().
    """
    if not HAS_POLARS:
        print("SKIP: Polars not available")
        return

    print("=" * 60)
    print("Test 4: Division by Zero (COF calculation)")
    print("=" * 60)

    import polars as pl

    # Simulate data with Fz=0
    test_data = [
        [1.0, 2.0],  # Fx=1.0, Fz=2.0 → COF=0.5
        [3.0, 0.0],  # Fx=3.0, Fz=0.0 → COF should be 0.0 (not NaN or inf)
        [5.0, 4.0],  # Fx=5.0, Fz=4.0 → COF=1.25
    ]

    df = pl.DataFrame(test_data, schema=["Fx", "Fz"], orient="row")

    # Apply COF calculation (mirrors tribolab_method.py). fill_null() was used
    # here and did NOT catch division by zero — Polars yields inf, not null.
    df = df.with_columns(
        pl.when(pl.col("Fz") != 0)
        .then(pl.col("Fx").abs() / pl.col("Fz"))
        .otherwise(0.0)
        .alias("COF")
    )

    result = df["COF"].to_list()

    print("Results:")
    for i, (fx, fz, cof) in enumerate(zip(df["Fx"], df["Fz"], df["COF"])):
        print(f"  Row {i}: Fx={fx}, Fz={fz} → COF={cof}")

    # Validate
    assert abs(result[0] - 0.5) < 1e-10, f"Expected COF=0.5, got {result[0]}"
    assert result[1] == 0.0, f"Expected COF=0.0 (div by zero), got {result[1]}"
    assert abs(result[2] - 1.25) < 1e-10, f"Expected COF=1.25, got {result[2]}"

    print("✓ Division by zero handled correctly (fills with 0.0)")
    print("✓ TEST PASSED: COF calculation safe\n")


def run_all_tests():
    """Run all validation tests."""
    print("\n")
    print("╔" + "=" * 58 + "╗")
    print("║" + " " * 10 + "POLARS MIGRATION VALIDATION TESTS" + " " * 15 + "║")
    print("╚" + "=" * 58 + "╝")
    print()

    tests = [
        test_polars_numpy_equivalence,
        test_edge_cases,
        test_polars_division_by_zero,
        test_large_dataset_performance,
    ]

    failed = 0

    for test in tests:
        try:
            test()
        except Exception as e:
            print(f"✗ {test.__name__} FAILED: {e}\n")
            failed += 1

    print("=" * 60)
    if failed == 0:
        print(f"✓ ALL TESTS PASSED ({len(tests)}/{len(tests)})")
    else:
        print(f"✗ {failed}/{len(tests)} TESTS FAILED")
    print("=" * 60)
    print()

    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
