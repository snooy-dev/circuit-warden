import unittest
from math import sqrt

from game.terrain_contours import Bevel, bevels, carve


def contains(rects, x, y):
    return any(l <= x < r and b <= y < t for l, b, r, t in rects)


class TerrainContourTests(unittest.TestCase):
    def test_fractional_map_dimensions_stay_inside_corner_bounds(self):
        corner = Bevel(.5, 20.25, 1, -1, 12.5, 7.5)
        self.assertEqual(len(corner.cuts), 8)
        for l, b, r, t in corner.cuts:
            self.assertGreaterEqual(l, corner.bounds[0])
            self.assertGreaterEqual(b, corner.bounds[1])
            self.assertLessEqual(r, corner.bounds[2])
            self.assertLessEqual(t, corner.bounds[3])
            self.assertTrue(0 < t-b <= 1)

    def test_round_corner_follows_quarter_ellipse_in_all_orientations(self):
        for sx in (-1, 1):
            for sy in (-1, 1):
                corner = Bevel(100, 100, sx, sy, 24, 18)
                widths = []
                for i, (l, b, r, t) in enumerate(corner.cuts):
                    expected = 24 * (1 - sqrt(1 - (1 - (i + .5) / 18) ** 2))
                    widths.append(r-l)
                    self.assertGreaterEqual(r-l, expected)
                    self.assertLess(r-l-expected, 1)
                    self.assertEqual(t-b, 1)
                    self.assertEqual((b+t)/2, 100+sy*(i+.5))
                    self.assertEqual(l if sx > 0 else r, 100)
                self.assertEqual(widths, sorted(widths, reverse=True))
                # 타원의 중간은 직선 절곡보다 훨씬 덜 깎여 둥근 어깨가 된다.
                self.assertLess(widths[len(widths)//2], 24/4)

    def test_only_exposed_corners_are_beveled(self):
        rects = ((0, 0, 100, 100), (100, 0, 200, 80), (180, 60, 250, 140))
        corners = bevels(rects)
        self.assertEqual({(c.x, c.y) for c in corners},
                         {(0, 0), (0, 100), (100, 100), (200, 0),
                          (180, 140), (250, 60), (250, 140)})
        for corner in corners:
            self.assertGreaterEqual(len(corner.cuts), 3)
            self.assertTrue(all(t - b <= 2 for _, b, _, t in corner.cuts))
            self.assertTrue(all(l < r and b < t for l, b, r, t in corner.cuts))

    def test_protected_lip_and_thin_underside_are_intact(self):
        rect = (0, 0, 200, 40)
        corners = bevels((rect,), protected=((10, 35, 30, 45),))
        self.assertEqual([(c.x, c.y, c.sx, c.sy) for c in corners], [(200, 40, -1, -1)])
        pieces = carve((rect,), corners)
        self.assertTrue(contains(pieces, 199.5, .5))
        self.assertTrue(contains(pieces, 100, 39.5))
        self.assertFalse(contains(pieces, 199.5, 39.5))

    def test_shared_convex_vertex_cuts_all_owners_once(self):
        rects = ((0, 0, 120, 100), (0, 60, 80, 100))
        corners = bevels(rects)
        shared = [c for c in corners if (c.x, c.y) == (0, 100)]
        self.assertEqual(len(shared), 1)
        pieces = carve(rects, shared)
        self.assertFalse(contains(pieces, .5, 99.5))
        self.assertTrue(contains(pieces, 40, 99.5))

    def test_paired_top_keeps_long_flat_and_single_exposed_left_retains_its_size(self):
        rect = (0, 0, 190, 100)
        left, right = (c for c in bevels((rect,)) if c.sy == -1)
        self.assertLess(left.width, right.width)
        self.assertLess(left.height, right.height)
        self.assertGreaterEqual(190 - left.width - right.width, 190 * .8)
        single = next(c for c in bevels((rect,), protected=((185, 95, 195, 105),))
                      if c.sy == -1)
        self.assertEqual((single.width, single.height), (23, 17))
        stacked = bevels((rect, (0, 40, 190, 100)))
        self.assertEqual([c for c in stacked if c.sy == -1], [left, right])

    def test_corner_near_external_junction_is_preserved(self):
        rects = ((0, 0, 200, 100), (8, 100, 50, 130))
        self.assertNotIn((0, 100), {(c.x, c.y) for c in bevels(rects)})

    def test_backed_ceiling_rim_uses_continuous_solid_depth(self):
        rim = (0, 0, 180, 16)
        backing = (0, 16, 180, 140)
        corners = bevels((rim, backing))
        corner = next(c for c in corners if (c.x, c.y) == (0, 0))
        self.assertLessEqual(corner.height, 16)
        self.assertFalse(contains(carve((rim, backing), corners), .5, .5))

    def test_carved_collision_matches_visible_cut_in_overlapping_union(self):
        rects = ((0, 0, 100, 80), (80, 50, 140, 120))
        corners = bevels(rects)
        cuts = tuple(cut for corner in corners for cut in corner.cuts)
        carved = carve(rects, corners)
        for x in range(-1, 142):
            for y in range(-1, 122):
                point = (x + .5, y + .5)
                self.assertEqual(contains(carved, *point),
                                 contains(rects, *point) and not contains(cuts, *point),
                                 point)
