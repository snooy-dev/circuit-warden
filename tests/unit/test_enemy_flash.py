import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pico2d.pico2d as pico

from game.character import GROUND_Y
from game.enemy import (HIT_REACTION_SECONDS, HIT_RECOIL_SPEED, CoilSentry, CoolingFan, DiodeHopper, Enemy, PowerAssembly)
from game_framework import Collider, GameObject, ImageRef, Level, SpriteClip, SpriteFrame


class EnemyFeedbackTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(pico, 'renderer', object(), create=True))
        self.level = Level()
        self.level.player = SimpleNamespace(x=1000, y=1000)
        self.level.layout = SimpleNamespace(_visible_room=lambda: 'test')
        self.level.open()
        self.addCleanup(self.level.close)
        image = ImageRef(Path('body'), SimpleNamespace(w=64, h=64))
        self.mask = image.flash_image = ImageRef(Path('flash'), SimpleNamespace(w=64, h=64))
        self.frame = SpriteFrame(image, (16, 16, 32, 40), (.4, .8))
        idle = SpriteClip((self.frame,), (.6,))
        self.clips = dict(idle=idle, recover=idle, bolt=idle)

    def spawn_recovering(self, kind=Enemy, **kwargs):
        enemy = self.level.spawn(kind(self.clips, **kwargs))
        enemy.state, enemy.state_remaining = 'recover', 1.
        enemy.x_limits = (-1000, 1000)  # 지형 없는 효과 단위 검사에서는 순찰 지지면을 별도로 지정한다.
        return enemy

    def test_white_flash_preserves_frame_position_size_flip_and_sprite_opacity(self):
        enemy = self.spawn_recovering(CoolingFan, position=(34, -10))
        enemy.take_hit()
        for elapsed, opacity in ((0., None), (.005, .425), (.01, .85), (.015, .85),
                                 (.195, .425), (HIT_REACTION_SECONDS, None)):
            with self.subTest(elapsed=elapsed), patch('game.enemy.draw_sprite') as draw:
                enemy.hit_remaining = HIT_REACTION_SECONDS - elapsed
                enemy.render_items()[0].drawable(None, .8)
                body, *flash = draw.call_args_list
                self.assertEqual(body.args, (self.frame, None, (34, -10), (64, 80), .8))
                self.assertEqual(body.kwargs, {'flip_x': True})
                if opacity is None:
                    self.assertEqual(flash, [])
                    continue
                overlay, = flash
                self.assertIs(overlay.args[0].image, self.mask)
                self.assertEqual(overlay.args[0].rect, self.frame.rect)
                self.assertEqual(overlay.args[0].pivot, self.frame.pivot)
                self.assertEqual(overlay.args[1:4], body.args[1:4])
                self.assertAlmostEqual(overlay.args[4], .8 * opacity)
                self.assertEqual(overlay.kwargs, body.kwargs)

    def test_regular_recoil_continues_in_the_original_direction_after_repeat_hit(self):
        enemy = self.spawn_recovering(DiodeHopper, position=(0, GROUND_Y))
        enemy.take_hit(1)
        self.level.update(.05)
        enemy.take_hit(-1)
        self.assertEqual(enemy.hp, 1)
        self.assertAlmostEqual(enemy._recoil_remaining, .10)
        self.assertAlmostEqual(enemy.hit_remaining, HIT_REACTION_SECONDS)
        self.level.update(.15)
        self.assertAlmostEqual(enemy.x, HIT_RECOIL_SPEED * .15)
        self.assertAlmostEqual(enemy.state_remaining, .95)

    def test_fan_recoils_longer_and_stationary_types_keep_their_no_recoil_rule(self):
        fan = self.spawn_recovering(CoolingFan, position=(0, GROUND_Y))
        fan.take_hit(-1)
        self.level.update(.20)
        self.assertAlmostEqual(fan.x, -HIT_RECOIL_SPEED * .20)
        self.assertAlmostEqual(fan._recoil_remaining, .05)
        self.level.update(.10)
        self.assertAlmostEqual(fan.x, -HIT_RECOIL_SPEED * .25)
        self.assertAlmostEqual(fan.state_remaining, .95)
        for kind in (CoilSentry, PowerAssembly):
            with self.subTest(kind=kind):
                enemy = self.spawn_recovering(kind, position=(0, GROUND_Y), room='test', x_limits=(-200, 200))
                enemy.take_hit(1)
                enemy.take_hit((0, -1))
                self.assertEqual(enemy.hp, kind.MAX_HP - 2)
                self.assertEqual(enemy._recoil_remaining, 0)

    def test_downward_recoil_moves_before_the_floor_and_stops_on_contact(self):
        floor = GameObject()
        floor.colliders = (Collider((-200, -10, 200, 0), 'terrain', blocks={'enemy'}),)
        self.level.spawn(floor)
        fan = self.spawn_recovering(CoolingFan, position=(0, 35), room='test')
        grounded = self.spawn_recovering(position=(0, GROUND_Y))
        fan.take_hit((0, -1))
        grounded.take_hit((0, -1))
        self.level.update(.10)
        self.assertAlmostEqual(fan.y, 0.)
        self.assertEqual(grounded.y, GROUND_Y)
        moving, waiting = fan.motion
        self.assertAlmostEqual(moving[0][1], 35 / HIT_RECOIL_SPEED)
        self.assertEqual(moving[2], (0, -35))
        self.assertEqual(waiting[0], (moving[0][1], .10))
        self.assertEqual(waiting[2], (0, 0))
