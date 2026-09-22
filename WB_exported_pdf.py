from datetime import datetime
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages

from WB_calculations import get_lane_intensity_records


SCRIPT_VERSION = '0.2.0'


def _lane_metrics(image, lanes, background):
    corrected = np.clip(np.asarray(image, dtype=float) - np.asarray(background, dtype=float), 0.0, None)
    profile = corrected.mean(axis=0)
    return [
        (number, start, end, center, float(np.trapezoid(profile[start:end + 1], dx=1)))
        for number, (start, end, center) in enumerate(lanes, start=1)
    ]


def _new_page(title):
    figure = plt.figure(figsize=(8.27, 11.69))
    figure.text(0.06, 0.985, title, fontsize=15, weight='bold', va='top')
    return figure


def _add_box(figure, x, y, width, height, facecolor, edgecolor='none'):
    box = plt.Rectangle((x, y), width, height, transform=figure.transFigure,
                        facecolor=facecolor, edgecolor=edgecolor, linewidth=0.8,
                        zorder=-1)
    figure.add_artist(box)


def _add_report_header(figure, script_version):
    _add_box(figure, 0.045, 0.86, 0.91, 0.073, '#d9edf7')
    figure.text(0.065, 0.924, 'Analyst: ____________________\nReviewer: ______________________\nDate/Signature: ________________',
                fontsize=9, linespacing=1.45, va='top')
    now = datetime.now()
    figure.text(0.935, 0.924, f'Date: {now:%Y-%m-%d}\nTime: {now:%H:%M:%S}\nPython script version: v{script_version}',
                fontsize=9, linespacing=1.45, ha='right', va='top')


def _add_kpi_card(figure, x, title, value):
    _add_box(figure, x, 0.715, 0.275, 0.115, '#e6e6e6')
    figure.text(x + 0.1375, 0.805, title, fontsize=9, ha='center', va='top', color='#53606b')
    figure.text(x + 0.1375, 0.768, value, fontsize=13, weight='bold', ha='center', va='top', color='#17212b')


def _intensity_records(data):
    if 'lane_intensities' not in data:
        data['lane_intensities'] = get_lane_intensity_records(
            data['analysis_img'], data['lanes'], data['lane_pixels'], data['analysis_bg']
        )
    return data['lane_intensities']


def _add_analysis_pages(pdf, label, data):
    metrics = _lane_metrics(data['analysis_img'], data['lanes'], data['analysis_bg'])
    intensities = _intensity_records(data)

    image_page = plt.figure(figsize=(8.27, 11.69))
    image_page.text(0.06, 0.985, f'{label} gene analysis', fontsize=15, weight='bold', va='top')
    image_axis = image_page.add_axes((0.07, 0.54, 0.40, 0.34))
    image_axis.imshow(data['img'], cmap='gray', aspect='equal')
    image_axis.set_xlabel('X axis (pixel)')
    image_axis.set_ylabel('Y axis (pixel)')
    image_axis.set_title(f'{label} gene source image')

    corrected = np.clip(np.asarray(data['analysis_img']) - np.asarray(data['analysis_bg']), 0.0, None)
    profile = corrected.mean(axis=0)
    graph_axis = image_page.add_axes((0.57, 0.58, 0.32, 0.26))
    graph_axis.plot(profile, color='#176b87', linewidth=1.2)
    for number, start, end, center, _ in metrics:
        graph_axis.axvspan(start, end, color='#e76f51', alpha=0.18)
        graph_axis.axvline(center, color='#e76f51', linewidth=0.8)
        graph_axis.text(center, 1.0, str(number), transform=graph_axis.get_xaxis_transform(),
                        color='#b13d26', ha='center', va='top', fontsize=8)
    graph_axis.set_xlabel('X axis (pixel)')
    graph_axis.set_ylabel('Corrected intensity')
    graph_axis.set_title(f'{label} gene column profile')
    graph_axis.grid(alpha=0.2)

    detected_axis = image_page.add_axes((0.07, 0.14, 0.40, 0.34))
    detected_axis.imshow(data['img'], cmap='gray', aspect='equal')
    if len(data['lane_pixels']) > 0:
        detected_axis.scatter(data['lane_pixels'][:, 1], data['lane_pixels'][:, 0], s=4, color='red', alpha=0.5)
    for number, _, _, center, _ in metrics:
        detected_axis.axvline(center, color='#00e5ff', linewidth=0.8)
        detected_axis.text(center, 0, str(number), color='#00e5ff', ha='center', va='bottom', fontsize=8)
    detected_axis.set_xlabel('X axis (pixel)')
    detected_axis.set_ylabel('Y axis (pixel)')
    detected_axis.set_title(f'{label} gene detected lanes')

    _add_box(image_page, 0.56, 0.17, 0.34, 0.28, '#f7fbfd', '#d9edf7')
    data_axis = image_page.add_axes((0.53, 0.14, 0.40, 0.34))
    data_axis.axis('off')
    data_axis.text(0.5, 0.90, f'{label} gene data', fontsize=9.5, weight='bold', ha='center', va='top')
    data_axis.text(0.5, 0.78, f'Total AUC: {sum(item[4] for item in metrics):.6g}', fontsize=8.5, ha='center', va='top')
    data_axis.text(0.5, 0.69, f'Detected lanes: {len(metrics)}', fontsize=8.5, ha='center', va='top')
    data_axis.text(0.5, 0.56, 'Lane  |  AUC  |  2D intensity sum', fontsize=7.5, weight='bold', ha='center', va='top')
    data_lines = [
        f'{metric[0]:>4}  |  {metric[4]:.6g}  |  {intensity["corrected_intensity_sum"]:.6g}'
        for metric, intensity in zip(metrics, intensities)
    ]
    data_axis.text(0.5, 0.47, '\n'.join(data_lines) or 'No lanes detected',
                   fontsize=7.5, family='monospace', ha='center', linespacing=1.35, va='top')
    pdf.savefig(image_page, dpi=300)
    plt.close(image_page)


