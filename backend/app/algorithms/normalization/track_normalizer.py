from __future__ import annotations

import numpy as np
from typing import Optional

from app.core.config import CANVAS_MARGIN, CANVAS_SIZE
from app.models.geometry import TrackData


def _signed_area(points: np.ndarray) -> float:
    shifted = np.roll(points, -1, axis=0)
    return 0.5 * float(np.sum(points[:, 0] * shifted[:, 1] - shifted[:, 0] * points[:, 1]))


def _align_boundaries(outer_boundary: np.ndarray, inner_boundary: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    aligned_outer = outer_boundary.astype(np.float64, copy=False)
    aligned_inner = inner_boundary.astype(np.float64, copy=False)

    if _signed_area(aligned_outer) * _signed_area(aligned_inner) < 0:
        aligned_inner = aligned_inner[::-1]

    distances = np.empty(len(aligned_inner), dtype=np.float64)
    for shift in range(len(aligned_inner)):
        candidate = np.roll(aligned_inner, shift, axis=0)
        distances[shift] = np.mean(np.linalg.norm(aligned_outer - candidate, axis=1))

    best_shift = int(np.argmin(distances))
    aligned_inner = np.roll(aligned_inner, best_shift, axis=0)
    return aligned_outer, aligned_inner


def _normalize_points(*point_sets: np.ndarray) -> list[np.ndarray]:
    all_points = np.vstack(point_sets)
    min_xy = all_points.min(axis=0)
    max_xy = all_points.max(axis=0)
    span = np.maximum(max_xy - min_xy, 1.0)
    drawable = CANVAS_SIZE - 2 * CANVAS_MARGIN
    scale = min(drawable / span[0], drawable / span[1])
    normalized_sets: list[np.ndarray] = []
    for points in point_sets:
        normalized = (points - min_xy) * scale + CANVAS_MARGIN
        normalized_sets.append(normalized)
    return normalized_sets


def build_track_data(
    task_id: str,
    outer_boundary: np.ndarray,
    inner_boundary: np.ndarray,
    start_point: tuple[float, float],
    direction: str,
    arrow_angle_degrees: Optional[float],
) -> TrackData:
    outer_boundary, inner_boundary = _align_boundaries(outer_boundary, inner_boundary)
    centerline = 0.5 * (outer_boundary + inner_boundary)
    width_profile = np.linalg.norm(outer_boundary - inner_boundary, axis=1)
    norm_outer, norm_inner, norm_center, norm_start = _normalize_points(
        outer_boundary,
        inner_boundary,
        centerline,
        np.array([start_point], dtype=np.float64),
    )

    curvature = _estimate_curvature(norm_center)
    corner_segments = _extract_corner_segments(curvature)

    return TrackData(
        track_id=task_id,
        width=CANVAS_SIZE,
        height=CANVAS_SIZE,
        outer_boundary_points=[(float(x), float(y)) for x, y in norm_outer],
        inner_boundary_points=[(float(x), float(y)) for x, y in norm_inner],
        centerline_points=[(float(x), float(y)) for x, y in norm_center],
        width_profile=[float(width) for width in width_profile],
        start_point=(float(norm_start[0][0]), float(norm_start[0][1])),
        direction=direction,
        arrow_angle_degrees=arrow_angle_degrees,
        corner_segments=corner_segments,
    )


def _estimate_curvature(points: np.ndarray) -> np.ndarray:
    prev_points = np.roll(points, 1, axis=0)
    next_points = np.roll(points, -1, axis=0)
    tangent = next_points - prev_points
    accel = next_points - 2 * points + prev_points
    numerator = tangent[:, 0] * accel[:, 1] - tangent[:, 1] * accel[:, 0]
    denominator = np.power(np.sum(tangent * tangent, axis=1), 1.5)
    denominator = np.where(denominator < 1e-6, 1e-6, denominator)
    return numerator / denominator


def _extract_corner_segments(curvature: np.ndarray) -> list[dict[str, int | float]]:
    mask = np.abs(curvature) > np.quantile(np.abs(curvature), 0.7)
    segments: list[dict[str, int | float]] = []
    start = None
    for index, active in enumerate(mask.tolist() + [False]):
        if active and start is None:
            start = index
        elif not active and start is not None:
            end = index - 1
            intensity = float(np.max(np.abs(curvature[start : end + 1])))
            segments.append({"start_index": start, "end_index": end, "intensity": intensity})
            start = None
    return segments
