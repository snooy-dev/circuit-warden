"""v8 효과가 게임 시계·취소·방향을 따르는지 검사한다."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import pico2d.pico2d as pico

from game.character import GROUND_Y
from game.scene import CharacterScene
from . import test_character_scene


class ElectricSlashTests(unittest.TestCase):
    setUp = test_character_scene.CharacterSceneTests.setUp

    def scene(self, down=False):
        scene = CharacterScene()
        scene.enter(self.app)
        self.addCleanup(scene.exit)
        scene.level.enemy.destroy()
        scene.update(0)
        actor = scene.character
        if down:
            actor.y = GROUND_Y + 180
            actor._begin_fall()
            actor.control(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_s))
        actor.control(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_j))
        scene.update(0)
        actor.control(SimpleNamespace(type=pico.SDL_KEYUP, key=pico.SDLK_j))
        return scene, actor

    def rendered(self, scene, actor):
        with patch('game.character.draw_sprite') as draw:
            actor._draw(scene.transform, 1)
        return draw.call_args_list

    def test_first_visible_active_end_and_finish_follow_game_clock(self):
        for down, windup, active_end, duration in ((False, .02, .1, .35), (True, .03, .12, .21)):
            with self.subTest(down=down):
                scene, actor = self.scene(down)
                clip = actor.clips['down_fx' if down else 'ground_fx']
                self.assertEqual(len(clip.frames), 19)
                self.assertAlmostEqual(sum(clip.durations), duration)
                self.assertIs(self.rendered(scene, actor)[-1].args[0], clip.frames[0])
                scene.update(windup)
                self.assertIs(self.rendered(scene, actor)[-1].args[0], clip.frames[1])
                scene.update(active_end - windup)
                self.assertIs(self.rendered(scene, actor)[-1].args[0], clip.frames[7])
                scene.update(duration - active_end + .001)
                self.assertEqual(len(self.rendered(scene, actor)), 1)

    def test_freeze_and_repeated_draw_do_not_advance_effect(self):
        scene, actor = self.scene()
        scene.update(.06)
        before = self.rendered(scene, actor)
        actor.impact_frozen = True
        actor.update(.2)
        self.assertEqual(self.rendered(scene, actor), before)
        self.assertEqual(self.rendered(scene, actor), before)

    def test_interruptions_remove_old_effect_immediately(self):
        for action in ('hurt', 'dash', 'teleport'):
            with self.subTest(action=action):
                scene, actor = self.scene()
                scene.update(.11)
                if action == 'hurt':
                    actor.take_hit()
                    self.assertEqual(actor.state, 'hurt')
                elif action == 'dash':
                    actor.control(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_LSHIFT))
                    scene.update(0)
                    self.assertEqual(actor.state, 'dash')
                else:
                    actor.teleport((actor.x + 200, actor.center[1]))
                frames = [call.args[0] for call in self.rendered(scene, actor)]
                self.assertFalse(any(frame in actor.clips['ground_fx'].frames for frame in frames))


if __name__ == '__main__':
    unittest.main()
