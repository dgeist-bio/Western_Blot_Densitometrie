WB Lane Counter

Simple Tkinter GUI to open Western Blot `.tiff` images, detect vertical lanes (dark bands on bright background), and export a PDF with the raw image and counted lanes.

Usage

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Run the GUI:

```bash
python WB_main_gui.py
```

Buttons:
- `Open target gene`: choose the target-gene TIFF image.
- `Open reference gene`: choose the reference-gene TIFF image.
- `<` / `>`: switch the preview between the two images.
- `Export PDF`: save a report containing both images, calculated lane-profile graphs, detected lanes, lane values, both AUC values, and target/reference AUC.
- `Export JSON`: save lane boundaries, 2D pixel coordinates, raw and background-corrected intensities, intensity sums, and same-lane AUC ratios.

Notes
- Detection is a simple column-projection + smoothing approach and may need parameter tuning for noisy images. If results look wrong, try pre-processing externally or contact me for enhancements.
- The reported AUC ratio is calculated as `target gene AUC / reference gene AUC`, where each gene AUC is the sum of its detected lane areas.
- PDF export is blocked when target and reference images do not contain the same number of lanes. Ratios are paired by lane number: target lane 1 vs. reference lane 1, and so on.
- Lane intensity sums use the detected two-dimensional pixel coordinates and background-corrected pixel values, allowing curved or "smiling" bands to be measured along their actual shape.
