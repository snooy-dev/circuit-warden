"""적 표시와 피격 마스크는 같은 2×2 픽셀 격자를 사용한다."""

from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import pico2d.pico2d as pico

from game.enemy import ENEMY_TYPES, HIT_REACTION_SECONDS, Enemy
from game.impact_effects import AssemblyCollapse, FallenEnemy
from game_framework import ImageRef, SpriteFrame


class EnemyPixelGridTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(pico, 'renderer', object(), create=True))
        self.sprite = ImageRef(Path('body.png'), SimpleNamespace(w=88, h=48))
        self.mask = ImageRef(Path('flash.png'), SimpleNamespace(w=88, h=48))
        self.sprite.flash_image = self.mask
        self.frame = SpriteFrame(self.sprite, (44, 0, 44, 48), (.5, .8125))
        self.stage = object()

    def test_enemy_body_and_flash_share_anchor_pivot_scale_and_mirror(self):
        anchor = (-137.75, 82.25)
        for kind, enemy_type in ENEMY_TYPES.items():
            for facing in (-1, 1):
                with self.subTest(kind=kind, facing=facing):
                    enemy = SimpleNamespace(frame=self.frame, DRAW_SCALE=enemy_type.DRAW_SCALE,
                                            collision_position=anchor, facing=facing,
                                            hit_remaining=HIT_REACTION_SECONDS - .05)
                    with patch('game.enemy.draw_sprite') as draw:
                        Enemy._draw(enemy, self.stage, .8)

                    body, flash = draw.call_args_list
                    self.assertIs(body.args[0], self.frame)
                    self.assertIs(flash.args[0].image, self.mask)
                    self.assertEqual((flash.args[0].rect, flash.args[0].pivot), (self.frame.rect, self.frame.pivot))
                    for call in (body, flash):
                        self.assertEqual(call.args[1:4], (self.stage, anchor, (88, 96)))
                        self.assertEqual(call.kwargs, {'flip_x': facing < 0})
                    self.assertGreater(flash.args[4], 0.)
                    self.assertLess(flash.args[4], body.args[4])

    def test_general_corpse_drifts_and_fades_without_rotating_the_frame(self):
        corpse = FallenEnemy(self.frame, (112, 70), (88, 96), -1, (1, 0))
        with patch('game.impact_effects.draw_sprite') as draw:
            corpse._draw(self.stage, 1.)
            corpse.update(.24)
            corpse._draw(self.stage, 1.)
        first, moving = draw.call_args_list
        self.assertEqual(first.args, (self.frame, self.stage, (112., 70.), (88, 96), 1.))
        self.assertGreater(moving.args[2][0], 112)
        self.assertGreater(moving.args[2][1], 70)
        self.assertEqual(moving.args[3], (88, 96))
        self.assertTrue(0. < moving.args[4] < 1.)
        self.assertEqual(moving.kwargs, {'flip_x': True})

    def test_boss_corpse_sinks_without_rotating_or_removing_ground_effects(self):
        boss = SimpleNamespace(frame=self.frame, x=-40, y=120, floor=10, DRAW_SCALE=2,
                               facing=-1, BODY_DRAW_ORDER=0, room='test')
        effects = {'boss-death': object()}
        collapse = AssemblyCollapse(boss, effects)
        collapse.update(.50)
        with (patch('game.impact_effects.draw_sprite') as draw,
              patch('game.impact_effects.draw_enemy_death') as death):
            collapse._draw(self.stage, 1.)
        self.assertEqual(collapse.position, (-40, 10.))
        self.assertEqual(draw.call_args.args[:2], (self.frame, self.stage))
        self.assertEqual(draw.call_args.args[2], (-40, 10. - 16. * .50 / .65))
        self.assertEqual(draw.call_args.args[3:5], ((88, 96), 1.))
        self.assertEqual(draw.call_args.kwargs, {'flip_x': True})
        death.assert_called_once_with(collapse, effects, self.stage, 1., 'back')
