from __future__ import annotations

from pathlib import Path

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from app.models.geometry import RacingLineData, TrackData


BACKGROUND = "#f4f0e8"
ASPHALT = "#273043"
INFIELD = "#d8e2cf"
LINE_COLOR = "#d1495b"
START_COLOR = "#2a9d8f"
ARROW_COLOR = "#1d3557"


def _draw_track_base(track_data: TrackData) -> Image.Image:
    image = Image.new("RGB", (track_data.width, track_data.height), BACKGROUND)
    draw = ImageDraw.Draw(image)
    outer = [tuple(point) for point in track_data.outer_boundary_points]
    inner = [tuple(point) for point in track_data.inner_boundary_points]
    draw.polygon(outer, fill=ASPHALT)
    draw.polygon(inner, fill=INFIELD)
    draw.line(outer + [outer[0]], fill="#f6f7eb", width=6)
    draw.line(inner + [inner[0]], fill="#f6f7eb", width=4)

    start = track_data.start_point
    radius = 12
    draw.ellipse((start[0] - radius, start[1] - radius, start[0] + radius, start[1] + radius), fill=START_COLOR)

    center = np.asarray(track_data.centerline_points)
    idx = int(np.argmin(np.linalg.norm(center - np.asarray(start), axis=1)))
    next_point = center[(idx + 6) % len(center)]
    _draw_arrow(draw, start, tuple(next_point), ARROW_COLOR, width=8)

    font = ImageFont.load_default()
    draw.text((40, 32), "RacingArc Theoretical Line", fill=ARROW_COLOR, font=font)
    return image


def _draw_arrow(draw: ImageDraw.ImageDraw, start: tuple[float, float], end: tuple[float, float], color: str, width: int) -> None:
    draw.line([start, end], fill=color, width=width)
    direction = np.asarray(end) - np.asarray(start)
    norm = np.linalg.norm(direction) or 1.0
    unit = direction / norm
    left = np.array([-unit[1], unit[0]])
    tip = np.asarray(end)
    base = tip - unit * 24
    p1 = tip
    p2 = base + left * 10
    p3 = base - left * 10
    draw.polygon([tuple(p1), tuple(p2), tuple(p3)], fill=color)


def render_normalized_track(track_data: TrackData, output_path: Path) -> Path:
    image = _draw_track_base(track_data)
    image.save(output_path)
    return output_path


def render_static_result(track_data: TrackData, racing_line: RacingLineData, output_path: Path) -> Path:
    image = _draw_track_base(track_data)
    draw = ImageDraw.Draw(image)
    line_points = [tuple(point) for point in racing_line.line_points]
    draw.line(line_points + [line_points[0]], fill=LINE_COLOR, width=8, joint="curve")

    for apex in racing_line.apex_points:
        radius = 8
        draw.ellipse((apex[0] - radius, apex[1] - radius, apex[0] + radius, apex[1] + radius), fill="#f77f00")

    image.save(output_path)
    return output_path


def render_animation(track_data: TrackData, racing_line: RacingLineData, output_path: Path) -> Path:
    base = render_static_result(track_data, racing_line, output_path.with_suffix(".png"))
    base_image = Image.open(base).convert("RGB")
    line = np.asarray(racing_line.line_points)
    frame_count = min(max(len(line) // 3, 60), 120)
    sample_indices = np.linspace(0, len(line) - 1, frame_count, dtype=int)
    frames: list[np.ndarray] = []

    font = ImageFont.load_default()
    for progress_index, line_index in enumerate(sample_indices, start=1):
        frame = base_image.copy()
        draw = ImageDraw.Draw(frame)
        point = line[line_index]
        radius = 15
        draw.ellipse((point[0] - radius, point[1] - radius, point[0] + radius, point[1] + radius), fill="#264653")
        progress = int(progress_index / len(sample_indices) * 100)
        draw.rounded_rectangle((track_data.width - 220, 26, track_data.width - 26, 72), radius=14, fill="#ffffff")
        draw.text((track_data.width - 200, 40), f"Lap Preview {progress}%", fill="#111111", font=font)
        frames.append(np.asarray(frame))

    imageio.mimsave(output_path, frames, duration=0.06, loop=0)
    return output_path
