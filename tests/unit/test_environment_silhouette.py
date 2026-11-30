import unittest

from game.environment_silhouette import darkness, playable_space, silhouette_mesh, subtract_openings
from game.layered_environment import _case_mesh


def contains(rects, x, y):
    return any(l < x < r and b < y < t for l, b, r, t in rects)


class EnvironmentSilhouetteTests(unittest.TestCase):
    def test_case_fragments_share_lighting_vertices_at_step_seams(self):
        openings = ((20, 40, 500, 200), (400, 200, 750, 500))
        vertices, indices = _case_mesh(openings, 0, 0, 0, 0)
        points = {(x,y) for x,y,_,_ in vertices}
        # 조각 공유변 중간에 한쪽만 갖는 정점이 있으면 조명 보간이 달라진다.
        for i in range(0,len(indices),3):
            triangle = [vertices[indices[i+j]][:2] for j in range(3)]
            for (x,y),(a,b) in zip(triangle,triangle[1:]+triangle[:1]):
                if x == a:
                    self.assertFalse(any(px == x and min(y,b)<py<max(y,b) for px,py in points))
                elif y == b:
                    self.assertFalse(any(py == y and min(x,a)<px<max(x,a) for px,py in points))

    def test_overlapping_solids_and_door_openings_keep_exact_playable_union(self):
        rooms = ((0, 0, 500, 400), (500, 120, 560, 230))
        solids = ((0, 0, 260, 100), (200, 0, 400, 190), (0, 340, 500, 400))
        openings = playable_space(rooms, solids)
        filled = subtract_openings((-40, -40, 600, 440), openings)
        for x in range(-39, 600, 13):
            for y in range(-39, 440, 17):
                px, py = x+.3, y+.7
                expected_open = contains(rooms, px, py) and not contains(solids, px, py)
                self.assertEqual(contains(filled, px, py), not expected_open)

    def test_no_mesh_triangle_crosses_passage_or_doorway(self):
        openings = ((0.5, 50.25, 220.5, 180.75), (220.5, 85.5, 320.25, 132.5))
        points, indices = silhouette_mesh(openings, (-48, 0, 384, 240))
        for i in range(0, len(indices), 3):
            triangle = [points[indices[i+j]] for j in range(3)]
            for a, b, c in ((1/3, 1/3, 1/3), (.8, .1, .1), (.1, .8, .1), (.1, .1, .8)):
                x = sum(point[0]*weight for point, weight in zip(triangle, (a, b, c)))
                y = sum(point[1]*weight for point, weight in zip(triangle, (a, b, c)))
                self.assertFalse(contains(openings, x, y))

    def test_shared_block_seams_do_not_restart_shadow(self):
        room = ((0, 0, 1000, 600),)
        whole = playable_space(room, ((0, 0, 1000, 300),))
        split = playable_space(room, ((0, 0, 500, 300), (500, 0, 1000, 300)))
        for x in range(300, 700, 19):
            for y in range(0, 300, 17):
                self.assertEqual(darkness(x, y, whole), darkness(x, y, split))

    def test_flat_contact_stays_visible_and_deep_body_is_opaque(self):
        openings = ((-2000, 0, 2000, 1000),)
        for x in (-500, 0, 500):
            self.assertEqual(darkness(x, -5, openings), 0)
            self.assertEqual(darkness(x, -300, openings), 255)
        # 넓은 단면의 암부는 모든 블록에 같은 사각 띠로 반복되지 않는다.
        self.assertGreater(len({darkness(x, -70, openings) for x in range(-500, 501, 50)}), 4)

    def test_camera_reuses_world_mesh(self):
        openings = ((0, 0, 500, 400),)
        first = silhouette_mesh(openings, (0, -384, 384, 0))
        self.assertIs(first, silhouette_mesh(openings, (0, -384, 384, 0)))

    def test_chunk_optimization_preserves_field_and_drops_unused_vertices(self):
        openings = ((-800, 0, 200, 900), (200, 140, 1500, 900), (4000, 0, 4500, 900))
        points, indices = silhouette_mesh(openings, (0, -192, 384, 192))
        self.assertEqual(set(indices), set(range(len(points))))
        for x, y, alpha in points:
            self.assertEqual(alpha, darkness(x, y, openings))


if __name__ == '__main__':
    unittest.main()
