from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from app.core.config import MIN_IMAGE_DIMENSION, SUPPORTED_EXTENSIONS


class ValidationError(Exception):
    pass


@dataclass
class ValidatedImage:
    bgr_image: np.ndarray
    gray_image: np.ndarray
    height: int
    width: int


def validate_image_file(file_path: Path) -> ValidatedImage:
    extension = file_path.suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise ValidationError("文件格式不支持，请上传 PNG、JPG、JPEG 或 WEBP 图片。")

    image = cv2.imread(str(file_path), cv2.IMREAD_COLOR)
    if image is None:
        raise ValidationError("图片无法读取，请确认文件未损坏。")

    height, width = image.shape[:2]
    if min(height, width) < MIN_IMAGE_DIMENSION:
        raise ValidationError("图片尺寸过小，请上传至少 256x256 的赛道图。")

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    contrast = float(gray.std())
    if contrast < 12.0:
        raise ValidationError("图片清晰度或对比度不足，无法稳定识别赛道边界。")

    return ValidatedImage(
        bgr_image=image,
        gray_image=gray,
        height=height,
        width=width,
    )
