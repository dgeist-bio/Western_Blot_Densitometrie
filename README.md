# Western Blot Densitometry Pipeline

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)

An automated Python tool designed to parse Western blot `.tiff` chemiluminescence images, perform automated lane detection, and calculate relative target-to-reference gene expression via background-corrected Area Under the Curve (AUC) quantification.

---

## 🖥️ User Interface & Workflow

The application features a modern CustomTkinter GUI for intuitive image processing and real-time parameter tuning.

<div align="center">
  <img src="assets/gui_main.png" alt="Western Blot Densitometry GUI - Main" width="700"/>
  <p><i>Clean, dark-mode interface for loading TIFF images and adjusting base settings.</i></p>
</div>

<br>

<div align="center">
  <img src="assets/gui_reference.jpg" alt="Western Blot Densitometry GUI - Detection" width="700"/>
  <p><i>Real-time visual feedback: Tune background levels, sensitivity, and lane spacing while the algorithm instantly highlights detected bands (red overlays).</i></p>
</div>

---

## 📊 Automated Output & PDF Reporting

Instead of manual spreadsheet calculations, the pipeline generates a comprehensive, audit-ready PDF report.

### 1. Executive Summary & AUC Ratios
The report starts with a GMP-friendly header (Analyst/Reviewer sign-offs, timestamps) and calculates the exact Target/Reference AUC ratios.

<div align="center">
  <img src="assets/pdf_summary_1.png" alt="PDF Header and AUC summary" width="700"/>
  <br><br>
  <img src="assets/pdf_summary_2.jpg" alt="PDF AUC Table" width="700"/>
  <p><i>Automated table generation pairing target and reference genes by exact lane numbers, detailing AUCs and background-corrected 2D intensity sums.</i></p>
</div>

### 2. Deep-Dive Lane Profiling
For complete transparency, the report includes detailed visualizations for both the target and the reference gene, showing the raw source image, the plotted column profile with integration boundaries, and the detected lane overlay.

<div align="center">
  <img src="assets/pdf_target_profile.jpg" alt="Target Gene Column Profile" width="48%"/>
  <img src="assets/pdf_reference_profile.jpg" alt="Reference Gene Column Profile" width="48%"/>
  <p><i>Left: Target gene profile and raw data. Right: Reference gene profile and raw data.</i></p>
</div>

---

## ✨ Key Features & Highlights

* **Automated Lane Detection:** Employs advanced column-projection and smoothing algorithms to detect vertical lanes (dark bands on bright background) with adjustable sensitivity and background thresholds.
* **Dual-Image Normalization:** Directly correlates target gene expression against a reference gene (housekeeping protein) paired by exact lane numbers.
* **Shape-Aware 2D Summation:** Calculates intensity sums and AUCs using true two-dimensional pixel coordinates and background-corrected values, accurately capturing curved or "smiling" bands.
* **Interactive Parameter Tuning:** Real-time visual feedback via live sliders for background correction, detection sensitivity, and minimum lane spacing (X/Y axes).
* **Structured Data Export:** Optionally export full analytical metrics (lane boundaries, 2D pixel coordinates, raw/corrected intensities) into a standardized **JSON** format for downstream processing or 3D visualization.

---

## 💻 Tech Stack

* **Language:** Python 3.10+
* **Image Processing & Analysis:** NumPy, SciPy (Signal processing & curve integration)
* **Visualization:** Matplotlib
* **GUI Framework:** Tkinter / CustomTkinter
* **Report Generation:** ReportLab

---

## ⚙️ Installation & Setup

### Prerequisites
Ensure Python 3.10+ is installed on your machine. 

### macOS / Linux / Windows

1. **Clone the repository:**
   ```bash
   git clone https://github.com/your-username/Western-Blot-Densitometry.git
   cd Western-Blot-Densitometry
   ```

2. **Install required dependencies:**
   ```bash
   python -m pip install -r requirements.txt
   ```

3. **Launch the Application:**
   ```bash
   python WB_main_gui.py
   ```

---

## 📖 How to Use

1. Launch the application via `WB_main_gui.py`.
2. Click **Open target gene** to load the target protein TIFF image.
3. Click **Open reference gene** to load the housekeeping/reference protein TIFF image.
4. Adjust the interactive sliders (**Background level**, **Sensitivity**, **Minimum lane X/Y**) to optimize band and lane detection. Use the `<` / `>` toggle buttons to switch the preview between the two images.
5. Click **Export PDF** to generate an audit-ready summary report or **Export JSON** to export structured raw metrics.

*Note: PDF export is blocked if the target and reference images do not contain the same number of detected lanes. Ensure parameters are tuned so that lanes match 1:1.*

---

## 📄 License
Distributed under the MIT License. See `LICENSE` for more information.