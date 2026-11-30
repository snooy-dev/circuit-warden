"""SDL 장면에서 새 구역의 입구·양방향 잠금·카메라·전하를 확인한다."""

import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pico2d.pico2d as pico

from game.character import BODY_HEIGHT, SPEED
from game.region_rooms import REGIONS
from game.region_scene import RegionScene
from game.room_camera import clamp_camera
from game.scene import CharacterScene
from game.service_passage import power_mouths, standby_mouth
from game.training_map import PLATFORMS, TrainingMap
from tests.integration import test_character_scene


class RegionSceneTests(unittest.TestCase):
    def setUp(self):
        fixture = test_character_scene.CharacterSceneTests()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        self.app = fixture.app

    @staticmethod
    def key(scene, symbol, down=True):
        scene.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN if down else pico.SDL_KEYUP, key=symbol))

    def open_scene(self, scene):
        scene.enter(self.app)
        self.addCleanup(scene.exit)
        return scene

    def assert_player_in_view(self, scene):
        actor = scene.character
        left, bottom, right, top = scene.transform.bounds
        self.assertLessEqual(left, actor.x)
        self.assertLessEqual(actor.x, right)
        self.assertLessEqual(bottom, actor.y)
        self.assertLessEqual(actor.center[1], top)

    def test_narrower_viewport_keeps_player_visible_at_region_passage(self):
        self.app.viewport = (0, 0, 1280, 720)
        scene = self.open_scene(RegionScene('storage'))
        actor = scene.character
        actor.arrive_at_charge((1446, 155 + BODY_HEIGHT/2))
        scene.active_room = None
        scene._follow_camera(0, actor.x)
        self.assertTrue(actor.grounded)
        self.assert_player_in_view(scene)

        self.app.viewport = (0, 0, 1024, 720)
        scene.update(1/60)
        self.assertEqual(actor.collision_position, (1446, 155))
        self.assertEqual(scene.active_room, 'S01')
        self.assert_player_in_view(scene)

    def test_power_handoff_and_all_region_gates(self):
        power = self.open_scene(CharacterScene(power_supply=True))
        layout = power.level.layout
        layout.power_restored = True
        layout.defeat_boss()
        power.character.hp = 3
        power.character.induction_jump = layout.buffer_cell = True
        power.character.x, y = layout.output
        power.character.y = y - BODY_HEIGHT / 2
        self.assertTrue(layout.check_output(power.character))
        self.key(power, pico.SDLK_w)
        self.app.change_scene.assert_not_called()
        self.walk_into(power, power_mouths(layout)[0])
        scene = self.open_scene(self.app.change_scene.call_args.args[0])
        layout = scene.level.layout

        def use(dest, expected=None):
            mouth = next(m for m in layout.mouths if m.destination == dest)
            if expected and dest != 'END':
                scene.character.x, scene.character.y = mouth.x, mouth.feet
                self.assertTrue(scene.character.grounded)
                self.key(scene, pico.SDLK_w)
            else:
                self.walk_into(scene, mouth)
            self.assertEqual(layout.room_id, expected or dest)
            scene.update(1 / 60)
            self.assertTrue(scene.character.grounded)

        for dest in ('S02', 'S06'):
            use(dest)
        use('S05', 'S06')
        use('S07', 'S06')
        for dest in ('S02', 'S03', 'S04', 'S05'):
            use(dest)
        use('S06', 'S05')
        for dest in ('S06', 'S07', 'S08', 'C01'):
            use(dest)
        use('C08', 'C01')
        for dest in ('S08', 'C01', 'C02'):
            use(dest)
        use('C06', 'C02')
        for dest in ('C03', 'C04', 'C06'):
            use(dest)
        use('C07', 'C06')
        for dest in ('C02', 'C03', 'C05', 'C06', 'C07', 'C08'):
            use(dest)
        use('C01', 'C08')
        use('END', 'C08')
        self.assertTrue(layout.completed and scene.character.induction_jump and layout.buffer_cell)
        use('C01')
        use('C08')
        self.assertEqual(scene.character.hp, 3)
        scene.restart_from_pause()
        self.assertEqual(layout.room_id, 'S01')
        self.assertFalse(layout.completed or layout.opened)

    def test_inputs_move_camera_and_charges_clear_terrain(self):
        scene = self.open_scene(RegionScene('storage'))
        initial_x = scene.camera_center[0]
        self.key(scene, pico.SDLK_d)
        for _ in range(52):
            scene.update(1 / 30)
        self.assertGreater(scene.character.x, 560)
        self.key(scene, pico.SDLK_SPACE)
        furthest_camera = scene.camera_center[0]
        for _ in range(180):
            scene.update(1 / 30)
            if scene.active_room == 'S02':
                break
            furthest_camera = max(furthest_camera, scene.camera_center[0])
        self.key(scene, pico.SDLK_d, False)
        self.key(scene, pico.SDLK_SPACE, False)
        self.assertGreater(furthest_camera, initial_x + 200)
        self.assertEqual(scene.active_room, 'S02')

        scene.level.enter_room('C03', 'C04')
        scene._follow_camera(0, scene.character.x)
        initial_y = scene.camera_center[1]
        self.key(scene, pico.SDLK_d)
        lowest_camera = initial_y
        for _ in range(235):
            scene.update(1 / 30)
            if scene.active_room == 'C05':
                break
            lowest_camera = min(lowest_camera, scene.camera_center[1])
        self.assertLess(lowest_camera, initial_y - 200)
        self.assertEqual(scene.active_room, 'C05')
        self.assertTrue(scene.character.grounded)
        self.assertEqual(scene.character.y, scene.level.layout.room.exits['C03'][1])
        self.app.viewport = (0, 0, 1024, 720)
        scene.update(1 / 60)
        self.assertEqual(scene.character.view_bounds, scene.transform.bounds)
        for rooms in REGIONS.values():
            for room_id in rooms:
                scene.level.enter_room(room_id)
                for site in scene.level.environment_sites:
                    for point in site:
                        self.assertTrue(scene.character.can_place_center(point), (room_id, point))

    def walk_into(self, scene, mouth):
        actor = scene.character
        actor.pressed.clear()
        scene.update(1/60)
        actor.x, actor.y = mouth.x-mouth.side*74, mouth.feet
        scene._follow_camera(0, actor.x)
        actor.view_bounds = scene.transform.bounds
        self.assertTrue(actor.grounded, mouth)
        self.key(scene, pico.SDLK_a if mouth.side < 0 else pico.SDLK_d)
        origin = scene.level.layout.room_id if isinstance(scene, RegionScene) else None
        for _ in range(int((mouth.view(actor).edge-actor.x)*mouth.side / (SPEED / 60)) + 3):
            distance = (mouth.view(actor).edge-actor.x)*mouth.side
            previous = actor.x
            scene.update(1/60)
            if scene.leaving or (origin and scene.level.layout.room_id != origin):
                self.assertLessEqual(distance, SPEED/60 + 1e-6, (origin, mouth))
                break
            if actor.x == previous:
                break

    def test_walk_secondary_and_standby_round_trips(self):
        power = self.open_scene(CharacterScene(power_supply=True))
        power.level.finish_power_entry()
        output, standby = power_mouths(power.level.layout)
        self.walk_into(power, output)
        self.app.change_scene.assert_not_called()
        power.level.layout.power_restored = True
        power.level.layout.defeat_boss()
        power.character.hp = 3
        power.character.induction_jump = power.level.layout.buffer_cell = True
        self.walk_into(power, output)
        self.app.change_scene.assert_called_once()
        secondary = self.open_scene(self.app.change_scene.call_args.args[0])
        self.assertEqual(secondary.level.layout.room_id, 'S01')
        port = next(m for m in secondary.level.layout.mouths if m.destination == 'power-output')
        self.key(secondary, pico.SDLK_a, False)
        secondary.update(1/60)
        self.app.change_scene.reset_mock()
        self.walk_into(secondary, port)
        self.app.change_scene.assert_called_once()
        power = self.open_scene(self.app.change_scene.call_args.args[0])
        self.assertEqual(power.active_room, 'output-terminal')
        self.assertTrue(power.level.layout.boss_defeated and power.level.layout.buffer_cell)
        self.assertTrue(power.character.grounded and power.character.induction_jump)
        self.assertEqual(power.character.hp, 3)
        self.app.change_scene.reset_mock()
        self.walk_into(power, standby)
        self.app.change_scene.assert_called_once()
        aux = self.open_scene(self.app.change_scene.call_args.args[0])
        self.assertTrue(aux.character.grounded)
        first_camera_x = aux.camera_center[0]
        aux._follow_camera(1/60, aux.character.x)
        self.assertEqual(aux.camera_center[0], first_camera_x)
        self.key(aux, pico.SDLK_a, False)
        aux.update(1/60)
        self.app.change_scene.reset_mock()
        self.walk_into(aux, standby_mouth())
        self.app.change_scene.assert_called_once()
        returned = self.open_scene(self.app.change_scene.call_args.args[0])
        self.assertEqual(returned.active_room, returned.level.layout.start_room)
        self.assertTrue(returned.character.grounded and returned.level.layout.boss_defeated)

    def test_each_region_port_uses_the_screen_edge_and_grounds_the_return(self):
        scene = self.open_scene(RegionScene('storage'))
        level, actor = scene.level, scene.character
        level.layout.opened.update(('storage', 'cooling'))
        for rooms in REGIONS.values():
            for room_id in rooms:
                level.enter_room(room_id)
                for mouth in level.layout.mouths:
                    with self.subTest(room=room_id, destination=mouth.destination):
                        level.layout.completed = mouth.destination != 'END'
                        level.enter_room(room_id)
                        scene.leaving = False
                        wall = level.layout.room.size[0] if mouth.side > 0 else 0
                        self.assertEqual(mouth.edge, wall)
                        actor.pressed.clear()
                        key = pico.SDLK_d if mouth.side > 0 else pico.SDLK_a
                        actor.x = mouth.view(actor).edge-mouth.side
                        actor.y = mouth.feet
                        self.key(scene, key)
                        self.assertTrue(actor.grounded)
                        scene._check_service_crossing()
                        self.assertEqual(level.layout.room_id, room_id)
                        self.assertFalse(scene.leaving)
                        if mouth.destination == 'END':
                            self.assertFalse(level.layout.completed)

                        self.walk_into(scene, mouth)
                        if mouth.destination == 'END':
                            self.assertTrue(level.layout.completed)
                        elif mouth.destination == 'power-output':
                            self.assertTrue(scene.leaving)
                        else:
                            self.assertEqual(level.layout.room_id, mouth.destination)
                            back = next(m for m in level.layout.mouths if m.destination == room_id)
                            self.assertTrue(actor.grounded and actor.can_place_center(actor.center))
                            self.assertTrue(back.nearby(actor))
                            self.assertEqual(actor.y, back.feet)
                            self.assertEqual(actor.facing, -back.side)
                            self.assertAlmostEqual((back.view(actor).edge-actor.x)*back.side, 1)
                            for _ in range(10):
                                scene.update(1/60)
                            self.assertEqual(level.layout.room_id, mouth.destination)

    def test_room_crossing_preserves_feet_height_within_destination_walls(self):
        scene = self.open_scene(RegionScene('storage'))
        scene.level.layout.opened.update(('storage', 'cooling'))
        scene.level.layout.completed = True
        for viewport in ((0, 0, 1280, 720), (30, 20, 800, 600)):
            self.app.viewport = viewport
            for rooms in REGIONS.values():
                for room_id in rooms:
                    scene.level.enter_room(room_id)
                    for mouth in tuple(scene.level.layout.mouths):
                        if mouth.destination in ('END', 'power-output'):
                            continue
                        with self.subTest(room=room_id, destination=mouth.destination, viewport=viewport):
                            scene.level.enter_room(room_id)
                            actor = scene.character
                            mouth.land(actor)
                            scene.active_room = None
                            scene._follow_camera(0, actor.x)
                            source_y, source_feet = scene.camera_center[1], actor.y
                            scene._use_passage(mouth.destination, interact=False)
                            scene._follow_camera(1/60, actor.x)
                            back = next(m for m in scene.level.layout.mouths if m.destination == room_id)
                            self.assertAlmostEqual(actor.x, back.view(actor).edge-back.side)
                            width, height = scene.level.layout.room.size
                            half = (scene.view_height*viewport[2]/viewport[3]/2, scene.view_height/2)
                            walls = (0, 0, width, height)
                            self.assertEqual(clamp_camera(scene.camera_center, walls, half), scene.camera_center)
                            self.assertTrue(actor.grounded and actor.can_place_center(actor.center))
                            self.assert_player_in_view(scene)
                            preserved = source_y + actor.y - source_feet
                            fitted_y = clamp_camera((scene.camera_center[0], preserved), walls, half)[1]
                            self.assertLess(abs(scene.camera_center[1]-fitted_y), 3)
                            old_y = scene.camera_center[1]
                            scene._follow_camera(1/60, actor.x)
                            self.assertLess(abs(scene.camera_center[1]-old_y), 40)

    def test_scene_crossing_clamps_arrival_to_destination_walls(self):
        self.app.viewport = (30, 20, 800, 600)

        def assert_wall_frame(scene):
            self.assertEqual(scene.camera_center, clamp_camera(scene.camera_center,
                             scene.level.world_bounds, (scene.view_height*2/3, scene.view_height/2)))
            self.assert_player_in_view(scene)

        power = self.open_scene(CharacterScene(power_supply=True))
        power.level.finish_power_entry()
        power.level.layout.power_restored = True
        power.level.layout.defeat_boss()
        power.level.layout.reached_output = True
        for dest in ('standby', 'S01'):
            with self.subTest(destination=dest):
                source = next(m for m in power_mouths(power.level.layout) if m.destination == dest)
                source.land(power.character)
                power.active_room = None
                power._follow_camera(0, power.character.x)
                power.leaving = False
                power._service_transfer(dest)
                target = self.open_scene(self.app.change_scene.call_args.args[0])
                assert_wall_frame(target)
                self.assertTrue(target.character.grounded)
                if dest == 'S01':
                    back = next(m for m in target.level.layout.mouths if m.destination == 'power-output')
                    back.land(target.character)
                    target._use_passage('power-output', interact=False)
                else:
                    standby_mouth().land(target.character)
                    target._service_transfer('power-intake')
                returned = self.open_scene(self.app.change_scene.call_args.args[0])
                assert_wall_frame(returned)
                self.assertTrue(returned.character.grounded)

    def test_power_exits_cut_to_only_the_destination_without_moving_player(self):
        scene = self.open_scene(CharacterScene(power_supply=True))
        scene.level.finish_power_entry()
        layout, actor = scene.level.layout, scene.character
        layout.power_restored = layout.hatch_released = True
        layout.defeat_boss()

        def assert_drawn_room(visible, hidden):
            with patch.object(layout.scenery, '_draw_room') as draw:
                layout.scenery._draw('terrain', scene.transform, 1)
                draw.assert_called_once_with('terrain', visible, scene.transform, 1)
            actor_draw = Mock()
            layout.scenery.draw_in_room(hidden, actor_draw, scene.transform, 1)
            actor_draw.assert_not_called()
            layout.scenery.draw_in_room(visible, actor_draw, scene.transform, 1)
            actor_draw.assert_called_once_with(scene.transform, 1)

        for viewport in ((0, 0, 1280, 720), (30, 20, 800, 600)):
            self.app.viewport = viewport
            for source, gates in layout.exit_views.items():
                for gate in gates:
                    with self.subTest(source=source, destination=gate.destination, viewport=viewport):
                        point = [0., 0.]
                        point[gate.axis] = gate.edge-gate.side*10
                        point[1-gate.axis] = (gate.low+BODY_HEIGHT/2 if gate.axis == 0
                                             else (gate.low+gate.high)/2)
                        if (source, gate.destination) == ('rift', 'archive'):
                            point[1] = -644+BODY_HEIGHT/2  # 도착측 턱 위의 통과 높이
                        if {source, gate.destination} == {'earth', 'kiln'}:
                            point[0] = 3370  # 축 중앙을 덮는 판재 왼쪽의 열린 경로
                        actor.x, actor.y = point[0], point[1]-BODY_HEIGHT/2
                        layout._last_room, scene.active_room = source, None
                        scene._follow_camera(0, actor.x)
                        point[gate.axis] += gate.side*9
                        actor.x, actor.y = point[0], point[1]-BODY_HEIGHT/2
                        scene._follow_camera(1/60, actor.x)
                        self.assertEqual(scene.active_room, source)
                        self.assert_player_in_view(scene)
                        if gate.axis == 1:
                            _, bottom, _, top = scene.transform.bounds
                            self.assertLessEqual(actor.y+BODY_HEIGHT, top)
                            boundary = top if gate.side > 0 else bottom
                            self.assertAlmostEqual((boundary-gate.edge)*gate.side, 64)
                        assert_drawn_room(source, gate.destination)
                        old_center = scene.camera_center
                        point[gate.axis] += gate.side*2
                        actor.x, actor.y = point[0], point[1]-BODY_HEIGHT/2
                        scene._follow_camera(1/60, actor.x)
                        self.assertEqual(scene.active_room, gate.destination)
                        assert_drawn_room(gate.destination, source)
                        self.assertEqual(actor.center, tuple(point))
                        self.assertGreater((scene.camera_center[gate.axis]-old_center[gate.axis])*gate.side, 40)
                        self.assertEqual(scene.camera_center, scene.camera_rig.target)
                        self.assertEqual(scene.camera_rig.velocity, (0, 0))
                        self.assert_player_in_view(scene)
                        self.assertTrue(actor.can_place_center(actor.center))
                        scene._follow_camera(1/60, actor.x)
                        self.assertEqual(scene.active_room, gate.destination)

    def test_standby_internal_divisions_keep_the_same_floor_and_player(self):
        scene = self.open_scene(CharacterScene())
        layout = next(obj for obj in scene.level.objects if isinstance(obj, TrainingMap))
        actor = scene.character
        for seam, left_room, right_room in ((-640, 'left', 'center'), (640, 'center', 'right')):
            floor = next(t for l, _, r, t in PLATFORMS if l < seam < r)
            for side in (-1, 1):
                with self.subTest(seam=seam, side=side):
                    actor.pressed.clear()
                    actor.x, actor.y = seam-side*6, floor
                    self.key(scene, pico.SDLK_d if side > 0 else pico.SDLK_a)
                    for step in range(1, 5):
                        scene.update(1/60)
                        self.assertAlmostEqual(actor.x, seam + side*(step*SPEED/60-6))
                        self.assertEqual(actor.y, floor)
                        self.assertTrue(actor.grounded)
                        self.assertEqual(layout._visible_room(), left_room if actor.x < seam else right_room)
                    self.app.change_scene.assert_not_called()

    def test_jump_in_front_of_the_port_and_reverse_after_arrival(self):
        scene = self.open_scene(RegionScene('storage'))
        level, actor = scene.level, scene.character
        level.enter_room('S04')
        mouth = next(m for m in level.layout.mouths if m.destination == 'S05')
        actor.x, actor.y = mouth.x-32, mouth.feet
        scene._follow_camera(0, actor.x)
        self.key(scene, pico.SDLK_SPACE)
        heights = []
        for _ in range(100):
            scene.update(1/120)
            heights.append(actor.y-mouth.feet)
        self.key(scene, pico.SDLK_SPACE, False)
        self.assertGreater(max(heights), 120)
        self.assertEqual(level.layout.room_id, 'S04')
        self.assertTrue(actor.grounded)
        self.walk_into(scene, mouth)
        self.assertEqual(level.layout.room_id, 'S05')
        back = next(m for m in level.layout.mouths if m.destination == 'S04')
        for _ in range(8):
            scene.update(1/60)
        self.assertEqual(level.layout.room_id, 'S05')
        self.walk_into(scene, back)
        self.assertEqual(level.layout.room_id, 'S04')

    def test_holding_forward_through_a_jumping_entry_crosses_on_landing(self):
        scene = self.open_scene(RegionScene('storage'))
        level, actor = scene.level, scene.character
        level.enter_room('S04')
        mouth = next(m for m in level.layout.mouths if m.destination == 'S05')
        actor.x, actor.y = mouth.x-42, mouth.feet
        self.key(scene, pico.SDLK_SPACE)
        self.key(scene, pico.SDLK_d)
        crossed_in_air = False
        for _ in range(180):
            scene.update(1/120)
            if level.layout.room_id == 'S05':
                break
            if mouth.depth(actor.x) > 14 and not actor.grounded:
                crossed_in_air = True
        self.assertTrue(crossed_in_air)
        self.assertEqual(level.layout.room_id, 'S05')
        self.assertTrue(actor.grounded)

    def test_closed_shutter_blocks_walking_then_opens_from_service_side(self):
        scene = self.open_scene(RegionScene('storage'))
        level, actor = scene.level, scene.character
        level.enter_room('S05')
        mouth = next(m for m in level.layout.mouths if m.destination == 'S06')
        self.walk_into(scene, mouth)
        for _ in range(30):
            scene.update(1/60)
        self.assertEqual(level.layout.room_id, 'S05')
        self.assertLess(mouth.depth(actor.x), 14)
        self.key(scene, pico.SDLK_w)
        for _ in range(30):
            scene.update(1/60)
        self.assertEqual(level.layout.room_id, 'S06')
        for _ in range(30):
            scene.update(1/60)
        self.assertEqual(level.layout.room_id, 'S06')
        scene.restart_from_pause()
        self.assertEqual(level.layout.room_id, 'S01')
        self.assertFalse(level.layout.opened)

    def test_all_shutters_stop_walking_and_only_the_service_side_releases(self):
        scene = self.open_scene(RegionScene('storage'))
        level, actor = scene.level, scene.character
        for first, second in (('S05', 'S06'), ('S06', 'S07'), ('C02', 'C06'), ('C06', 'C07')):
            for source, destination in ((first, second), (second, first)):
                with self.subTest(source=source, destination=destination):
                    level.layout.opened.clear()
                    level.enter_room(source)
                    mouth = next(m for m in level.layout.mouths if m.destination == destination)
                    self.walk_into(scene, mouth)
                    self.assertEqual(level.layout.room_id, source)
                    self.assertGreater(mouth.distance_to_edge(actor), 1)
                    self.key(scene, pico.SDLK_w)
                    service = (source, destination) in (('S05', 'S06'), ('C06', 'C02'), ('C06', 'C07'))
                    self.assertEqual(bool(level.layout.opened), service)
                    self.walk_into(scene, mouth)
                    self.assertEqual(level.layout.room_id, destination if service else source)

    def test_charge_cannot_cross_a_closed_service_shutter(self):
        scene = self.open_scene(RegionScene('cooling'))
        level, actor = scene.level, scene.character
        level.enter_room('C02')
        mouth = next(m for m in level.layout.mouths if m.destination == 'C06')
        actor.x, actor.y = mouth.x-34, mouth.feet
        scene._follow_camera(0, actor.x)
        actor.view_bounds = scene.transform.bounds
        target = mouth.x+70, actor.center[1]
        self.assertTrue(actor.can_place_center(target))
        self.assertTrue(level.layout.blocks_teleport(actor, *target))
        level.cast_charge()
        charges = tuple(level.skill_charges)
        self.assertTrue(charges)
        self.assertTrue(all(actor.can_teleport(charge.position) for charge in charges))
        self.assertNotIn(target, (charge.position for charge in charges))
        level.layout.opened.add('cooling')
        level.layout.set_colliders()
        self.assertFalse(level.layout.blocks_teleport(actor, *target))
        cooldown = level._cast_cooldown
        level.enter_room('C06', 'C02')
        self.assertTrue(all(charge.level is None for charge in charges))
        self.assertFalse(level.skill_charges)
        self.assertEqual(level._cast_cooldown, cooldown)
        self.assertEqual(level.cast_charges, 2)
        scene.update(0)
        level.cast_charge()
        self.assertTrue(level.skill_charges)
        self.assertEqual(level.cast_charges, 1)
        scene.restart_from_pause()
        self.assertEqual((level.cast_charges, level._cast_cooldown), (3, 0.))
