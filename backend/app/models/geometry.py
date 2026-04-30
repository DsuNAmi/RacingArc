from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


Point = tuple[float, float]


class CornerSegment(BaseModel):
    start_index: int
    end_index: int
    intensity: float


class TrackData(BaseModel):
    track_id: str
    width: int
    height: int
    outer_boundary_points: list[Point]
    inner_boundary_points: list[Point]
    centerline_points: list[Point]
    width_profile: list[float] = Field(default_factory=list)
    start_point: Point
    direction: Literal["clockwise", "counterclockwise"]
    arrow_angle_degrees: Optional[float] = None
    corner_segments: list[CornerSegment] = Field(default_factory=list)


class RacingLineData(BaseModel):
    line_points: list[Point]
    lap_length: float
    apex_points: list[Point] = Field(default_factory=list)
    key_entry_points: list[Point] = Field(default_factory=list)
    key_exit_points: list[Point] = Field(default_factory=list)
    speed_profile: list[float] = Field(default_factory=list)
