"""도약형의 착지 자세가 실제 접촉에서 시작되고 상태 경계를 이어가는지 검증한다."""

import unittest
from unittest.mock import patch

import pico2d.pico2d as pico

from game.enemy import DiodeHopper
from game_framework import SpriteClip, SpriteFrame
from tests.unit import test_field_enemy_behaviors as field


class DiodeMotionTests(unittest.TestCase):
    add_terrain = staticmethod(field.FieldEnemyBehaviorTests.add_terrain)

    def setUp(self):
        self.enterContext(patch.object(pico, 'renderer', object(), create=True))

    def make_hopper(self, ceiling=False, wall=False):
        level, enemy = field.FieldEnemyBehaviorTests.make_enemy(self, DiodeHopper)
        image = enemy.clips['recover'].frames[0].image
        frames = tuple(SpriteFrame(image, (i * 4, 0, 4, 4)) for i in range(6))
        flight = tuple(SpriteFrame(image, (i * 4, 4, 4, 4)) for i in range(6))
        enemy.clips['charge'] = SpriteClip(flight, (.055, .105, .125, .125, .12, .11), loop=False)
        enemy.clips['recover'] = SpriteClip(frames, (.07, .11, .12, .15, .15, .20), loop=False)
        field.FieldEnemyBehaviorTests.start_attack(enemy)
        if ceiling:
            self.add_terrain(level, (-100, 85, 200, 86))
        if wall:
            self.add_terrain(level, (60, 0, 61, 180))
        return enemy

    def test_ascending_ceiling_contact_tucks_until_touchdown_but_a_wall_does_not(self):
        blocked = self.make_hopper(ceiling=True)
        wall = self.make_hopper(wall=True)
        open_air = self.make_hopper()
        step = 1 / 120
        self.assertFalse(blocked._ceiling_blocked)
        for _ in range(20):
            for enemy in (blocked, wall, open_air):
                enemy.update(step)

        self.assertTrue(blocked._ceiling_blocked)
        self.assertFalse(blocked._landed)
        self.assertEqual(blocked.state, 'charge')
        self.assertIsNot(blocked.animation.frame, blocked.clips['charge'].frames[0])
        self.assertIs(blocked.frame, blocked.clips['charge'].frames[0])
        self.assertFalse(wall._ceiling_blocked)
        self.assertFalse(open_air._ceiling_blocked)
        self.assertIs(wall.frame, wall.animation.frame)
        self.assertIs(open_air.frame, open_air.animation.frame)
        self.assertLessEqual(wall.hurt_box[2], 60)

        while not blocked._landed and blocked.state == 'charge':
            blocked.update(step)
        self.assertTrue(blocked._landed)
        self.assertIs(blocked.frame, blocked.clips['recover'].frames[0])

    def test_early_touchdown_switches_to_recover_and_keeps_its_age_at_state_boundary(self):
        enemy = self.make_hopper(ceiling=True)
        step = 1 / 120
        for _ in range(70):
            enemy.update(step)
            if enemy._landed:
                break

        recovery = enemy.clips['recover'].frames
        self.assertEqual(enemy.state, 'charge')
        self.assertTrue(enemy._landed)
        self.assertAlmostEqual(enemy.y, enemy.floor)
        self.assertIs(enemy.frame, recovery[0])
        enemy.update(step)
        self.assertTrue(enemy.motion)
        self.assertTrue(all(motion[3] is None for motion in enemy.motion))

        enemy.update(enemy.state_remaining - step)
        pre_transition = recovery.index(enemy.frame)
        self.assertGreater(pre_transition, 0)
        enemy.update(2 * step)
        self.assertEqual(enemy.state, 'recover')
        self.assertGreaterEqual(recovery.index(enemy.frame), pre_transition)

    def test_sampling_body_frames_does_not_mutate_position_or_attack_motion(self):
        viewed, control = self.make_hopper(), self.make_hopper()
        height = 0.
        for _ in range(90):
            viewed.update(1 / 120)
            control.update(1 / 120)
            height = max(height, viewed.y)
            self.assertIs(viewed.frame, viewed.frame)
            self.assertEqual(viewed.collision_position, control.collision_position)
            self.assertEqual(viewed.motion, control.motion)
            self.assertEqual(viewed.state_remaining, control.state_remaining)
        self.assertAlmostEqual(height, viewed.JUMP_HEIGHT, delta=.01)
        self.assertAlmostEqual(viewed.x, 120.)
        self.assertAlmostEqual(viewed.y, 0.)
