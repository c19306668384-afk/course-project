"""D435 depth sampling and pinhole-camera deprojection helpers."""

import math

import cv2
import numpy as np


def sample_depth_m(depth_image_m, u, v, radius_px=2,
                   min_depth_m=0.12, max_depth_m=1.50, min_samples=1):
    """Return the median valid depth near pixel (u, v), in meters.

    D435 depth holes commonly affect a single pixel, so sample a small square
    centered on the detected pixel and use its median. Zero, NaN, infinity,
    and out-of-range values are invalid. Raise ValueError if the whole patch is
    invalid rather than producing a fake 3D point.
    """
    if depth_image_m.ndim != 2:
        raise ValueError('depth image must be a single-channel array')
    if radius_px < 0:
        raise ValueError('depth sample radius must not be negative')
    if min_samples < 1:
        raise ValueError('minimum valid depth sample count must be at least 1')
    if not (0 <= u < depth_image_m.shape[1] and
            0 <= v < depth_image_m.shape[0]):
        raise ValueError('pixel ({}, {}) is outside the depth image'.format(u, v))

    x0 = max(0, u - radius_px)
    x1 = min(depth_image_m.shape[1], u + radius_px + 1)
    y0 = max(0, v - radius_px)
    y1 = min(depth_image_m.shape[0], v + radius_px + 1)
    patch = depth_image_m[y0:y1, x0:x1]
    valid = patch[
        np.isfinite(patch) &
        (patch >= min_depth_m) &
        (patch <= max_depth_m)]
    if valid.size < min_samples:
        raise ValueError(
            'only {} valid depth samples near pixel ({}, {}); need at least {} '
            '(depth may be zero or out of range)'.format(
                valid.size, u, v, min_samples))
    return float(np.median(valid))


def sample_depth_in_contour(depth_image_m, contour, min_depth_m=0.12,
                            max_depth_m=1.50, min_samples=5,
                            trim_fraction=0.15):
    """Sample D435 depth robustly inside a detected color contour.

    D435 depth values on glossy cube surfaces often mix a few reflective
    outliers with the true surface depth. Sampling only at the contour centroid
    risks picking a reflective pixel. This function builds a filled mask from
    the contour, collects every valid depth sample on the cube's visible face,
    trims the most extreme outliers, and returns the robust truncated mean.

    ``trim_fraction`` drops both the lowest and highest ``trim_fraction``
    quantiles before averaging. The default 15% per side keeps the estimate
    stable even when up to 30% of the cube surface is corrupted by reflections.
    """
    if depth_image_m.ndim != 2:
        raise ValueError('depth image must be a single-channel array')
    if min_samples < 1:
        raise ValueError('minimum valid depth sample count must be at least 1')
    if not 0.0 <= trim_fraction < 0.5:
        raise ValueError('trim_fraction must be in [0, 0.5)')

    h, w = depth_image_m.shape[:2]
    mask = np.zeros((h, w), dtype=np.uint8)
    cv2.fillPoly(mask, [contour], 1)
    ys, xs = np.where(mask > 0)
    if xs.size == 0:
        raise ValueError('contour mask is empty')

    valid = depth_image_m[ys, xs]
    valid = valid[
        np.isfinite(valid) &
        (valid >= min_depth_m) &
        (valid <= max_depth_m)]
    if valid.size < min_samples:
        raise ValueError(
            'only {} valid depth samples inside the contour; need at least {} '
            '(glossy cube surface may have caused reflections)'.format(
                valid.size, min_samples))

    if trim_fraction > 0.0 and valid.size >= min_samples * 3:
        trimmed = np.percentile(valid, [trim_fraction * 100,
                                        (1.0 - trim_fraction) * 100])
        valid = valid[(valid >= trimmed[0]) & (valid <= trimmed[1])]
        if valid.size < min_samples:
            raise ValueError(
                'trimming removed too many valid depth samples inside the '
                'contour; remaining={}, need at least {}'.format(
                    valid.size, min_samples))

    return float(np.mean(valid))


def deproject_pixel(u, v, depth_m, camera_matrix, distortion_coefficients=None):
    """Convert a pixel and metric depth to XYZ in the camera optical frame.

    The camera matrix K contains fx, fy, cx, and cy. With Z pointing forward,
    X points right and Y points down:
      X = (u - cx) * Z / fx
      Y = (v - cy) * Z / fy
      Z = measured depth
    """
    if len(camera_matrix) != 9:
        raise ValueError('camera matrix K must contain nine values')
    camera_matrix = np.asarray(camera_matrix, dtype=np.float64).reshape(3, 3)
    fx, fy = float(camera_matrix[0, 0]), float(camera_matrix[1, 1])
    cx, cy = float(camera_matrix[0, 2]), float(camera_matrix[1, 2])
    if not all(math.isfinite(value) for value in (fx, fy, cx, cy, depth_m)):
        raise ValueError('depth and camera intrinsics must be finite')
    if fx <= 0 or fy <= 0:
        raise ValueError('camera focal lengths fx and fy must be positive')
    if depth_m <= 0:
        raise ValueError('depth must be greater than zero')

    z = float(depth_m)
    if distortion_coefficients is not None and len(distortion_coefficients):
        # CameraInfo describes the raw color stream. Undistort the measured
        # pixel first, so the pinhole projection is not biased by lens distortion.
        pixel = np.array([[[float(u), float(v)]]], dtype=np.float64)
        normalized = cv2.undistortPoints(
            pixel, camera_matrix,
            np.asarray(distortion_coefficients, dtype=np.float64))
        x = float(normalized[0, 0, 0]) * z
        y = float(normalized[0, 0, 1]) * z
    else:
        x = (float(u) - cx) * z / fx
        y = (float(v) - cy) * z / fy
    return x, y, z
