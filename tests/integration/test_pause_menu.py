"""장면 일시정지의 입력 격리, 재개, 설정과 전환 검사."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

import pico2d.pico2d as pico

from game.region_scene import RegionScene
from game.scene import ALTERNATE_SIZE, DEFAULT_SIZE, CharacterScene
from game.title import TitleScene
from tests.integration import test_character_scene


class PauseMenuTests(unittest.TestCase):
    def setUp(self):
        self.assertEqual(pico.TTF_Init(), 0)
        self.addCleanup(pico.TTF_Quit)
        fixture = test_character_scene.CharacterSceneTests()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        self.app = fixture.app
        self.app.windowed_size = DEFAULT_SIZE
        self.app.event_to_output.side_effect = (
            lambda event: (event.x, event.y) if hasattr(event, 'x') else None)

    def open_scene(self, scene):
        scene.enter(self.app)
        self.addCleanup(scene.exit)
        return scene

    @staticmethod
    def keys(scene, *keys):
        for key in keys:
            scene.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=key))

    @staticmethod
    def click(scene, point):
        for kind in (pico.SDL_MOUSEBUTTONDOWN, pico.SDL_MOUSEBUTTONUP):
            scene.handle_event(SimpleNamespace(type=kind, button=pico.SDL_BUTTON_LEFT,
                                               x=point[0], y=point[1]))

    def test_pause_freezes_combat_and_discards_held_and_queued_input(self):
        scene = self.open_scene(CharacterScene(power_supply=True))
        level, actor = scene.level, scene.character
        level.finish_power_entry()
        self.keys(scene, pico.SDLK_d, pico.SDLK_TAB, pico.SDLK_SPACE)
        level.mode.cast_held = True
        level.mode.pending_charge = level.charges[0]
        level.cast_charges = 2
        actor.invulnerability_remaining = level._cast_cooldown = .5
        enemy = level.enemies[0]
        frozen = (actor.collision_position, actor.player.elapsed, enemy.collision_position,
                  enemy.state_remaining, scene.camera_center)

        self.assertTrue(scene.handle_escape())
        self.assertTrue(scene.pause_menu.visible)
        self.assertFalse(scene.map_open or actor.pressed or level.mode.cast_held)
        self.assertIsNone(actor.buffered_action)
        self.assertIsNone(level.mode.pending_charge)
        with patch.object(level.layout, 'interact') as interact:
            self.keys(scene, pico.SDLK_d, pico.SDLK_j, pico.SDLK_r, pico.SDLK_w, pico.SDLK_F11)
            self.click(scene, (10, 10))
            scene.update(.1)
            interact.assert_not_called()
        self.app.set_display.assert_not_called()
        self.assertEqual(frozen, (actor.collision_position, actor.player.elapsed, enemy.collision_position,
                                  enemy.state_remaining, scene.camera_center))
        self.assertEqual((actor.invulnerability_remaining, level._cast_cooldown), (.5, .5))

        self.assertTrue(scene.handle_escape())
        self.assertFalse(scene.pause_menu.visible)
        scene.update(.1)
        self.assertEqual(actor.collision_position, frozen[0])
        self.assertEqual(actor.state, 'idle')
        self.assertAlmostEqual(level._cast_cooldown, .4)
        self.keys(scene, pico.SDLK_d)
        scene.update(.05)
        self.assertGreater(actor.x, frozen[0][0])

    def test_opening_pauses_resumes_and_can_be_restarted(self):
        scene = self.open_scene(CharacterScene(power_supply=True, story_intro=True))
        opening = scene.opening
        scene.update(.5)
        self.assertTrue(scene.handle_escape())
        scene.update(.5)
        self.assertEqual(opening.elapsed, .5)

        self.keys(scene, pico.SDLK_RETURN)
        self.assertFalse(scene.pause_menu.visible)
        scene.update(.5)
        self.assertEqual(opening.elapsed, 1.)

        scene.handle_escape()
        self.keys(scene, pico.SDLK_DOWN, pico.SDLK_RETURN)
        self.assertIsNone(scene.opening)
        self.assertIsNotNone(scene.level.power_entry_effect)
        self.assertFalse(scene.pause_menu.visible)

    def test_settings_switches_display_and_returns_to_paused_menu(self):
        scene = self.open_scene(CharacterScene())
        scene.handle_escape()
        menu = scene.pause_menu
        self.keys(scene, pico.SDLK_DOWN, pico.SDLK_DOWN, pico.SDLK_RETURN)
        self.assertTrue(menu.settings.panel.visible)

        self.keys(scene, pico.SDLK_RETURN)
        self.app.set_display.assert_called_once_with(fullscreen=True)
        self.app.fullscreen = True
        self.app.windowed_size = ALTERNATE_SIZE
        scene.draw()
        self.assertEqual(menu.settings.mode_value.text, 'Fullscreen')
        self.assertEqual(menu.settings.size_value.text, '1024 × 720')

        self.keys(scene, pico.SDLK_DOWN, pico.SDLK_RETURN)
        self.app.set_display.assert_called_with(fullscreen=False, window_size=DEFAULT_SIZE)
        scene.handle_escape()
        self.assertTrue(menu.visible)
        self.assertFalse(menu.settings.panel.visible)
        self.assertTrue(menu.open_settings.focused)

    def test_region_restart_after_death_and_mouse_return_to_title(self):
        scene = self.open_scene(RegionScene('storage'))
        scene.level.enter_room('S02', 'S01')
        actor = scene.character
        actor.hp = 0
        self.assertTrue(scene.handle_escape())
        with patch.object(scene, '_use_passage') as use_passage:
            self.keys(scene, pico.SDLK_w)
            use_passage.assert_not_called()
        self.keys(scene, pico.SDLK_DOWN, pico.SDLK_RETURN)
        self.assertFalse(scene.pause_menu.visible)
        scene = self.open_scene(self.app.change_scene.call_args.args[0])
        self.assertIsNot(scene.character, actor)
        self.assertEqual(scene.character.hp, actor.MAX_HP)
        self.assertEqual(scene.active_room, scene.level.layout.start_room)
        self.assertTrue(scene.level.power_supply)

        scene.handle_escape()
        transform = scene.pause_menu.transform
        width, height = transform.logical_size
        self.click(scene, transform.point(width / 2 - 170, height / 2 + 140))
        title = self.app.change_scene.call_args.args[0]
        self.assertIsInstance(title, TitleScene)
        self.open_scene(title)
        self.keys(title, pico.SDLK_DOWN, pico.SDLK_RETURN)
        self.assertTrue(title.settings.panel.visible)
        self.assertTrue(title.handle_escape())
        self.keys(title, pico.SDLK_UP, pico.SDLK_RETURN)
        new_game = self.app.change_scene.call_args.args[0]
        self.assertTrue(new_game.level.power_supply)
