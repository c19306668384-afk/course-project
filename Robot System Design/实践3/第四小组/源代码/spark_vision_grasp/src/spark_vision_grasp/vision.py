"""OpenCV HSV segmentation for the three task-book cube colors.

OpenCV stores 8-bit HSV hue in [0, 179] (not [0, 360]); saturation and value
are in [0, 255]. Red crosses the hue wrap-around, so its normal configuration
uses two ranges, one near hue 0 and one near hue 179. Tune the ranges against
the camera's actual lighting; see the package README for the repeatable steps.
"""

import cv2
import numpy as np


def find_color_contours(hsv_image, hsv_ranges, min_contour_area):
    """Return every sufficiently large color contour with its pixel center.

    Each result is a dictionary containing ``color``, ``u``, ``v``,
    ``area_px``, and the OpenCV contour. Returning every contour (rather than
    only the largest one) allows the caller to report all visible targets and
    lets the grasp controller separately choose its best candidate.

    Threshold tuning: inspect the live mask and sample cube pixels after
    ``cv2.cvtColor(..., cv2.COLOR_BGR2HSV)``. Widen H just enough to cover the
    observed hue spread; lower the S or V minimum only when cube pixels are
    missing, since doing so also admits more gray/dark background. Red needs
    two H ranges around 0/179. Finally tune ``min_contour_area`` to remove
    small leftover blobs without discarding cubes at the farthest test range.
    """
    kernel = np.ones((3, 3), dtype=np.uint8)
    found = []
    for color, ranges in hsv_ranges.items():
        mask = np.zeros(hsv_image.shape[:2], dtype=np.uint8)
        for lower, upper in ranges:
            mask = cv2.bitwise_or(mask, cv2.inRange(hsv_image, lower, upper))

        # Opening removes isolated bright pixels. Closing fills small holes
        # inside a cube mask. The 3x3 kernel is intentionally conservative so
        # that these operations do not erase small or distant cubes.
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        contours = cv2.findContours(
            mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[-2]
        for contour in contours:
            # Area is measured in square pixels. Filtering tiny contours after
            # morphology catches residual sensor noise without hiding cubes.
            area_px = float(cv2.contourArea(contour))
            if area_px < min_contour_area:
                continue
            moments = cv2.moments(contour)
            if moments['m00'] <= 0:
                continue
            moment_u = float(moments['m10'] / moments['m00'])
            moment_v = float(moments['m01'] / moments['m00'])
            x, y, w_bbox, h_bbox = cv2.boundingRect(contour)
            found.append({
                'color': color,
                'u': int(moment_u),
                'v': int(moment_v),
                'area_px': area_px,
                'contour': contour,
                'bbox': (x, y, w_bbox, h_bbox),
                'bbox_center_u': float(x + w_bbox / 2.0),
                'bbox_center_v': float(y + h_bbox / 2.0),
            })
    return sorted(found, key=lambda item: (
        item['color'], item['u'], item['v']))
