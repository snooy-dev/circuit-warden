from unittest import TestCase

from game.room_camera import CameraRig, CameraZone, ExitView, clamp_camera, vertical_spans


class RoomCameraTests(TestCase):
    def test_zone_resists_boundary_jitter_in_both_directions(self):
        low = CameraZone((0, 0, 100, 120))
        high = CameraZone((20, 120, 160, 420))
        zones = (low, high)
        camera = CameraRig()

        self.assertEqual(camera.select_zone(zones, (50, 119)), low)
        for y in (120, 121, 119, 122, 166):
            self.assertEqual(camera.select_zone(zones, (50, y)), low)
        self.assertEqual(camera.select_zone(zones, (50, 170)), high)
        for y in (120, 119, 122, 75):
            self.assertEqual(camera.select_zone(zones, (50, y)), high)
        self.assertEqual(camera.select_zone(zones, (50, 70)), low)

    def test_narrow_room_fits_center_on_axis_with_no_legal_interval(self):
        room = (0, 0, 78, 120)
        for target in ((-5, 60), (39, 60), (83, 60)):
            self.assertEqual(clamp_camera(target, room, (50, 30)), (39, 60))

    def test_damp_retains_actual_position_at_zone_change_and_converges(self):
        camera = CameraRig()
        outer = (0, 0, 1800, 560)
        first = (0, 0, 560, 560)
        next_zone = (560, 0, 1800, 560)
        half = (100, 100)
        center = camera.follow((180, 280), (420, 280), first, outer, half, 0, reset=True)
        self.assertEqual(center, (420, 280))
        self.assertEqual(camera.velocity, (0, 0))
        self.assertEqual(camera.follow(center, (660, 280), next_zone, outer, half, 0), center)
        self.assertEqual(camera.target, (660, 280))

        first_step = camera.follow(center, (660, 280), next_zone, outer, half, 1/60)
        self.assertLess(center[0], first_step[0])
        self.assertLess(first_step[0], center[0] + 6)
        self.assertGreater(camera.velocity[0], 0)
        center = first_step
        for _ in range(120):
            following = camera.follow(center, (660, 280), next_zone, outer, half, 1/60)
            self.assertLessEqual(center[0], following[0])
            self.assertLessEqual(following[0], camera.target[0])
            self.assertEqual(following[1], center[1])
            center = following
        self.assertEqual(center, camera.target)
        self.assertEqual(camera.velocity, (0, 0))

    def test_falling_tightens_vertical_follow_and_reset_discards_velocity(self):
        bounds = (0, 0, 1500, 900)
        half = (100, 100)
        previous, target = (400, 600), (400, 240)
        regular, falling = CameraRig(), CameraRig()
        at_normal_speed = regular.follow(previous, target, bounds, bounds, half, .1)
        on_fall = falling.follow(previous, target, bounds, bounds, half, .1, falling=True)
        self.assertLess(target[1], on_fall[1])
        self.assertLess(on_fall[1], at_normal_speed[1])
        self.assertLess(falling.velocity[1], 0)
        self.assertEqual(falling.follow(on_fall, target, bounds, bounds, half, 0, reset=True), target)
        self.assertEqual(falling.velocity, (0, 0))

    def test_zone_binds_only_the_openings_on_its_own_wall(self):
        bounds = (0, 0, 720, 550)
        exits = (ExitView('right', 0, 784, 1, 0, 130, wall_edge=720),
                 ExitView('remote', 0, 1524, 1, 0, 130, wall_edge=1460),
                 ExitView('above', 0, -64, -1, 550, 830, wall_edge=0))
        zone = CameraZone.with_passages(bounds, exits)
        self.assertEqual(zone.bounds, bounds)
        self.assertEqual(zone.passage_bounds, (0, 0, 784, 550))

    def test_vertical_follow_respects_the_gap_between_stacked_halls(self):
        footprint = ((0, 0, 1500, 400), (0, 500, 1500, 1000), (1000, 400, 1500, 500))
        zone = CameraZone.with_passages(footprint[0], (), vertical_spans(footprint, ()))
        camera = CameraRig()
        for x, expected_y in ((100, 200), (1250, 300)):
            position = (x, 300)
            frame = camera.frame('room', (zone,), position, (), view_height=400)
            self.assertEqual(clamp_camera(position, frame, (150, 200))[1], expected_y)

    def test_stacked_service_exits_keep_the_landing_floor_during_jump(self):
        camera = CameraRig()
        zones = (CameraZone((0, 0, 1660, 1000)),)
        exits = (ExitView('lower', 0, 91, -1, 175, 709), ExitView('upper', 0, 66, -1, 715, 1000))
        for y, grounded, edge in ((120, True, 91), (216, True, 91), (750, False, 91), (756, True, 66)):
            with self.subTest(y=y):
                self.assertEqual(camera.frame('C03', zones, (500, y), exits, grounded=grounded)[0], edge)
