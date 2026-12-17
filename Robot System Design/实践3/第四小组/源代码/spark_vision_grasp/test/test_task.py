import itertools
import unittest

import cv2
import numpy as np

from spark_vision_grasp.task import (
    COLORS,
    POSITIONS,
    pair_orders,
    parse_order,
    parse_vector,
    parse_workspace,
    point_in_base_after_rotation,
)
from spark_vision_grasp.depth import deproject_pixel, sample_depth_m
from spark_vision_grasp.vision import find_color_contours


class TaskParsingTest(unittest.TestCase):
    def test_accepts_all_color_and_position_permutations(self):
        for order in itertools.permutations(COLORS):
            self.assertEqual(parse_order(','.join(order), COLORS, 'color_order'), order)
        for order in itertools.permutations(POSITIONS):
            self.assertEqual(parse_order(order, POSITIONS, 'place_order'), order)
            pos_labels = tuple('pos{}'.format(position) for position in order)
            self.assertEqual(
                parse_order(pos_labels, POSITIONS, 'place_order'), order)
            self.assertEqual(
                parse_order(','.join(pos_labels), POSITIONS, 'place_order'),
                order)

    def test_pairs_each_drawn_color_with_its_drawn_zone(self):
        for color_order in itertools.permutations(COLORS):
            for place_order in itertools.permutations(POSITIONS):
                assignments = pair_orders(color_order, place_order)
                self.assertEqual(
                    assignments,
                    tuple(zip(color_order, place_order)))

        self.assertEqual(
            pair_orders(
                ('blue', 'red', 'green'),
                parse_order(['pos3', 'pos1', 'pos2'], POSITIONS, 'place_order')),
            (('blue', '3'), ('red', '1'), ('green', '2')))

    def test_pair_orders_rejects_mismatched_lengths(self):
        with self.assertRaises(ValueError):
            pair_orders(('blue', 'red'), ('1',))

    def test_rotated_base_coordinates_match_top_view_drop_layout(self):
        zones_initial = {
            '1': (0.09, -0.30, -0.0956),
            '2': (0.00, -0.30, -0.0956),
            '3': (-0.09, -0.30, -0.0956),
        }
        expected_after_right_turn = {
            '1': (0.30, 0.09, -0.0956),
            '2': (0.30, 0.00, -0.0956),
            '3': (0.30, -0.09, -0.0956),
        }
        for position, point in zones_initial.items():
            rotated = point_in_base_after_rotation(point, -90.0)
            for actual, expected in zip(
                    rotated, expected_after_right_turn[position]):
                self.assertAlmostEqual(actual, expected, places=6)
            restored = point_in_base_after_rotation(rotated, 90.0)
            for actual, expected in zip(restored, point):
                self.assertAlmostEqual(actual, expected, places=6)

    def test_rejects_missing_duplicate_and_unknown_items(self):
        for order in ('red,blue', 'red,red,green', 'red,blue,yellow', ''):
            with self.assertRaises(ValueError):
                parse_order(order, COLORS, 'color_order')
        for order in ('pos1,pos2', 'pos1,pos1,pos3', 'pos1,pos2,pos4', ''):
            with self.assertRaises(ValueError):
                parse_order(order, POSITIONS, 'place_order')

    def test_validates_vectors_and_workspace(self):
        self.assertEqual(parse_vector([0, 1, 2], 'point'), (0.0, 1.0, 2.0))
        self.assertEqual(
            parse_workspace({'min': [-1, -1, 0], 'max': [1, 1, 1]}),
            ((-1.0, -1.0, 0.0), (1.0, 1.0, 1.0)))
        with self.assertRaises(ValueError):
            parse_vector([0, None, 2], 'point')
        with self.assertRaises(ValueError):
            parse_workspace({'min': [1, 0, 0], 'max': [1, 1, 1]})

    def test_hsv_recognizes_all_three_cube_colors(self):
        image = np.zeros((160, 240, 3), dtype=np.uint8)
        expected = {
            'red': (40, 80, (0, 0, 255)),
            'blue': (120, 80, (255, 0, 0)),
            'green': (200, 80, (0, 255, 0)),
        }
        for _, (x, y, bgr) in expected.items():
            cv2.rectangle(image, (x - 20, y - 20), (x + 20, y + 20), bgr, -1)
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        ranges = {
            'red': [(np.array([0, 80, 50]), np.array([10, 255, 255])),
                    (np.array([170, 80, 50]), np.array([180, 255, 255]))],
            'blue': [(np.array([90, 70, 40]), np.array([130, 255, 255]))],
            'green': [(np.array([35, 55, 40]), np.array([89, 255, 255]))],
        }
        found = find_color_contours(hsv, ranges, min_contour_area=500)
        self.assertEqual([detection['color'] for detection in found],
                         ['blue', 'green', 'red'])
        detections = {detection['color']: detection for detection in found}
        for color, (x, y, _) in expected.items():
            self.assertLessEqual(abs(detections[color]['u'] - x), 1)
            self.assertLessEqual(abs(detections[color]['v'] - y), 1)
            self.assertGreater(detections[color]['area_px'], 1500)

    def test_returns_each_same_color_object_and_filters_noise(self):
        image = np.zeros((180, 280, 3), dtype=np.uint8)
        cv2.rectangle(image, (20, 30), (70, 80), (0, 0, 255), -1)
        cv2.rectangle(image, (180, 90), (230, 140), (0, 0, 255), -1)
        image[10, 10] = (0, 0, 255)
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        red_ranges = {
            'red': [(np.array([0, 80, 50]), np.array([10, 255, 255])),
                    (np.array([170, 80, 50]), np.array([180, 255, 255]))],
        }
        found = find_color_contours(hsv, red_ranges, min_contour_area=500)
        self.assertEqual(len(found), 2)
        self.assertEqual([(item['u'], item['v']) for item in found],
                         [(45, 55), (205, 115)])
        for item in found:
            self.assertAlmostEqual(item['area_px'], 2500.0, delta=5.0)

    def test_blue_green_hue_boundary_is_not_double_labeled(self):
        hsv = np.zeros((80, 80, 3), dtype=np.uint8)
        hsv[15:65, 15:65] = (90, 255, 255)
        ranges = {
            'blue': [(np.array([90, 70, 40]), np.array([130, 255, 255]))],
            'green': [(np.array([35, 55, 40]), np.array([89, 255, 255]))],
        }
        found = find_color_contours(hsv, ranges, min_contour_area=500)
        self.assertEqual([item['color'] for item in found], ['blue'])

    def test_depth_sampling_and_camera_deprojection(self):
        depth = np.zeros((5, 5), dtype=np.float32)
        depth[1:4, 1:4] = 2.0
        depth[2, 2] = 0.0
        measured = sample_depth_m(
            depth, 2, 2, radius_px=1, min_depth_m=0.1, max_depth_m=3.0)
        self.assertAlmostEqual(measured, 2.0)
        xyz = deproject_pixel(
            360, 280, measured,
            [500.0, 0.0, 320.0, 0.0, 500.0, 240.0, 0.0, 0.0, 1.0])
        self.assertAlmostEqual(xyz[0], 0.16)
        self.assertAlmostEqual(xyz[1], 0.16)
        self.assertAlmostEqual(xyz[2], 2.0)
        distorted_xyz = deproject_pixel(
            360, 280, measured,
            [500.0, 0.0, 320.0, 0.0, 500.0, 240.0, 0.0, 0.0, 1.0],
            [0.0, 0.0, 0.0, 0.0, 0.0])
        for actual, expected in zip(distorted_xyz, xyz):
            self.assertAlmostEqual(actual, expected)

    def test_rejects_depth_patch_with_only_invalid_samples(self):
        with self.assertRaisesRegex(ValueError, 'only 0 valid depth'):
            sample_depth_m(
                np.zeros((5, 5), dtype=np.float32), 2, 2,
                radius_px=1, min_depth_m=0.1, max_depth_m=3.0)
        with self.assertRaisesRegex(ValueError, 'need at least 5'):
            sample_depth_m(
                np.full((5, 5), 2.0, dtype=np.float32), 2, 2,
                radius_px=0, min_depth_m=0.1, max_depth_m=3.0,
                min_samples=5)


if __name__ == '__main__':
    unittest.main()
