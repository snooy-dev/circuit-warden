"""사망·정지·장면 교체·새 게임 상태의 연결 검사."""
import ctypes
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import pico2d.pico2d as pico

from game.player_death import DEATH_SECONDS, RESPAWN_FADE_SECONDS
from game.region_scene import RegionScene
from game.scene import CharacterScene
from game.service_passage import ServiceRun
from tests.integration import test_character_scene


class PlayerDeathTests(unittest.TestCase):
    def setUp(self):
        test_character_scene.CharacterSceneTests.setUp(self)
        self.assertEqual(pico.TTF_Init(), 0)
        self.addCleanup(pico.TTF_Quit)

    def open_scene(self, scene):
        scene.enter(self.app)
        self.addCleanup(scene.exit)
        if scene.level.power_entry_effect is not None:
            scene.level.finish_power_entry()
        return scene

    def key(self, scene, key):
        scene.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=key))

    def kill(self, scene):
        scene.character.hp = 1
        self.assertTrue(scene.character.take_hit(-1))
        scene.update(0)

    def test_all_areas_reset_everything_at_original_game_start(self):
        factories = (CharacterScene, lambda: CharacterScene(power_supply=True),
                     lambda: RegionScene('storage'), lambda: RegionScene('cooling'))
        for factory in factories:
            with self.subTest(factory=factory):
                self.app.change_scene.reset_mock()
                scene = self.open_scene(factory())
                run = scene.service_run
                run.power['boss_defeated'] = True
                run.opened.add('S02')
                run.completed = run.induction = run.buffer = True
                run.enemy_hp = (0,)
                run.region_enemy_hp['S01'] = (0,)
                run.standby_enemy_hp = (0,)
                scene.character.induction_jump = True
                scene.level.cast_charges = 0
                scene.level._cast_cooldown = 4
                scene.level.enemies[0].hp = 0
                scene.level.enemies[0].destroy()
                self.kill(scene)
                scene.update(DEATH_SECONDS - .01)
                self.app.change_scene.assert_not_called()
                scene.update(.02)
                self.app.change_scene.assert_called_once()
                fresh = self.app.change_scene.call_args.args[0]
                self.assertEqual(fresh.service_run, ServiceRun())
                scene.update(2)
                self.app.change_scene.assert_called_once()
                self.open_scene(fresh)
                self.assertTrue(fresh.level.power_supply)
                self.assertEqual(fresh.character.collision_position, fresh.level.layout.player_start)
                self.assertEqual(fresh.character.hp, 5)
                self.assertEqual((fresh.level.cast_charges, fresh.level._cast_cooldown), (3, 0))
                self.assertFalse(fresh.character.induction_jump or fresh.character.pressed)
                self.assertIsNone(fresh.opening)
                self.assertFalse(any(getattr(fresh.level.layout, name) for name in (
                    'power_restored', 'hatch_released', 'boss_defeated', 'reached_output',
                    'induction', 'buffer_cell')))
                self.assertTrue(all(enemy.hp == enemy.MAX_HP for enemy in fresh.level.enemies))
                start = fresh.character.collision_position
                self.key(fresh, pico.SDLK_d)
                fresh.update(RESPAWN_FADE_SECONDS)
                self.assertEqual(fresh.character.collision_position, start)
                self.key(fresh, pico.SDLK_d)
                fresh.update(.05)
                self.assertGreater(fresh.character.x, start[0])

    def test_death_clears_actions_and_pause_freezes_both_fades(self):
        scene = self.open_scene(CharacterScene(power_supply=True))
        scene.level.cast_charge()
        scene.level.mode.pending_charge = scene.level.charges[0]
        self.key(scene, pico.SDLK_d)
        scene.map_open = True
        self.kill(scene)
        self.assertFalse(scene.map_open or scene.character.pressed or scene.level.skill_charges)
        self.assertIsNone(scene.level.mode.pending_charge)
        with patch.object(scene.level.layout, 'interact') as interact:
            for key in (pico.SDLK_w, pico.SDLK_TAB, pico.SDLK_r, pico.SDLK_j):
                self.key(scene, key)
            interact.assert_not_called()
        self.assertFalse(scene.map_open)
        scene.update(.8)
        scene.handle_escape()
        scene.update(10)
        self.assertEqual(scene.death.elapsed, .8)
        self.app.change_scene.assert_not_called()
        scene.draw()
        scene.handle_escape()
        scene.update(.51)
        fresh = self.open_scene(self.app.change_scene.call_args.args[0])
        fresh.handle_escape()
        fresh.update(10)
        self.assertEqual(fresh.respawn_fade, RESPAWN_FADE_SECONDS)
        fresh.handle_escape()
        fresh.update(RESPAWN_FADE_SECONDS)
        self.assertEqual(fresh.respawn_fade, 0)

    def test_lethal_pit_and_menu_restart_use_same_full_reset_once(self):
        scene = self.open_scene(RegionScene('storage'))
        scene.level.enter_room('S04')
        pit = scene.level.pits.rooms['S04'][0]
        actor = scene.character
        actor.hp = 1
        actor.x, actor.y = (pit['left'] + pit['right']) / 2, pit['bottom'] - 1
        scene.update(0)
        self.assertIsNotNone(scene.death)
        with patch.object(scene, '_use_passage') as passage:
            self.key(scene, pico.SDLK_w)
            passage.assert_not_called()
        scene.update(.3)
        scene.restart_from_pause()
        fresh = self.open_scene(self.app.change_scene.call_args.args[0])
        self.assertTrue(fresh.level.power_supply)
        self.assertEqual(fresh.service_run, ServiceRun())
        scene.update(2)
        self.app.change_scene.assert_called_once()

    def test_blackout_covers_world_and_hud_then_new_scene_fades_in(self):
        scene = self.open_scene(CharacterScene())
        self.kill(scene)
        for dt in (0, .2, .55, .49):
            scene.update(dt)
            scene.draw()
        rgba = (ctypes.c_ubyte * (800 * 600 * 4))()
        self.assertEqual(pico.SDL_RenderReadPixels(self.renderer, None,
                        pico.SDL_PIXELFORMAT_RGBA32, rgba, 800 * 4), 0)
        pixels = bytes(rgba)
        self.assertFalse(any(pixels[0::4]) or any(pixels[1::4]) or any(pixels[2::4]))
        scene.update(.1)
        fresh = self.open_scene(self.app.change_scene.call_args.args[0])
        fresh.draw()
        fresh.update(RESPAWN_FADE_SECONDS)
        fresh.draw()
        self.assertEqual(pico.SDL_RenderReadPixels(self.renderer, None,
                        pico.SDL_PIXELFORMAT_RGBA32, rgba, 800 * 4), 0)
        self.assertTrue(any(bytes(rgba)[0::4]))
