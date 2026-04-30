from __future__ import annotations

import numpy as np
from scipy.ndimage import gaussian_filter1d

from app.models.geometry import RacingLineData, TrackData


def _point_array(points: list[tuple[float, float]]) -> np.ndarray:
    return np.asarray(points, dtype=np.float64)


def _estimate_curvature(points: np.ndarray) -> np.ndarray:
    prev_points = np.roll(points, 1, axis=0)
    next_points = np.roll(points, -1, axis=0)
    tangent = next_points - prev_points
    accel = next_points - 2 * points + prev_points
    numerator = tangent[:, 0] * accel[:, 1] - tangent[:, 1] * accel[:, 0]
    denominator = np.power(np.sum(tangent * tangent, axis=1), 1.5)
    denominator = np.where(denominator < 1e-6, 1e-6, denominator)
    return numerator / denominator


def generate_racing_line(track_data: TrackData) -> RacingLineData:
    outer = _point_array(track_data.outer_boundary_points)
    inner = _point_array(track_data.inner_boundary_points)
    center = _point_array(track_data.centerline_points)

    tangent = np.roll(center, -1, axis=0) - np.roll(center, 1, axis=0)
    tangent_norm = np.linalg.norm(tangent, axis=1, keepdims=True)
    tangent_norm = np.where(tangent_norm < 1e-6, 1.0, tangent_norm)
    tangent_unit = tangent / tangent_norm
    normal_unit = np.column_stack([-tangent_unit[:, 1], tangent_unit[:, 0]])

    curvature = gaussian_filter1d(_estimate_curvature(center), sigma=4, mode="wrap")
    curvature_scale = np.max(np.abs(curvature)) or 1.0
    curvature_normalized = curvature / curvature_scale
    lookahead = gaussian_filter1d(curvature_normalized, sigma=12, mode="wrap")

    width_profile = np.linalg.norm(outer - inner, axis=1)
    signed_shift = -0.35 * width_profile * lookahead
    line = center + normal_unit * signed_shift[:, None]

    inside_inner = np.linalg.norm(line - inner, axis=1)
    inside_outer = np.linalg.norm(line - outer, axis=1)
    crossing = inside_inner < 3.0
    line[crossing] = center[crossing] + (line[crossing] - center[crossing]) * 0.5
    crossing = inside_outer < 3.0
    line[crossing] = center[crossing] + (line[crossing] - center[crossing]) * 0.5

    line = gaussian_filter1d(line, sigma=2, axis=0, mode="wrap")
    segment_lengths = np.linalg.norm(np.roll(line, -1, axis=0) - line, axis=1)
    lap_length = float(np.sum(segment_lengths))

    speed_profile = 1.0 / (1.0 + np.abs(curvature_normalized) * 2.5)
    apex_indices = np.argsort(np.abs(curvature))[- min(6, len(curvature)) :]
    apex_indices = np.sort(apex_indices)

    return RacingLineData(
        line_points=[(float(x), float(y)) for x, y in line],
        lap_length=lap_length,
        apex_points=[(float(line[index][0]), float(line[index][1])) for index in apex_indices],
        key_entry_points=[(float(line[(index - 6) % len(line)][0]), float(line[(index - 6) % len(line)][1])) for index in apex_indices],
        key_exit_points=[(float(line[(index + 6) % len(line)][0]), float(line[(index + 6) % len(line)][1])) for index in apex_indices],
        speed_profile=[float(speed) for speed in speed_profile],
    )
