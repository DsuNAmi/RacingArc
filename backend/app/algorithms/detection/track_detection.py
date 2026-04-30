from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

import cv2
import numpy as np
from scipy.interpolate import splprep, splev

from app.algorithms.validation.image_validation import ValidatedImage, ValidationError


@dataclass
class DetectionResult:
    outer_boundary: np.ndarray
    inner_boundary: np.ndarray
    start_point: tuple[float, float]
    direction: str
    arrow_angle_degrees: Optional[float]


def _resample_closed_contour(contour: np.ndarray, samples: int = 256) -> np.ndarray:
    contour = contour[:, 0, :].astype(np.float64)
    if len(contour) < 8:
        raise ValidationError("赛道边界识别失败，轮廓点过少。")
    contour = np.vstack([contour, contour[0]])
    distances = np.linalg.norm(np.diff(contour, axis=0), axis=1)
    cumulative = np.concatenate([[0.0], np.cumsum(distances)])
    total_length = cumulative[-1]
    if total_length <= 1.0:
        raise ValidationError("赛道边界识别失败，轮廓长度异常。")
    positions = np.linspace(0, total_length, samples, endpoint=False)
    x = np.interp(positions, cumulative, contour[:, 0])
    y = np.interp(positions, cumulative, contour[:, 1])
    return np.column_stack([x, y])


def _smooth_closed(points: np.ndarray, smoothing: float = 4.0) -> np.ndarray:
    x = np.r_[points[:, 0], points[0, 0]]
    y = np.r_[points[:, 1], points[0, 1]]
    tck, _ = splprep([x, y], s=smoothing, per=True)
    u_new = np.linspace(0.0, 1.0, len(points), endpoint=False)
    smoothed = splev(u_new, tck)
    return np.column_stack(smoothed)


def _polygon_signed_area(points: np.ndarray) -> float:
    shifted = np.roll(points, -1, axis=0)
    return 0.5 * float(np.sum(points[:, 0] * shifted[:, 1] - shifted[:, 0] * points[:, 1]))


def _detect_start_marker(image: np.ndarray, centerline: np.ndarray) -> Tuple[Tuple[float, float], Optional[float]]:
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

    green_mask = cv2.inRange(hsv, np.array([35, 60, 40]), np.array([95, 255, 255]))
    red_mask_1 = cv2.inRange(hsv, np.array([0, 70, 50]), np.array([10, 255, 255]))
    red_mask_2 = cv2.inRange(hsv, np.array([170, 70, 50]), np.array([180, 255, 255]))
    red_mask = cv2.bitwise_or(red_mask_1, red_mask_2)

    start_point = tuple(centerline[0])
    arrow_angle = None

    green_points = cv2.findNonZero(green_mask)
    if green_points is not None and len(green_points) > 10:
        point = green_points.reshape(-1, 2).mean(axis=0)
        start_point = (float(point[0]), float(point[1]))

    red_points = cv2.findNonZero(red_mask)
    if red_points is not None and len(red_points) > 20:
        samples = red_points.reshape(-1, 2).astype(np.float64)
        mean, eigenvectors = cv2.PCACompute(samples, mean=None, maxComponents=2)
        direction_vector = eigenvectors[0]
        arrow_angle = float(np.degrees(np.arctan2(direction_vector[1], direction_vector[0])))

    if green_points is None:
        candidate_index = int(np.argmax(centerline[:, 1]))
        start_point = tuple(centerline[candidate_index])

    return (float(start_point[0]), float(start_point[1])), arrow_angle


def detect_track(validated_image: ValidatedImage) -> DetectionResult:
    gray = validated_image.gray_image
    blurred = cv2.GaussianBlur(gray, (7, 7), 0)
    _, otsu_mask = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    if np.mean(otsu_mask) > 127:
        otsu_mask = cv2.bitwise_not(otsu_mask)

    kernel = np.ones((7, 7), np.uint8)
    closed = cv2.morphologyEx(otsu_mask, cv2.MORPH_CLOSE, kernel, iterations=2)
    contours, hierarchy = cv2.findContours(closed, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)

    if not contours or hierarchy is None:
        raise ValidationError("赛道边界识别失败，未检测到有效轮廓。")

    hierarchy = hierarchy[0]
    best_outer_index = None
    best_area = 0.0
    best_inner_index = None

    for index, contour in enumerate(contours):
        child_index = hierarchy[index][2]
        area = cv2.contourArea(contour)
        if child_index != -1 and area > best_area:
            best_outer_index = index
            best_area = area
            best_inner_index = child_index

    if best_outer_index is None or best_inner_index is None:
        raise ValidationError("未识别到完整的赛道内外边界，请上传边界更清晰的闭环赛道图。")

    outer_boundary = _smooth_closed(_resample_closed_contour(contours[best_outer_index]))
    inner_boundary = _smooth_closed(_resample_closed_contour(contours[best_inner_index]))

    if len(outer_boundary) != len(inner_boundary):
        raise ValidationError("赛道边界标准化失败，内外边界采样不一致。")

    centerline = 0.5 * (outer_boundary + inner_boundary)
    widths = np.linalg.norm(outer_boundary - inner_boundary, axis=1)
    if float(np.min(widths)) <= 3.0:
        raise ValidationError("赛道宽度异常，无法生成稳定的理论行车线。")

    start_point, arrow_angle = _detect_start_marker(validated_image.bgr_image, centerline)
    signed_area = _polygon_signed_area(centerline)
    direction = "clockwise" if signed_area < 0 else "counterclockwise"

    return DetectionResult(
        outer_boundary=outer_boundary,
        inner_boundary=inner_boundary,
        start_point=start_point,
        direction=direction,
        arrow_angle_degrees=arrow_angle,
    )
