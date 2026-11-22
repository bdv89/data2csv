# UMT `.tst` ⇢ text/CSV converter

This directory now contains an open-source Python utility that turns raw Bruker UMT `.tst` acquisitions into the human-readable `.txt` tables you shared (and optionally CSV). The converter was built by reverse-engineering the binary sections of the sample files in this folder.

## What the tool does

- Parses the multi-section `.tst` structure (channel definitions, step descriptors, metadata, binary samples).
- Extracts channel arrays (Fx, Fz, Z1, Z2, V2, …) and step metadata (radius, force, duration, timestamps, etc.).
- Computes helper columns such as time, friction force (`Ff = |Fx|`) and coefficient of friction (`COF = Ff / Fz` when available).
- Emits either
  - a text report that mirrors the Bruker Data Viewer exports, or
  - a CSV table that is easy to use in pandas/Excel.
- Lets you downsample via `--stride` so `--stride 15` matches the viewer exports (same ~15× thinning as in the provided `.txt` files). `--stride 1` keeps every sample.

## Usage

```bash
# Text report (default stride = 1). Output saved as <stem>_converted.txt
python3 umt_tst_convert.py 1_1.tst

# Minimal GUI (select .tst files via file picker, choose format + stride)
python3 umt_tst_convert.py --gui

# Reproduce the Bruker Viewer-style thinning
python3 umt_tst_convert.py 1_1.tst --stride 15

# CSV export with explicit destination
python3 umt_tst_convert.py 2_1.tst --format csv --stride 15 --output run2_step1.csv

# Batch-convert several files (each produces <stem>_converted.txt/.csv)
python3 umt_tst_convert.py *.tst --stride 15
```

Key options:

| Flag | Description |
|------|-------------|
| `--format {txt,csv}` | Choose human-readable text or CSV (default: `txt`). (The GUI prompts for this as well.) |
| `--stride N` | Keep every _N_-th sample. Use `15` to mimic the Data Viewer exports; use `1` for full resolution. |
| `--output PATH` | Custom destination (only when converting a single input). Otherwise the tool writes `<stem>_converted.<ext>` to avoid overwriting your hand-made `.txt` files. |
| `--gui` | Launches a lightweight Tk-based picker so you can select the `.tst` files without typing paths. |

## Implementation notes

- The `.tst` file is split on `# 29##******************#$$` sentinels to isolate header, per-step metadata, and binary payloads.
- Each sample is stored as five 64-bit little-endian floats plus a trailing `$` byte (record size = 41 bytes). The script automatically adapts to the number/size of channels declared in the header.
- Durations are supplied in 1e-4 s units, so the tool divides by 10 000 to recover seconds and derive the time axis.
- Output metadata (radius, velocity, started-at timestamps, etc.) comes directly from the per-step information blocks.

## Current status / next ideas

- Handles all supplied files (single data step per run) and generalises to multiple runs/steps.
- No external dependencies; Python ≥3.8 is sufficient.
- The GUI relies on Tk (`tkinter`), which ships with the standard Python installer on Windows/macOS. On headless servers, stick to the CLI mode.
- Possible extensions: write Parquet, expose more metadata, or add a `--viewer-compatible` mode that matches the Bruker header text verbatim if you ever capture the viewer version stamps.

Feel free to adapt or vendor this script in other repositories—the file is self-contained and MIT-friendly. Let me know if you want it packaged (e.g. `pipx` installable) or integrated in a GUI/Notebook workflow.
