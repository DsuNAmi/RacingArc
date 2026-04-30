from __future__ import annotations

import numpy as np

from app.algorithms.normalization.track_normalizer import build_track_data
from app.algorithms.normalization.track_normalizer import _estimate_curvature
from app.algorithms.racing_line.line_optimizer import generate_racing_line
from app.models.geometry import TrackData


def _build_track() -> TrackData:
    angles = np.linspace(0, 2 * np.pi, 128, endpoint=False)
    outer = np.column_stack([600 + 280 * np.cos(angles), 600 + 200 * np.sin(angles)])
    inner = np.column_stack([600 + 180 * np.cos(angles), 600 + 100 * np.sin(angles)])
    center = 0.5 * (outer + inner)
    width_profile = np.linalg.norm(outer - inner, axis=1)
    return TrackData(
        track_id="demo",
        width=1200,
        height=1200,
        outer_boundary_points=[tuple(point) for point in outer],
        inner_boundary_points=[tuple(point) for point in inner],
        centerline_points=[tuple(point) for point in center],
        width_profile=width_profile.tolist(),
        start_point=tuple(center[0]),
        direction="counterclockwise",
        corner_segments=[],
    )


def test_curvature_estimate_returns_closed_profile() -> None:
    track = _build_track()
    curvature = _estimate_curvature(np.asarray(track.centerline_points))
    assert curvature.shape[0] == len(track.centerline_points)
    assert np.isfinite(curvature).all()


def test_generate_racing_line_stays_closed() -> None:
    racing_line = generate_racing_line(_build_track())
    assert len(racing_line.line_points) == 128
    assert racing_line.lap_length > 0
    assert len(racing_line.speed_profile) == 128


def test_build_track_data_aligns_reversed_shifted_boundaries() -> None:
    angles = np.linspace(0, 2 * np.pi, 128, endpoint=False)
    outer = np.column_stack([400 + 220 * np.cos(angles), 400 + 160 * np.sin(angles)])
    inner = np.column_stack([400 + 140 * np.cos(angles), 400 + 80 * np.sin(angles)])
    misaligned_inner = np.roll(inner[::-1], 19, axis=0)

    track = build_track_data(
        task_id="alignment",
        outer_boundary=outer,
        inner_boundary=misaligned_inner,
        start_point=(400.0, 560.0),
        direction="counterclockwise",
        arrow_angle_degrees=None,
    )

    center = np.asarray(track.centerline_points)
    widths = np.asarray(track.width_profile)

    assert np.all(np.isfinite(center))
    assert widths.min() > 70.0
    assert widths.max() < 90.0
    assert np.ptp(center[:, 0]) > 250.0
    assert np.ptp(center[:, 1]) > 150.0
