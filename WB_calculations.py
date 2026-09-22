import numpy as np
from scipy.ndimage import gaussian_filter1d, grey_opening
from scipy.signal import find_peaks, peak_widths  # <-- Neue Imports für die Peak-Erkennung


def _disk_footprint(radius):
    radius = max(1, int(radius))
    y, x = np.ogrid[-radius:radius + 1, -radius:radius + 1]
    return (x * x + y * y <= radius * radius).astype(bool)


def smooth_signal(sig, window=15):
    sig = np.asarray(sig, dtype=float)
    if sig.ndim != 1:
        raise ValueError('smooth_signal expects a 1D signal.')
    if window <= 1:
        return sig.copy()
    if window % 2 == 0:
        window += 1
    kernel = np.ones(window, dtype=float) / window
    padded = np.pad(sig, (window // 2, window // 2), mode='edge')
    return np.convolve(padded, kernel, mode='valid')


def gaussian_1d(signal, sigma=5.0):
    signal = np.asarray(signal, dtype=float)
    if signal.ndim == 0:
        return signal.copy()
    if sigma is None or sigma <= 0:
        return signal.copy()
    return gaussian_filter1d(signal, sigma=float(sigma), mode='nearest')


def load_tiff(path):
    import tifffile

    img = tifffile.imread(path)
    if img.ndim == 3 and img.shape[0] > 1 and img.shape[2] not in (3, 4):
        img = img[0]

    if img.ndim == 3:
        img = np.asarray(img)
        if img.shape[-1] >= 3:
            img = 0.2989 * img[..., 0] + 0.5870 * img[..., 1] + 0.1140 * img[..., 2]
        else:
            img = img.mean(axis=2)
    elif img.ndim == 2:
        img = np.asarray(img)
    else:
        img = np.asarray(img)
        img = np.squeeze(img)

    img = np.asarray(img, dtype=float)
    if img.ndim != 2:
        raise ValueError(f'Unsupported TIFF shape: {img.shape}')

    # Normalisieren auf 0.0 bis 1.0
    img = img - np.min(img)
    max_value = np.max(img)
    if max_value > 0:
        img = img / max_value
        
    # NEU: Automatische Invertierung!
    # Wenn der Hintergrund mehrheitlich hell/weiß ist (Median > 0.5), 
    # invertieren wir das Bild mathematisch.
    # So sind die Banden für das Skript immer echte, helle "Berge" (Peaks).
    if np.median(img) > 0.5:
        img = 1.0 - img

    return img


def rolling_ball_background(img, radius=30):
    img = np.asarray(img, dtype=float)
    if img.ndim != 2:
        raise ValueError('rolling_ball_background expects a 2D array.')

    radius = max(1, int(radius))
    radius = min(radius, max(1, min(img.shape) // 2))
    footprint = _disk_footprint(radius)
    background = grey_opening(img, footprint=footprint)
    return background


def top_hat_filter(img, radius=15):
    img = np.asarray(img, dtype=float)
    if img.ndim != 2:
        raise ValueError('top_hat_filter expects a 2D array.')

    radius = max(1, int(radius))
    radius = min(radius, max(1, min(img.shape) // 2))
    background = grey_opening(img, footprint=_disk_footprint(radius))
    top_hat = np.clip(img - background, 0.0, None)
    scale = np.percentile(top_hat, 99.5)
    if scale <= 0:
        return img.copy()

    # Keep the original signal so broad, weak lanes are not removed.
    enhancement = np.clip(top_hat / scale, 0.0, 1.0)
    return np.clip(img + 0.35 * enhancement, 0.0, 1.0)


def detect_lanes(img, background_level=0.15, prominence=0.02, min_lane_width=0.0, min_lane_height=0.0, smooth_window=None, radius=30, sigma=2.0, precomputed_bg=None):
    img = np.asarray(img, dtype=float)
    if img.ndim != 2:
        raise ValueError('detect_lanes expects a 2D array.')

    # Hintergrundkorrektur
    if precomputed_bg is not None:
        background = precomputed_bg
    else:
        background = rolling_ball_background(img, radius=radius)
        
    corrected = np.clip(img - background, 0.0, None)

    # 1D Spaltenprofil berechnen und glätten
    profile = corrected.mean(axis=0)
    profile = gaussian_1d(profile, sigma=sigma)

    if profile.size == 0:
        return [], profile, 0.0

    if smooth_window is None:
        smooth_window = max(5, profile.size // 60)
    profile_s = smooth_signal(profile, smooth_window)

    # NEU: Die fehleranfällige Raterei ("positive_strength" vs "inverted_strength") ist weg.
    # Da load_tiff() das Bild bereits korrekt invertiert hat, ist das Profil jetzt immer richtig.
    candidate = profile_s
    
    # 1. Sliderwert bestimmt relative Mindesthöhe
    min_height = np.max(candidate) * background_level
    
    # 2. Mindestabstand zwischen Lanes
    min_distance = max(5, int(0.015 * img.shape[1]))
    
    # 3. Prominence: Der Peak muss sich lokal abheben
    min_prominence = np.max(candidate) * prominence 
    
    peaks, properties = find_peaks(
        candidate, 
        height=min_height, 
        distance=min_distance, 
        prominence=min_prominence
    )

    lanes = []
    if len(peaks) > 0:
        widths, width_heights, left_ips, right_ips = peak_widths(candidate, peaks, rel_height=0.6)

        for i in range(len(peaks)):
            center = peaks[i]
            
            start = max(0, int(np.floor(left_ips[i])))
            end = min(img.shape[1] - 1, int(np.ceil(right_ips[i])))
            
            if end - start < 2:
                half_width = max(2, int(widths[i] / 2))
                start = max(0, center - half_width)
                end = min(img.shape[1] - 1, center + half_width)

            if end - start + 1 < min_lane_width:
                continue

            lane_signal = corrected[:, start:end + 1]
            lane_threshold = np.max(lane_signal) * background_level
            active_rows = np.any(lane_signal > lane_threshold, axis=1)
            active_groups = np.diff(np.r_[False, active_rows, False].astype(int))
            group_starts = np.flatnonzero(active_groups == 1)
            group_ends = np.flatnonzero(active_groups == -1)
            longest_active_run = max(
                (end - start for start, end in zip(group_starts, group_ends)),
                default=0,
            )
            if longest_active_run < min_lane_height:
                continue
            lanes.append((start, end, int(center)))

    return lanes, profile_s, min_height


def get_lane_pixels(img, lanes, background_level=0.15, precomputed_bg=None):
    img = np.asarray(img, dtype=float)
    if not lanes:
        return np.empty((0, 2), dtype=int)

    if precomputed_bg is None:
        background = rolling_ball_background(img)
    else:
        background = np.asarray(precomputed_bg, dtype=float)
    corrected = np.clip(img - background, 0.0, None)
    threshold = np.max(corrected) * float(background_level)

    lane_columns = np.zeros(img.shape[1], dtype=bool)
    for start, end, _ in lanes:
        lane_columns[start:end + 1] = True

    lane_mask = (corrected > threshold)
    lane_mask[:, ~lane_columns] = False
    points = np.argwhere(lane_mask)
    return points


def get_lane_intensity_records(img, lanes, lane_pixels, precomputed_bg=None):
    """Return 2D coordinates and raw/background-corrected intensity for each lane."""
    image = np.asarray(img, dtype=float)
    if precomputed_bg is None:
        background = rolling_ball_background(image)
    else:
        background = np.asarray(precomputed_bg, dtype=float)
    corrected = np.clip(image - background, 0.0, None)
    points = np.asarray(lane_pixels, dtype=int)
    records = []

    for lane_number, (start, end, _) in enumerate(lanes, start=1):
        lane_points = points[(points[:, 1] >= start) & (points[:, 1] <= end)] if points.size else np.empty((0, 2), dtype=int)
        pixels = []
        for y, x in lane_points:
            pixels.append({
                'x': int(x),
                'y': int(y),
                'raw_intensity': float(image[y, x]),
                'corrected_intensity': float(corrected[y, x]),
            })
        records.append({
            'lane': lane_number,
            'x_start': int(start),
            'x_end': int(end),
            'pixel_count': len(pixels),
            'raw_intensity_sum': float(sum(pixel['raw_intensity'] for pixel in pixels)),
            'corrected_intensity_sum': float(sum(pixel['corrected_intensity'] for pixel in pixels)),
            'pixels': pixels,
        })
    return records