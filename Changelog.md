### 2026-09-03 v.0.3.0

## Added

- Header with Bearbeiter, Reviewer, Date/Signature
- Date/time, script version, and TIFF filename
- Three KPIs
- Unprocessed TIFF image
- Lane table with start/end/center and area under curve
- Detected lanes and pixels matching the preview
- Background, sensitivity, X/Y minimum settings
- Image dimensions and pixel-axis labels

### 2026-09-02 v.0.2.0

## Added
- Added a progress bar and multi-line status messages for Tiff loading, background correction, lane detection, top-hat reprocessing
- Particle filtering
- Continuous lanes remain detectable
- Title above the buttons: Western Blot Densitometry
- Size sliders for minimum size of lanes
- X- and y-slider aligned to background level and sensititvity slider
- Sliders uses percentages
- Top-hat processsing implented
- Sliders are showing two decimals
- Sensitivity slider supports 0.01 % increments
- Sliders are the same size
- Added a numeric value to the sensitivity slider
- Added button for processing image

## Changed

- Sensitivität to Sensitivity (german to englisch)


### 2026-08-17 v.0.1.0


## Added
- GUI for opening .tiff files from western blots, which calculates the number of lanes.
- Added two sliders for cut-off and sensitivity of the western blots.
- Western Blots are inversed in colors.
- Added a preview in the GUI.
- Export of .tiff files with the counted number of lanes.