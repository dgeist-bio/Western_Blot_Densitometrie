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
- `Open .tiff`: choose a TIFF file.
- `Export PDF`: save a PDF containing the image and detected lane marks + count.

Notes
- Detection is a simple column-projection + smoothing approach and may need parameter tuning for noisy images. If results look wrong, try pre-processing externally or contact me for enhancements.