def export_pdf(file_path, target, reference, background_level, sensitivity, min_lane_width,
               min_lane_height, script_version=SCRIPT_VERSION):
    """Create a report containing target/reference images, graphs, and measurements."""
    if len(target['lanes']) != len(reference['lanes']):
        raise ValueError('Target and reference images must contain the same number of lanes.')
    target_metrics = _lane_metrics(target['analysis_img'], target['lanes'], target['analysis_bg'])
    reference_metrics = _lane_metrics(reference['analysis_img'], reference['lanes'], reference['analysis_bg'])
    target_intensities = _intensity_records(target)
    reference_intensities = _intensity_records(reference)
    target_auc = sum(item[4] for item in target_metrics)
    reference_auc = sum(item[4] for item in reference_metrics)
    auc_ratio = target_auc / reference_auc if reference_auc else float('nan')
    with PdfPages(file_path) as pdf:
        overview = plt.figure(figsize=(8.27, 11.69))
        overview.text(0.5, 0.985, 'Western Blot Densitometry', fontsize=17, weight='bold', ha='center', va='top')
        _add_report_header(overview, script_version)
        _add_kpi_card(overview, 0.06, 'Target gene AUC', f'{target_auc:.6g}')
        _add_kpi_card(overview, 0.3625, 'Reference gene AUC', f'{reference_auc:.6g}')
        _add_kpi_card(overview, 0.665, 'Target / reference AUC', f'{auc_ratio:.6g}')

        overview.text(0.06, 0.68, 'Filenames', fontsize=11, weight='bold', va='top')
        overview.text(0.06, 0.648, 'Target gene:', fontsize=10, weight='bold', va='top')
        overview.text(0.06, 0.622, Path(target['path']).name, fontsize=10, va='top')
        overview.text(0.06, 0.585, 'Reference gene:', fontsize=10, weight='bold', va='top')
        overview.text(0.06, 0.559, Path(reference['path']).name, fontsize=10, va='top')
        _add_box(overview, 0.045, 0.385, 0.91, 0.135, '#f7fbfd', '#d9edf7')
        overview.text(0.07, 0.495, 'Analysis settings', fontsize=11, weight='bold', va='top')
        overview.text(0.07, 0.462, f'Background level: {background_level:.2%}\nSensitivity: {sensitivity:.2%}\n'
                      f'Minimum lane X: {min_lane_width:.2%}\nMinimum lane Y: {min_lane_height:.2%}',
                      fontsize=10, linespacing=1.6, va='top')
        overview.text(0.54, 0.495, 'Lane summary', fontsize=11, weight='bold', va='top')
        overview.text(0.54, 0.462, f'Target lanes: {len(target_metrics)}\nReference lanes: {len(reference_metrics)}',
                      fontsize=10, linespacing=1.6, va='top')
        pdf.savefig(overview, dpi=200)
        plt.close(overview)

        table_page = plt.figure(figsize=(8.27, 11.69))
        table_page.text(0.06, 0.985, 'Lane measurements and AUC values', fontsize=15, weight='bold', va='top')
        _add_box(table_page, 0.06, 0.79, 0.42, 0.115, '#d9edf7')
        table_page.text(0.08, 0.885, 'AUC results', fontsize=11, weight='bold', va='top')
        table_page.text(0.08, 0.85, f'Target gene AUC: {target_auc:.6g}\nReference gene AUC: {reference_auc:.6g}\n'
                        f'Target / reference AUC: {auc_ratio:.6g}', fontsize=10, linespacing=1.55, va='top')
        _add_box(table_page, 0.52, 0.79, 0.42, 0.115, '#f2f6f8', '#b8cbd4')
        table_page.text(0.54, 0.885, 'Intensity note', fontsize=11, weight='bold', va='top')
        table_page.text(0.54, 0.85, '2D sums use background-corrected\nintensities at detected lane pixels.',
                        fontsize=10, linespacing=1.55, va='top')

        table_axis = table_page.add_axes((0.06, 0.42, 0.88, 0.29))
        table_axis.axis('off')
        table_data = []
        for index, (target_metric, reference_metric, target_intensity, reference_intensity) in enumerate(
                zip(target_metrics, reference_metrics, target_intensities, reference_intensities), start=1):
            target_auc_value = target_metric[4]
            reference_auc_value = reference_metric[4]
            lane_ratio = target_auc_value / reference_auc_value if reference_auc_value else float('nan')
            table_data.append([
                index,
                f'{target_auc_value:.6g}',
                f'{reference_auc_value:.6g}',
                f'{lane_ratio:.6g}',
                f'{target_intensity["corrected_intensity_sum"]:.6g}',
                f'{reference_intensity["corrected_intensity_sum"]:.6g}',
            ])
        table = table_axis.table(cellText=table_data,
                                 colLabels=['Lane', 'Target AUC', 'Reference AUC', 'AUC ratio', 'Target 2D sum', 'Reference 2D sum'],
                                 loc='upper center', cellLoc='center', colLoc='center')
        table.auto_set_font_size(False)
        table.set_fontsize(8.5)
        table.scale(1, 1.8)
        for (row, column), cell in table.get_celld().items():
            cell.set_edgecolor('#ffffff')
            if row == 0:
                cell.set_facecolor('#b9dceb')
                cell.set_text_props(weight='bold', color='#17212b')
            else:
                cell.set_facecolor('#e7f3f8' if row % 2 else '#ffffff')
        pdf.savefig(table_page, dpi=200)
        plt.close(table_page)

        _add_analysis_pages(pdf, 'Target', target)
        _add_analysis_pages(pdf, 'Reference', reference)


