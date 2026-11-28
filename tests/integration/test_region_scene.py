"""SDL 장면에서 새 구역의 입구·양방향 잠금·카메라·전하를 확인한다."""

import unittest
from types import SimpleNamespace

import pico2d.pico2d as pico

from game.character import BODY_HEIGHT
from game.region_rooms import REGIONS
from game.region_scene import RegionScene
from game.scene import CharacterScene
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
        scene = self.open_scene(self.app.change_scene.call_args.args[0])
        layout = scene.level.layout

        def use(dest, expected=None):
            scene.character.x, scene.character.y = layout.room.exits[dest]
            self.assertTrue(scene.character.grounded)
            self.key(scene, pico.SDLK_w)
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
        for _ in range(118):
            scene.update(1 / 30)
        self.key(scene, pico.SDLK_d, False)
        self.key(scene, pico.SDLK_SPACE, False)
        self.assertGreater(scene.camera_center[0], initial_x + 200)
        self.key(scene, pico.SDLK_w)
        self.assertEqual(scene.active_room, 'S02')

        scene.level.enter_room('C03', 'C04')
        scene._follow_camera(0, scene.character.x)
        initial_y = scene.camera_center[1]
        self.key(scene, pico.SDLK_d)
        for _ in range(210):
            scene.update(1 / 30)
        self.assertLess(scene.camera_center[1], initial_y - 200)
        self.assertTrue(scene.character.grounded)
        self.assertEqual(scene.character.y, scene.level.layout.room.exits['C05'][1])
        self.app.viewport = (0, 0, 1024, 720)
        scene.update(1 / 60)
        self.assertEqual(scene.character.view_bounds, scene.transform.bounds)
        for rooms in REGIONS.values():
            for room_id in rooms:
                scene.level.enter_room(room_id)
                for site in scene.level.environment_sites:
                    for point in site:
                        self.assertTrue(scene.character.can_place_center(point), (room_id, point))
