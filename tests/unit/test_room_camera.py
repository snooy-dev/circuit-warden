from unittest import TestCase

from game.character import Character
from game.room_camera import ExitView, follow_walls, wall_bounds
from game.service_passage import Mouth


class RoomCameraTests(TestCase):
    def test_joins_touching_parts_and_uses_only_exits_on_local_walls(self):
        parts = ((0, 0, 160, 160), (160, 0, 360, 160), (430, 0, 520, 160))
        exits = (
            ExitView('left', 0, -30, -1, 20, 140, wall_edge=0),
            ExitView('right', 0, 392, 1, 20, 140, wall_edge=360),
            ExitView('other-room-side', 0, 521, 1, 20, 140, wall_edge=520),
        )

        self.assertEqual(wall_bounds(parts, (150, 80), exits), (-30, 0, 392, 160))
        self.assertEqual(wall_bounds(parts, (470, 80), exits), (430, 0, 521, 160))
        self.assertEqual(wall_bounds(parts, (150, 150), exits), (0, 0, 360, 160))

    def test_limits_follow_target_on_both_walls(self):
        bounds = (-10, 0, 210, 120)
        previous = (100, 60)
        half_size = (40, 30)

        self.assertEqual(follow_walls(previous, (0, 60), bounds, half_size, 0.5), (65, 60))
        self.assertEqual(follow_walls(previous, (200, 60), bounds, half_size, 0.5), (135, 60))

    def test_narrow_room_keeps_same_center_near_both_exit_planes(self):
        parts = ((0, 0, 76, 120),)
        exits = (
            ExitView('left', 0, -6, -1, 20, 100, wall_edge=0),
            ExitView('right', 0, 84, 1, 20, 100, wall_edge=76),
        )
        half_size = (50, 30)
        center = (39, 60)

        for position in ((-5, 60), (39, 60), (83, 60)):
            with self.subTest(position=position):
                bounds = wall_bounds(parts, position, exits)
                self.assertEqual(follow_walls(center, position, bounds, half_size, 0.5), center)

    def test_eases_toward_changed_wall_span_at_footprint_seam(self):
        parts = ((0, 0, 100, 100), (80, 100, 180, 200))
        half_size = (80, 20)
        before, after = (90, 99), (90, 101)
        previous = follow_walls(before, before, wall_bounds(parts, before, ()), half_size, 0, snap=True)
        center = follow_walls(previous, after, wall_bounds(parts, after, ()), half_size, 0.25)

        self.assertEqual(previous, (50, 99))
        self.assertEqual(center, (70, 99.5))

    def test_exit_reveal_uses_its_own_lobe_across_the_raw_wall(self):
        parts = ((0, 0, 500, 100), (400, 100, 500, 400), (100, 400, 500, 600))
        exit_view = ExitView('left', 0, 36, -1, 440, 540, wall_edge=100)
        position = (37, 450)
        half_size = (250, 100)
        bounds = wall_bounds(parts, position, (exit_view,))
        center = follow_walls(position, position, bounds, half_size, 0, snap=True)

        self.assertEqual(bounds[0], exit_view.edge)
        self.assertLessEqual(abs(center[1] - position[1]), half_size[1])

    def test_stacked_service_mouths_keep_plane_for_full_aperture(self):
        parts = ((0, 0, 500, 420),)
        lower = Mouth('lower', 90, 30, -1, 0, 200).view(Character)
        upper = Mouth('upper', 130, 205, -1, 0, 420).view(Character)

        self.assertEqual(wall_bounds(parts, (35, 170), (lower, upper))[0], 26)
        self.assertEqual(wall_bounds(parts, (350, 170), (lower, upper))[0], 26)
        self.assertEqual(wall_bounds(parts, (350, 360), (lower, upper))[0], 66)
