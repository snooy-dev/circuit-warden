"""SDL 장면에서 새 구역의 입구·양방향 잠금·카메라·전하를 확인한다."""

import unittest
from types import SimpleNamespace

import pico2d.pico2d as pico

from game.character import BODY_HEIGHT
from game.region_rooms import REGIONS
from game.region_scene import RegionScene
from game.scene import CharacterScene
from game.service_passage import power_mouths, standby_mouth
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
        for dest in ('S06', 'S07', 'S08', 'C01', 'S08', 'C01', 'C02'):
            use(dest)
        use('C06', 'C02')
        for dest in ('C03', 'C04', 'C06'):
            use(dest)
        use('C07', 'C06')
        for dest in ('C02', 'C03', 'C05', 'C06', 'C07', 'C08'):
            use(dest)
        use('END', 'C08')
        self.assertTrue(layout.completed and scene.character.induction_jump and layout.buffer_cell)
        self.assertEqual(scene.character.hp, 3)
        self.key(scene, pico.SDLK_r)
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
        for _ in range(27):
            scene.update(1/60)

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
        self.key(aux, pico.SDLK_a, False)
        aux.update(1/60)
        self.app.change_scene.reset_mock()
        self.walk_into(aux, standby_mouth())
        self.app.change_scene.assert_called_once()
        returned = self.open_scene(self.app.change_scene.call_args.args[0])
        self.assertEqual(returned.active_room, returned.level.layout.start_room)
        self.assertTrue(returned.character.grounded and returned.level.layout.boss_defeated)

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
        for _ in range(18):
            scene.update(1/60)
        self.assertEqual(level.layout.room_id, 'S06')
        for _ in range(30):
            scene.update(1/60)
        self.assertEqual(level.layout.room_id, 'S06')
        self.key(scene, pico.SDLK_r)
        self.assertEqual(level.layout.room_id, 'S01')
        self.assertFalse(level.layout.opened)
