import math
import unittest
from unittest.mock import patch

from game.effects import TransientEffect
from game.impact_effects import (ARC_SECONDS, BODY_HEIGHT, CORPSE_SECONDS, ELECTRIC, METAL,
                                 FallenEnemy, ImpactBurst)
from game_framework import Level


class ImpactBurstTests(unittest.TestCase):
    def test_electric_and_metal_fragments_follow_the_attack_cone(self):
        for direction in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            with (
                self.subTest(direction=direction),
                patch('game.impact_effects._draw_streak') as streak,
                patch('game.impact_effects.draw_rect') as rect,
            ):
                burst = ImpactBurst((120, -20), direction)
                burst.render_items()[0].drawable(None, 1.0)
                self.assertEqual(streak.call_count, 5)  # 충격선 2개 및 전기 파편 3개
                self.assertEqual(rect.call_count, 2)
                self.assertTrue(all(call.args[5] == ELECTRIC for call in streak.call_args_list))
                self.assertTrue(all(call.args[2] == METAL for call in rect.call_args_list))
                origins = [call.args[1] for call in streak.call_args_list[2:]]
                for call in rect.call_args_list:
                    left, bottom, right, top = call.args[1]
                    origins.append(((left + right) / 2, (bottom + top) / 2))
                for x, y in origins:
                    dx, dy = x - 120, y + 20
                    alignment = (dx * direction[0] + dy * direction[1]) / math.hypot(dx, dy)
                    self.assertGreaterEqual(alignment, math.cos(math.radians(40)))

    def test_kill_grows_debris_and_the_first_flash_stays_narrow(self):
        with patch('game.impact_effects.draw_rect') as rect:
            normal = ImpactBurst((0, 0), (1, 0))
            normal.render_items()[0].drawable(None, 1.0)
            metal = [call.args[1] for call in rect.call_args_list if call.args[2] == METAL]
            normal_width = max(right - left for left, _, right, _ in metal)
            rect.reset_mock()

            strong = ImpactBurst((0, 0), (1, 0), strong=True)
            strong.render_items()[0].drawable(None, 1.0)
            metal = [call.args[1] for call in rect.call_args_list if call.args[2] == METAL]
            self.assertEqual(len(metal), 3)
            self.assertTrue(all(right - left > normal_width for left, _, right, _ in metal))
            bounds = [call.args[1] for call in rect.call_args_list]
            self.assertTrue(all(max(right - left, top - bottom) < BODY_HEIGHT * .08
                                for left, bottom, right, top in bounds))

    def test_streak_fades_before_particles_and_level_reaps_both_strengths(self):
        level = Level()
        level.open()
        self.addCleanup(level.close)
        normal = level.spawn(ImpactBurst((0, 0), (1, 0)))
        strong = level.spawn(ImpactBurst((0, 0), (1, 0), strong=True))
        self.assertIsInstance(normal, TransientEffect)
        level.update(ARC_SECONDS)
        with (patch('game.impact_effects._draw_streak') as streak,
              patch('game.impact_effects.draw_rect')):
            normal.render_items()[0].drawable(None, 1.0)
        self.assertEqual(streak.call_count, 3)
        self.assertTrue(all(0 < call.args[6] < 1 for call in streak.call_args_list))

        level.update(normal.duration)
        self.assertEqual(level.objects, (strong,))
        self.assertEqual(normal.render_items(), ())
        level.update(strong.duration)
        self.assertEqual(level.objects, ())
        self.assertEqual(strong.render_items(), ())


class FallenEnemyTests(unittest.TestCase):
    def test_snapshot_launch_arcs_fade_and_leave_no_collision_object(self):
        frame = object()
        level = Level()
        level.open()
        self.addCleanup(level.close)
        for direction, angle in (((1, 0), 60), ((-1, 0), 120), ((0, -1), -90)):
            with self.subTest(direction=direction), patch('game.impact_effects.draw_sprite') as draw:
                corpse = level.spawn(FallenEnemy(frame, (150, 30), (104, 66), -1, direction))
                self.assertIsInstance(corpse, TransientEffect)
                self.assertEqual(corpse.colliders, ())
                self.assertAlmostEqual(math.degrees(math.atan2(corpse.velocity[1], corpse.velocity[0])), angle)
                corpse.render_items()[0].drawable(None, .8)
                draw.assert_called_once_with(frame, None, (150, 30), (104, 66), .8, flip_x=True, angle=0)

                level.update(.10)
                corpse.render_items()[0].drawable(None, .8)
                x, y = draw.call_args.args[2]
                if direction[0]:
                    self.assertGreater((x - 150) * direction[0], 0)
                    self.assertGreater(y, 30)
                else:
                    self.assertEqual(x, 150)
                    self.assertLess(y, 30)
                self.assertNotEqual(draw.call_args.kwargs['angle'], 0)

                level.update(.25)
                corpse.render_items()[0].drawable(None, .8)
                _, y_later = draw.call_args.args[2]
                self.assertLess(y_later, y)
                self.assertTrue(0 < draw.call_args.args[4] < .8)
                level.update(CORPSE_SECONDS)
                self.assertEqual(level.objects, ())
                self.assertEqual(corpse.render_items(), ())
