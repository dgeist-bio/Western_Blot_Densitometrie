from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages


SCRIPT_VERSION = '0.2.0'


def _read_raw_tiff(path):
	import tifffile

	image = np.asarray(tifffile.imread(path))
	if image.ndim == 3 and image.shape[0] > 1 and image.shape[2] not in (3, 4):
		image = image[0]
	if image.ndim == 3 and image.shape[-1] >= 3:
		image = 0.2989 * image[..., 0] + 0.5870 * image[..., 1] + 0.1140 * image[..., 2]
	return np.squeeze(image)


def _lane_metrics(image, lanes, background):
	corrected = np.clip(np.asarray(image, dtype=float) - np.asarray(background, dtype=float), 0.0, None)
	profile = corrected.mean(axis=0)
	metrics = []
	for number, (start, end, center) in enumerate(lanes, start=1):
		area = float(np.trapezoid(profile[start:end + 1], dx=1))
		metrics.append((number, start, end, center, area))
	return metrics


def _add_header(fig, file_name, lane_count, settings, script_version):
	export_time = datetime.now()
	fig.text(0.06, 0.965, 'Western Blot Densitometry', fontsize=17, weight='bold', va='top')
	fig.text(0.06, 0.935, 'Analysis report', fontsize=9, color='#53606b', va='top')
	fig.text(0.94, 0.965, f'Exported {export_time:%Y-%m-%d %H:%M}', fontsize=8, ha='right', va='top')
	fig.text(0.06, 0.885, '1) Bearbeiter: ____________________\n2) Reviewer: ______________________\n3) Date and Signatur: ______________',
			 fontsize=9, linespacing=1.65, va='top')
	fig.text(0.94, 0.885, f'Date & Time: {export_time:%Y-%m-%d %H:%M:%S}\nScript version: v{script_version}\nTIFF file: {file_name}',
			 fontsize=9, linespacing=1.65, ha='right', va='top')
	fig.add_artist(plt.Rectangle((0.04, 0.81), 0.92, 0.17, transform=fig.transFigure,
								 facecolor='#eef2f4', edgecolor='none', zorder=-1))
	fig.text(0.06, 0.775, f'Detected lanes: {lane_count}', fontsize=12, weight='bold', va='top')
	fig.text(0.06, 0.742, f"Total lane area: {settings['total_area']:.4g}", fontsize=10, va='top')
	fig.text(0.06, 0.712, f"Largest lane area: {settings['largest_area']:.4g}", fontsize=10, va='top')


def _new_page(title):
	figure = plt.figure(figsize=(8.27, 11.69))
	figure.text(0.06, 0.985, title, fontsize=15, weight='bold', va='top')
	return figure


def export_pdf(file_path, image, analysis_image, analysis_background, lanes, lane_pixels,
			   source_path, background_level, sensitivity, min_lane_width, min_lane_height,
			   script_version=SCRIPT_VERSION):
	"""Create the complete analysis report for one uploaded TIFF image."""
	source = Path(source_path)
	metrics = _lane_metrics(analysis_image, lanes, analysis_background)
	total_area = sum(item[4] for item in metrics)
	largest_area = max((item[4] for item in metrics), default=0.0)
	settings = {'total_area': total_area, 'largest_area': largest_area}

	with PdfPages(file_path) as pdf:
		overview = _new_page('Report overview')
		_add_header(overview, source.name, len(lanes), settings, script_version)
		overview.text(0.06, 0.65, 'Analysis settings', fontsize=11, weight='bold')
		overview.text(0.06, 0.62,
					  f'Background level: {background_level:.2%}\nSensitivity: {sensitivity:.2%}\n'
					  f'Minimum lane X: {min_lane_width:.2%}\nMinimum lane Y: {min_lane_height:.2%}',
					  fontsize=10, linespacing=1.7, va='top')
		overview.text(0.53, 0.65, 'Axis values', fontsize=11, weight='bold')
		overview.text(0.53, 0.62,
					  f'Image width (X): {np.asarray(image).shape[1]} px\n'
					  f'Image height (Y): {np.asarray(image).shape[0]} px\n'
					  f'Lane coordinates: pixel values\nArea unit: corrected intensity x pixel',
					  fontsize=10, linespacing=1.7, va='top')
		pdf.savefig(overview, dpi=200)
		plt.close(overview)

		raw_page = _new_page(f'Raw TIFF file: {source.name}')
		raw_axis = raw_page.add_axes((0.07, 0.12, 0.86, 0.78))
		raw_axis.imshow(_read_raw_tiff(source_path), cmap='gray', aspect='equal')
		raw_axis.set_xlabel('X axis (pixel)')
		raw_axis.set_ylabel('Y axis (pixel)')
		raw_axis.set_title('Unprocessed source image')
		pdf.savefig(raw_page, dpi=300)
		plt.close(raw_page)

		table_page = _new_page('Lane measurements')
		table_axis = table_page.add_axes((0.08, 0.58, 0.84, 0.28))
		table_axis.axis('off')
		table_data = [[number, start, end, center, f'{area:.6g}'] for number, start, end, center, area in metrics]
		table = table_axis.table(cellText=table_data,
								 colLabels=['Lane', 'X start', 'X end', 'Center X', 'Area under curve'],
								 loc='upper center', cellLoc='center', colLoc='center')
		table.auto_set_font_size(False)
		table.set_fontsize(9)
		table.scale(1, 1.6)
		table_page.text(0.08, 0.52, 'Area under curve is calculated from the background-corrected column profile.', fontsize=9)
		pdf.savefig(table_page, dpi=200)
		plt.close(table_page)

		detected_page = _new_page('Detected lanes and line')
		detected_axis = detected_page.add_axes((0.07, 0.12, 0.86, 0.78))
		detected_axis.imshow(image, cmap='gray', aspect='equal')
		if len(lane_pixels) > 0:
			detected_axis.scatter(lane_pixels[:, 1], lane_pixels[:, 0], s=4, color='red', alpha=0.5)
		for number, start, end, center, _ in metrics:
			detected_axis.axvline(center, color='#00e5ff', linewidth=0.8)
			detected_axis.text(center, 0, str(number), color='#00e5ff', ha='center', va='bottom', fontsize=8)
		detected_axis.set_xlabel('X axis (pixel)')
		detected_axis.set_ylabel('Y axis (pixel)')
		detected_axis.set_title('Detected line / pixels as shown in the preview')
		pdf.savefig(detected_page, dpi=300)
		plt.close(detected_page)
