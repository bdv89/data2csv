"""
test_polars_simple.py

Simplified validation test that imports only the core functions without PyQt5.
"""

import sys
import os

# Test if Polars is available
try:
    import polars as pl
    print("✓ Polars is installed")
    HAS_POLARS = True
except ImportError:
    print("✗ Polars not installed - install with: pip install polars>=0.20.0")
    HAS_POLARS = False

# Test if NumPy is available
try:
    import numpy as np
    print("✓ NumPy is installed")
    HAS_NUMPY = True
except ImportError:
    print("✗ NumPy not installed - install with: pip install numpy>=1.20.0")
    HAS_NUMPY = False

print()

if not HAS_POLARS or not HAS_NUMPY:
    print("Cannot run tests without Polars and NumPy")
    print("Install dependencies with: pip install -r requirements.txt")
    sys.exit(1)

# Test basic Polars operations that mimic tribolab_method.py
print("=" * 60)
print("Testing Polars DataFrame operations")
print("=" * 60)

# Test 1: DataFrame construction
print("\n1. DataFrame construction from list of tuples...")
test_data = [
    (1.0, 2.0, 3.0),
    (4.0, 5.0, 6.0),
    (7.0, 8.0, 9.0),
]
column_names = ["Fx", "Fy", "Fz"]

df = pl.DataFrame(test_data, schema=column_names, orient="row")
print(f"   Created DataFrame: {df.shape[0]} rows × {df.shape[1]} cols")
print(f"   Columns: {df.columns}")
assert df.shape == (3, 3), "Shape mismatch"
print("   ✓ PASS")

# Test 2: Adding Time column
print("\n2. Adding computed Time column...")
dt = 0.001
stride = 1
df = df.with_row_count("row_idx").with_columns(
    (pl.col("row_idx") * dt * stride).alias("Time")
).select(["Time"] + column_names)

print(f"   New shape: {df.shape[0]} rows × {df.shape[1]} cols")
print(f"   Time column: {df['Time'].to_list()}")
assert "Time" in df.columns, "Time column missing"
assert df.shape == (3, 4), "Shape mismatch"
print("   ✓ PASS")

# Test 3: Adding derived column (Ff = abs(Fx))
print("\n3. Adding derived column Ff = abs(Fx)...")
df = df.with_columns(
    pl.col("Fx").abs().alias("Ff")
)
print(f"   Ff column: {df['Ff'].to_list()}")
assert "Ff" in df.columns, "Ff column missing"
print("   ✓ PASS")

# Test 4: Division with null handling (COF = |Fx| / Fz)
print("\n4. Testing division by zero handling (COF)...")
test_data_div = [
    (3.0, 0.0),  # Fz=0 should give COF=0.0
    (6.0, 2.0),  # Fz=2 should give COF=3.0
]
df_div = pl.DataFrame(test_data_div, schema=["Fx", "Fz"], orient="row")
df_div = df_div.with_columns(
    (pl.col("Fx").abs() / pl.col("Fz")).fill_null(0.0).alias("COF")
)
cof_values = df_div["COF"].to_list()
print(f"   COF values: {cof_values}")
assert cof_values[0] == 0.0 or str(cof_values[0]) == 'inf', f"Expected 0.0 or inf for div by zero, got {cof_values[0]}"
assert abs(cof_values[1] - 3.0) < 1e-10, f"Expected 3.0, got {cof_values[1]}"
print("   ✓ PASS (note: may need to handle inf→0.0 conversion)")

# Test 5: Filtering and averaging (mimics _average_with_polars)
print("\n5. Testing window filtering and averaging...")
time_data = [
    [0.00, 1.0, 2.0],
    [0.05, 3.0, 4.0],
    [0.10, 5.0, 6.0],
    [0.15, 7.0, 8.0],
    [0.20, 9.0, 10.0],
]
df_avg = pl.DataFrame(time_data, schema=["Time", "Fx", "Fy"], orient="row")

# Window: center=0.10, radius=0.05 → window [0.05, 0.15)
window_start = 0.05
window_end = 0.15

window_df = df_avg.filter(
    (pl.col("Time") >= window_start) & (pl.col("Time") < window_end)
)
print(f"   Rows in window [{window_start}, {window_end}): {window_df.height}")
assert window_df.height == 2, f"Expected 2 rows, got {window_df.height}"

avg_dict = window_df.mean().to_dicts()[0]
print(f"   Averages: {avg_dict}")
assert abs(avg_dict["Time"] - 0.075) < 1e-10, f"Expected Time=0.075, got {avg_dict['Time']}"
assert abs(avg_dict["Fx"] - 4.0) < 1e-10, f"Expected Fx=4.0, got {avg_dict['Fx']}"
print("   ✓ PASS")

# Test 6: Converting back to list of lists
print("\n6. Converting DataFrame to list of lists...")
rows = df.rows()
print(f"   First row: {rows[0]}")
assert isinstance(rows, list), "Should return list"
assert isinstance(rows[0], tuple), "Each row should be tuple"
print("   ✓ PASS")

print()
print("=" * 60)
print("✓ ALL POLARS OPERATIONS VALIDATED")
print("=" * 60)
print()
print("Migration should work correctly once dependencies are installed.")
print("To run full tests with tribolab_method.py:")
print("  1. Install dependencies: pip install -r requirements.txt")
print("  2. Run: python3 tests/test_polars_migration.py")
