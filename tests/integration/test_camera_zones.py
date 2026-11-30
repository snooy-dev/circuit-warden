"""실제 지형과 플레이어 업데이트에서 카메라 영역·경계 회귀를 확인한다."""

from math import dist
from types import SimpleNamespace

import pico2d.pico2d as pico

from game.character import BODY_HEIGHT, GRAVITY, SPEED
from tests.integration.test_power_supply_enemies import PowerSupplyFixture


DT = 1 / 60


class CameraZoneTests(PowerSupplyFixture):
    def place_player(self, x, feet):
        scene = self.scene
        scene.character.arrive_at_charge((x, feet + BODY_HEIGHT/2))
        scene.active_room = None
        scene._follow_camera(0, x)
        scene.character.view_bounds = scene.transform.bounds

    def key(self, symbol, *, down=True):
        self.scene.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN if down else pico.SDL_KEYUP,
                                               key=symbol))

    def test_intake_exit_approach_does_not_extend_the_camera_boundary(self):
        scene, actor = self.scene, self.scene.character
        gate = next(g for g in self.level.layout.exit_views['intake'] if g.destination == 'rift')
        for width in (1280, 1024):
            with self.subTest(width=width):
                scene.engine.viewport = (0, 0, width, 720)
                self.place_player(gate.edge - 450, gate.low)
                initial = scene.camera_center
                self.key(pico.SDLK_d)
                try:
                    for _ in range(140):
                        scene.update(DT)
                        if scene.active_room != 'intake':
                            break
                        self.assertEqual(scene.camera_center, initial)
                        self.assert_player_visible()
                    self.assertEqual(scene.active_room, 'rift')
                    self.assertEqual(scene.camera_rig.velocity, (0, 0))
                finally:
                    self.key(pico.SDLK_d, down=False)

    def assert_player_visible(self):
        scene, actor = self.scene, self.scene.character
        l, b, r, t = scene.transform.bounds
        self.assertLessEqual(l - 1e-6, actor.x)
        self.assertLessEqual(actor.x, r + 1e-6)
        self.assertLessEqual(b - 1e-6, actor.y)
        self.assertLessEqual(actor.center[1], t + 1e-6)

    def test_every_power_passage_has_a_continuous_approach_target(self):
        scene, layout, actor = self.scene, self.level.layout, self.scene.character
        for width in (1280, 1024):
            scene.engine.viewport = (0, 0, width, 720)
            for room, gates in layout.exit_views.items():
                for gate in gates:
                    with self.subTest(width=width, room=room, destination=gate.destination):
                        point = [0., 0.]
                        point[1-gate.axis] = (gate.low + BODY_HEIGHT/2 if gate.axis == 0
                                              else (gate.low+gate.high)/2)
                        targets = []
                        scene.active_room = None
                        layout._last_room = room
                        for distance in (321, 319):
                            point[gate.axis] = gate.edge - distance*gate.side
                            actor.x, actor.y = point[0], point[1]-BODY_HEIGHT/2
                            scene._follow_camera(0, actor.x)
                            self.assertEqual(scene.active_room, room)
                            targets.append(scene.camera_rig.target)
                        self.assertLessEqual(dist(*targets), 2.000001)

    def test_jump_across_a_footprint_height_keeps_the_horizontal_camera(self):
        scene = self.scene
        actor = scene.character
        for enemy in tuple(self.level.enemies):
            enemy.destroy()
        positions = (('needle', 5912, 162, 286), ('intake', -5188, 44, 216),
                     ('rift', -4350, 44, 200), ('core', 1980, 380, 576), ('crown', -370, 892, 1006))
        for size in ((1280, 720), (1024, 720)):
            scene.engine.viewport = (0, 0, *size)
            for room, x, feet, ledge in positions:
                with self.subTest(size=size, room=room):
                    self.place_player(x, feet)
                    self.assertEqual(scene.active_room, room)
                    self.assertTrue(actor.grounded)
                    initial_x = scene.camera_center[0]
                    initial_zone = scene.camera_rig.zone
                    peak = actor.center[1]
                    self.key(pico.SDLK_SPACE)
                    try:
                        for _ in range(60):
                            previous_camera = scene.camera_center
                            scene.update(DT)
                            peak = max(peak, actor.center[1])
                            self.assertEqual(actor.x, x)
                            self.assertEqual(scene.active_room, room)
                            self.assertEqual(scene.camera_rig.zone, initial_zone)
                            self.assertAlmostEqual(scene.camera_center[0], initial_x)
                            self.assertLess(dist(scene.camera_center, previous_camera), 40)
                            self.assert_player_visible()
                    finally:
                        self.key(pico.SDLK_SPACE, down=False)
                    self.assertGreater(peak, ledge + 1)
                    self.assertTrue(actor.grounded)
                    self.assertAlmostEqual(actor.y, feet)

    def test_running_jump_does_not_change_the_doorway_target_abruptly(self):
        scene, actor = self.scene, self.scene.character
        scene.engine.viewport = (0, 0, 1280, 720)
        self.place_player(-4350, 44)
        self.assertTrue(actor.grounded)
        zone = scene.camera_rig.zone
        greatest_change, peak = 0, actor.center[1]
        self.key(pico.SDLK_a)
        self.key(pico.SDLK_SPACE)
        for _ in range(50):
            previous_target = scene.camera_rig.target[0]
            scene.update(DT)
            greatest_change = max(greatest_change, abs(scene.camera_rig.target[0] - previous_target))
            peak = max(peak, actor.center[1])
            self.assertEqual(scene.active_room, 'rift')
            self.assertEqual(scene.camera_rig.zone, zone)
            self.assert_player_visible()
        self.key(pico.SDLK_a, down=False)
        self.key(pico.SDLK_SPACE, down=False)
        self.assertLess(actor.x, -4450)
        self.assertGreater(peak, 201)
        self.assertTrue(actor.grounded)
        self.assertLess(greatest_change, 30)

    def test_internal_shaft_platforms_follow_the_actor_through_zone_seams(self):
        scene = self.scene
        for room, x, platforms in (('rift', -4152, (-68, -296, -520)),
                                   ('core', 1181, (-160, -392))):
            for feet in platforms:
                with self.subTest(room=room, x=x, feet=feet):
                    self.place_player(x, feet)
                    self.assertEqual(scene.active_room, room)
                    self.assertTrue(scene.character.grounded)
                    self.assertEqual(scene.camera_center[1], scene.character.center[1])

    def test_needle_step_does_not_jump_to_an_adjacent_shaft_target(self):
        scene, x = self.scene, 6104
        self.place_player(x, 100-BODY_HEIGHT/2)
        self.assertEqual(scene.active_room, 'needle')
        zone = scene.camera_rig.zone
        targets = []
        for height in (135.9, 136.1):
            scene.character.y = height-BODY_HEIGHT/2
            scene._follow_camera(0, x)
            self.assertEqual(scene.camera_rig.zone, zone)
            targets.append(scene.camera_rig.target[1])
        self.assertLessEqual(abs(targets[1]-targets[0]), .200001)

    def test_narrower_viewport_keeps_player_visible_at_power_passage(self):
        scene = self.scene
        scene.engine.viewport = (0, 0, 1280, 720)
        self.place_player(-4500, 44)
        self.assertEqual(scene.active_room, 'intake')
        self.assert_player_visible()

        scene.engine.viewport = (0, 0, 1024, 720)
        scene.update(DT)
        self.assertEqual(scene.character.collision_position, (-4500, 44))
        self.assertEqual(scene.active_room, 'intake')
        self.assert_player_visible()

    def test_continuous_horizontal_passage_round_trip_has_no_world_coordinate_jump(self):
        scene, layout = self.scene, self.level.layout
        actor = scene.character
        gate = next(g for g in layout.exit_views['intake'] if g.destination == 'rift')
        for width in (1280, 1024):
            with self.subTest(width=width):
                scene.engine.viewport = (0, 0, width, 720)
                self.place_player(gate.edge-120*gate.side, gate.low)
                self.assertEqual(scene.active_room, 'intake')
                for key, sign, room in ((pico.SDLK_d, 1, 'rift'), (pico.SDLK_a, -1, 'intake')):
                    self.key(key)
                    for _ in range(60):
                        before = scene.camera_center
                        x = actor.x
                        scene.update(DT)
                        self.assertAlmostEqual(actor.x - x, sign * SPEED * DT)
                        self.assertAlmostEqual(actor.y, gate.low)
                        self.assertTrue(actor.grounded)
                        self.assert_player_visible()
                        if scene.active_room == room:
                            self.assertEqual(scene.camera_center, scene.camera_rig.target)
                            self.assertEqual(scene.camera_rig.velocity, (0, 0))
                            self.assertGreater(dist(scene.camera_center, before), 40)
                            break
                        self.assertLess(dist(scene.camera_center, before), 40)
                    self.key(key, down=False)
                    self.assertEqual(scene.active_room, room)

    def test_falling_through_power_shaft_uses_gravity_and_stays_in_view(self):
        scene, layout = self.scene, self.level.layout
        actor = scene.character
        gate = next(g for g in layout.exit_views['rift'] if g.destination == 'catch')
        x = (gate.low + gate.high)/2
        for width in (1280, 1024):
            with self.subTest(width=width):
                scene.engine.viewport = (0, 0, width, 720)
                self.place_player(x, gate.edge-160*gate.side-BODY_HEIGHT/2)
                self.assertEqual(scene.active_room, 'rift')
                actor.velocity_y = -160
                visited = {'rift'}
                for _ in range(120):
                    previous_room, previous_camera = scene.active_room, scene.camera_center
                    y, velocity = actor.y, actor.velocity_y
                    scene.update(DT)
                    visited.add(scene.active_room)
                    self.assertEqual(actor.x, x)
                    self.assert_player_visible()
                    if previous_room != scene.active_room:
                        self.assertAlmostEqual(actor.y, y + velocity*DT - GRAVITY*DT**2/2)
                        self.assertEqual(scene.camera_center, scene.camera_rig.target)
                        self.assertEqual(scene.camera_rig.velocity, (0, 0))
                        self.assertGreater(dist(scene.camera_center, previous_camera), 40)
                    else:
                        self.assertLess(dist(scene.camera_center, previous_camera), 40)
                    if actor.grounded:
                        break
                self.assertEqual(visited, {'rift', 'catch'})
                self.assertEqual(scene.active_room, 'catch')
                self.assertTrue(actor.grounded)

    def test_winding_contact_reframes_the_distant_destination_before_draw(self):
        scene, layout, actor = self.scene, self.level.layout, self.scene.character
        layout.induction = actor.induction_jump = True
        for width in (1280, 1024):
            for station_id in ('intake-tap', 'roof-tap'):
                with self.subTest(width=width, station=station_id):
                    scene.engine.viewport = (0, 0, width, 720)
                    station, (x, y) = layout.stations[station_id]
                    _, destination = layout.stations[station['to']]
                    self.place_player(x, y-BODY_HEIGHT/2)
                    origin = scene.active_room
                    self.assertTrue(actor.grounded)
                    self.assert_player_visible()
                    self.key(pico.SDLK_w)
                    self.assertEqual(actor.center, destination)
                    self.assertNotEqual(scene.active_room, origin)
                    self.assertEqual(scene.active_room, layout.room_at(destination))
                    self.assertEqual(scene.camera_rig.velocity, (0, 0))
                    self.assert_player_visible()
                    scene.update(DT)
                    self.key(pico.SDLK_w, down=False)
                    self.assert_player_visible()
