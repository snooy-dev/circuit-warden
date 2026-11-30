"""테스트 보스전 진입·반복·장면 수명 검사."""
from types import SimpleNamespace
import unittest

import pico2d.pico2d as pico

from game.scene import CharacterScene
from game.region_scene import RegionScene
from game_framework.collision import overlaps
from tests.integration import test_character_scene


class BossTestHotkeyTests(unittest.TestCase):
    setUp = test_character_scene.CharacterSceneTests.setUp

    def test_death_respawns_into_fresh_boss_test(self):
        from game.player_death import DEATH_SECONDS
        scene = CharacterScene(power_supply=True, boss_test=True)
        scene.enter(self.app)
        try:
            scene.character.hp = 0
            scene.update(DEATH_SECONDS)
            fresh = self.app.change_scene.call_args.args[0]
            self.assertTrue(fresh.boss_test and fresh.respawning)
        finally:
            scene.exit()
        fresh.enter(self.app)
        try:
            self.assertEqual(fresh.level.layout.room_at(fresh.character.center), fresh.level.boss.room)
            self.assertEqual(fresh.character.hp, fresh.character.MAX_HP)
            self.assertEqual(fresh.level.boss.hp, fresh.level.boss.MAX_HP)
        finally:
            fresh.exit()

    def test_f8_from_all_areas_and_paused_or_dead_opening(self):
        self.assertEqual(pico.TTF_Init(), 0)
        self.addCleanup(pico.TTF_Quit)
        factories = (CharacterScene, lambda: CharacterScene(power_supply=True, story_intro=True),
                     lambda: RegionScene('storage'), lambda: RegionScene('cooling'))
        for factory in factories:
            with self.subTest(factory=factory):
                scene = factory()
                scene.enter(self.app)
                scene.character.hp = 0
                scene.handle_escape()
                try:
                    event = SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_F8, repeat=1)
                    self.app.change_scene.reset_mock()
                    scene.handle_event(event)
                    self.app.change_scene.assert_not_called()
                    event.repeat = 0
                    scene.handle_event(event)
                    scene.handle_event(event)
                    self.app.change_scene.assert_called_once()
                    destination = self.app.change_scene.call_args.args[0]
                finally:
                    scene.exit()
                destination.enter(self.app)
                try:
                    level, actor = destination.level, destination.character
                    self.assertEqual(level.layout.room_at(actor.center), level.boss.room)
                    self.assertTrue(actor.grounded and actor.can_place_center(actor.center))
                    self.assertFalse(overlaps(actor.hurt_box, level.boss.hurt_box))
                    self.assertEqual(actor.hp, actor.MAX_HP)
                    self.assertTrue(actor.induction_jump and level.layout.power_restored)
                    self.assertIn(level.layout.boss_gate, level.layout.closed_shutters)
                    self.assertIsNone(destination.opening)
                    actor.hp = 0
                    level.boss.take_hit(level.boss.MAX_HP)
                    destination.handle_escape()
                    destination.restart_from_pause()
                    self.assertEqual(level.boss.hp, level.boss.MAX_HP)
                    self.assertEqual(destination.character.hp, actor.MAX_HP)
                    self.assertEqual(level.layout.room_at(destination.character.center), level.boss.room)
                    self.assertFalse(destination.pause_menu.visible)
                    destination.draw()
                finally:
                    destination.exit()
