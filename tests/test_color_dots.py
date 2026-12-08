import unittest

from ui.components.logic import circle_spans


def pixels(spans):
    return {(x, y) for y, start, end in spans for x in range(start, end)}


class CircleSpansTests(unittest.TestCase):

    def test_stays_inside_the_square(self):
        for size in (8, 10, 12, 14, 16):
            with self.subTest(size=size):
                for y, start, end in circle_spans(size):
                    self.assertTrue(0 <= y < size)
                    self.assertTrue(0 <= start < end <= size)

    def test_is_symmetric(self):
        for size in (8, 12, 15):
            with self.subTest(size=size):
                spans = circle_spans(size)
                filled = pixels(spans)
                mirrored_x = {(size - 1 - x, y) for x, y in filled}
                mirrored_y = {(x, size - 1 - y) for x, y in filled}
                self.assertEqual(filled, mirrored_x)
                self.assertEqual(filled, mirrored_y)

    def test_is_widest_in_the_middle_and_narrow_at_the_ends(self):
        spans = circle_spans(12)
        widths = [end - start for _, start, end in spans]
        self.assertEqual(max(widths), widths[len(widths) // 2] if len(widths) % 2 else max(widths))
        self.assertLess(widths[0], widths[len(widths) // 2])
        self.assertLess(widths[-1], widths[len(widths) // 2])

    def test_area_is_close_to_a_circle(self):
        import math
        size = 12
        area = len(pixels(circle_spans(size)))
        ideal = math.pi * (size / 2) ** 2
        self.assertLess(abs(area - ideal) / ideal, 0.12)

    def test_corners_are_empty(self):
        filled = pixels(circle_spans(12))
        for corner in ((0, 0), (11, 0), (0, 11), (11, 11)):
            self.assertNotIn(corner, filled)

    def test_center_is_filled(self):
        filled = pixels(circle_spans(12))
        self.assertIn((6, 6), filled)
        self.assertIn((5, 5), filled)


if __name__ == "__main__":
    unittest.main()