def export_json(file_path, target, reference, background_level, sensitivity, min_lane_width, min_lane_height):
    """Export lane bounds, 2D coordinates, intensities, and paired AUC ratios as JSON."""
    if len(target['lanes']) != len(reference['lanes']):
        raise ValueError('Target and reference images must contain the same number of lanes.')

    target_metrics = _lane_metrics(target['analysis_img'], target['lanes'], target['analysis_bg'])
    reference_metrics = _lane_metrics(reference['analysis_img'], reference['lanes'], reference['analysis_bg'])
    target_intensities = _intensity_records(target)
    reference_intensities = _intensity_records(reference)
    lanes = []
    for target_metric, reference_metric, target_intensity, reference_intensity in zip(
            target_metrics, reference_metrics, target_intensities, reference_intensities):
        target_auc = target_metric[4]
        reference_auc = reference_metric[4]
        lanes.append({
            'lane': target_metric[0],
            'auc_ratio': target_auc / reference_auc if reference_auc else None,
            'target': {'x_start': target_metric[1], 'x_end': target_metric[2], 'center_x': target_metric[3],
                       'auc': target_auc, 'intensity': target_intensity},
            'reference': {'x_start': reference_metric[1], 'x_end': reference_metric[2], 'center_x': reference_metric[3],
                          'auc': reference_auc, 'intensity': reference_intensity},
        })

    report = {
        'created': datetime.now().isoformat(timespec='seconds'),
        'target_source': Path(target['path']).name,
        'reference_source': Path(reference['path']).name,
        'lane_count': len(lanes),
        'settings': {
            'background_level': background_level,
            'sensitivity': sensitivity,
            'minimum_lane_x': min_lane_width,
            'minimum_lane_y': min_lane_height,
        },
        'lanes': lanes,
    }
    Path(file_path).write_text(json.dumps(report, indent=2), encoding='utf-8')