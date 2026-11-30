"""도약·수평탄의 예고, 지형 스윕, 방 이탈과 시간 분할 회귀 검사."""

import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pico2d.pico2d as pico

from game.enemy import CoilSentry, DiodeHopper
from game_framework import Collider, GameObject, ImageRef, Level, SpriteClip, SpriteFrame
from game_framework.collision import overlaps
from tests.unit.test_basic_enemy import CombatFixture


class FieldEnemyBehaviorTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(pico, 'renderer', object(), create=True))

    def make_enemy(self, kind, *, floor=(-400, -20, 400, 0), limits=(-350, 350)):
        level = Level()
        level.open()
        self.addCleanup(level.close)
        level.player = SimpleNamespace(x=120, y=0)
        level.layout = SimpleNamespace(visible='room', rooms={'room': (-400, -100, 400, 250)})
        level.layout._visible_room = lambda: level.layout.visible
        self.add_terrain(level, floor)
        image = ImageRef(Path('synthetic'), SimpleNamespace(w=32, h=38))
        frame = SpriteFrame(image, (0, 0, 32, 38), (.5, 1))
        clips = {name: SpriteClip((frame,), (max(kind.TIMINGS.get(name, .1), .1),),
                                  loop=name in kind.LOOP_CLIPS) for name in kind.CLIP_NAMES}
        enemy = level.spawn(kind(clips, position=(0, 0), x_limits=limits, room='room'))
        return level, enemy

    @staticmethod
    def add_terrain(level, bounds):
        terrain = GameObject()
        terrain.colliders = (Collider(bounds, 'terrain', blocks={'enemy'}),)
        return level.spawn(terrain)

    @staticmethod
    def start_attack(enemy):
        enemy.update(enemy.TIMINGS['idle'] + .001)
        enemy.update(enemy.state_remaining)

    def test_hopper_warns_then_arcs_in_locked_direction_and_lands(self):
        level, enemy = self.make_enemy(DiodeHopper)
        enemy.update(.19)
        self.assertEqual(enemy.state, 'windup')
        self.assertEqual(enemy.collision_position, (0, 0))
        self.assertTrue(all(m[3] is None for m in enemy.motion))
        level.player.x = -100
        enemy.update(enemy.state_remaining)
        enemy.update(.32)
        self.assertAlmostEqual(enemy.y, 72)
        self.assertGreater(enemy.x, 0)
        self.assertTrue(any(m[3] == enemy._charge_id and m[2][1] > 0 for m in enemy.motion))
        enemy.update(.32)
        self.assertEqual(enemy.state, 'recover')
        self.assertAlmostEqual(enemy.y, 0)
        self.assertAlmostEqual(enemy.x, 140.8)
        self.assertEqual(enemy.hp, 2)

    def test_hopper_sweeps_thin_wall_and_ceiling_without_crossing(self):
        for bounds in ((60, 0, 61, 180), (-100, 85, 200, 86)):
            with self.subTest(bounds=bounds):
                level, enemy = self.make_enemy(DiodeHopper)
                self.start_attack(enemy)
                self.add_terrain(level, bounds)
                enemy.update(.64)
                self.assertEqual(enemy.state, 'recover')
                self.assertAlmostEqual(enemy.y, 0)
                for _, position, movement, _ in enemy.motion:
                    end = tuple(a + b for a, b in zip(position, movement))
                    self.assertFalse(overlaps(enemy.body.bounds_at(position), bounds))
                    self.assertFalse(overlaps(enemy.body.bounds_at(end), bounds))
                if bounds[0] == 60:
                    self.assertLessEqual(enemy.hurt_box[2], 60)

    def test_hopper_stays_on_connected_original_platform_and_returns_home(self):
        level, enemy = self.make_enemy(DiodeHopper, floor=(-80, -20, 90, 0))
        self.add_terrain(level, (120, -20, 300, 0))
        self.start_attack(enemy)
        enemy.update(.64)
        self.assertEqual(enemy.x_limits, (-41, 51))
        self.assertLessEqual(enemy.x, 51)
        self.assertAlmostEqual(enemy.y, 0)
        level.player.x = 1000
        enemy.update(3)
        self.assertAlmostEqual(enemy.x, enemy.home_x)
        self.assertAlmostEqual(enemy.y, enemy.floor)
        self.assertTrue(all(m[3] is None for m in enemy.motion))

    def test_hopper_recoil_suspends_jump_clock_and_retains_sword_damage(self):
        _, enemy = self.make_enemy(DiodeHopper)
        self.start_attack(enemy)
        enemy.update(.1)
        remaining, height = enemy.state_remaining, enemy.y
        enemy.take_hit(-1)
        enemy.update(.065)
        self.assertEqual(enemy.hp, 1)
        self.assertAlmostEqual(enemy.state_remaining, remaining)
        self.assertAlmostEqual(enemy.y, height)
        self.assertTrue(all(m[3] is None for m in enemy.motion))
        enemy.take_hit()
        self.assertIsNone(enemy.level)

    def test_hopper_falls_off_raised_landing_when_returning_home(self):
        level, enemy = self.make_enemy(DiodeHopper)
        ledge = (100, 0, 200, 40)
        self.add_terrain(level, ledge)
        level.player.y = 40
        self.start_attack(enemy)
        enemy.update(.64)
        self.assertAlmostEqual(enemy.y, 40)
        level.player.x = 1000
        falling = False
        for _ in range(400):
            enemy.update(.01)
            self.assertFalse(overlaps(enemy.body.bounds_at(enemy.collision_position), ledge))
            if enemy.x + 26 < 100 and 0 < enemy.y < 40:
                falling = True
            self.assertTrue(all(m[3] is None for m in enemy.motion))
        self.assertTrue(falling)
        self.assertAlmostEqual(enemy.x, enemy.home_x)
        self.assertAlmostEqual(enemy.y, enemy.floor)

    def test_sentry_warns_then_emits_one_horizontal_bolt_with_harmless_body(self):
        level, enemy = self.make_enemy(CoilSentry)
        enemy.update(.19)
        self.assertEqual(enemy.state, 'windup')
        self.assertIsNone(enemy.bolt)
        self.assertEqual(enemy.extra_attacks, [])
        level.player.x = -120
        enemy.update(enemy.state_remaining)
        enemy.update(.2)
        self.assertEqual(enemy.bolt, (66, 36))
        self.assertEqual(enemy.collision_position, (0, 0))
        self.assertTrue(all(m[3] is None for m in enemy.motion))
        attack = enemy.extra_attacks[0][1]
        self.assertEqual(attack[1:], ((0, 36), (66, 0), enemy._charge_id))
        enemy.last_contact_charge = enemy._charge_id
        enemy.update(.2)
        self.assertIsNone(enemy.bolt)
        self.assertEqual(enemy.extra_attacks, [])
        enemy.take_hit(1)
        enemy.update(.1)
        self.assertEqual(enemy.x, 0)
        self.assertEqual(enemy.hp, 2)

    def test_sentry_bolt_sweeps_wall_and_is_not_respawned_during_same_charge(self):
        level, enemy = self.make_enemy(CoilSentry)
        self.start_attack(enemy)
        self.add_terrain(level, (85, 0, 86, 150))
        enemy.update(.6)
        self.assertIsNone(enemy.bolt)
        motion = enemy.extra_attacks[0][1]
        self.assertAlmostEqual(motion[1][0] + motion[2][0], 75)
        self.assertAlmostEqual(motion[0][1], 75 / enemy.BOLT_SPEED)
        enemy.update(.2)
        self.assertEqual(enemy.extra_attacks, [])
        self.assertIsNone(enemy.bolt)

    def test_sentry_bolt_stops_at_room_boundary_without_terrain(self):
        level, enemy = self.make_enemy(CoilSentry)
        level.layout.rooms['room'] = (-100, -50, 180, 200)
        self.start_attack(enemy)
        enemy.update(.8)
        self.assertIsNone(enemy.bolt)
        self.assertAlmostEqual(enemy.extra_attacks[0][1][2][0], 170)

    def test_leaving_room_clears_attack_and_return_requires_a_new_warning(self):
        for kind in (DiodeHopper, CoilSentry):
            with self.subTest(kind=kind.__name__):
                level, enemy = self.make_enemy(kind)
                self.start_attack(enemy)
                enemy.update(.1)
                enemy.take_hit()
                hp = enemy.hp
                attack_id = enemy._charge_id
                level.layout.visible = 'other'
                enemy.update(.1)
                self.assertEqual(enemy.state, 'idle')
                self.assertEqual(enemy.motion, [])
                self.assertEqual(list(enemy.extra_attacks), [])
                self.assertEqual(enemy.collision_position, (0, 0))
                if kind is CoilSentry:
                    self.assertIsNone(enemy.bolt)
                level.layout.visible = 'room'
                enemy.update(.19)
                self.assertEqual(enemy.state, 'windup')
                self.assertEqual(enemy.hp, hp)
                self.assertGreater(enemy._charge_id, attack_id)
                self.assertTrue(all(m[3] is None for m in enemy.motion))

    def test_large_update_matches_split_updates_across_multiple_attack_cycles(self):
        for kind in (DiodeHopper, CoilSentry):
            with self.subTest(kind=kind.__name__):
                _, whole = self.make_enemy(kind)
                _, split = self.make_enemy(kind)
                whole.update(6)
                for _ in range(600):
                    split.update(.01)
                self.assertEqual(whole.state, split.state)
                self.assertEqual(whole._charge_id, split._charge_id)
                self.assertAlmostEqual(whole.state_remaining, split.state_remaining)
                self.assertAlmostEqual(whole.x, split.x, places=6)
                self.assertAlmostEqual(whole.y, split.y, places=6)
                if kind is CoilSentry:
                    self.assertEqual(whole.bolt is None, split.bolt is None)
                    if whole.bolt is not None:
                        self.assertAlmostEqual(whole.bolt[0], split.bolt[0])


class FieldEnemyCombatTests(CombatFixture):
    def replace_enemy(self, kind):
        for enemy in self.level.enemies:
            enemy.destroy()
        frame = self.enemy.frame
        clips = {name: SpriteClip((frame,), (max(kind.TIMINGS.get(name, .1), .1),),
                                  loop=name in kind.LOOP_CLIPS) for name in kind.CLIP_NAMES}
        enemy = self.level.spawn(kind(clips, position=(70, self.actor.y)))
        enemy.state, enemy.state_remaining = 'recover', 10
        self.level.enemies = [enemy]
        return enemy

    def test_sword_hits_each_new_body_once_per_swing(self):
        for kind in (DiodeHopper, CoilSentry):
            with self.subTest(kind=kind.__name__):
                self.level.reset_combat()
                self.actor = self.level.player
                enemy = self.replace_enemy(kind)
                self.click()
                self.level.update(.15)
                self.assertEqual(enemy.hp, enemy.MAX_HP - 1)
                self.level.update(.2)
                self.assertEqual(enemy.hp, enemy.MAX_HP - 1)

    def test_falling_onto_each_new_body_rebounds_without_damage(self):
        for kind in (DiodeHopper, CoilSentry):
            with self.subTest(kind=kind.__name__):
                self.level.reset_combat()
                self.actor = self.level.player
                enemy = self.replace_enemy(kind)
                top = enemy.hurt_box[3]
                self.actor.x, self.actor.y = enemy.x, top + 4
                self.actor.velocity_y = -170
                self.actor._machine.jump()
                self.actor.jump_phase = 'fall'
                self.level.update(.05)
                self.assertGreater(self.actor.y, top)
                self.assertGreater(self.actor.velocity_y, 0)
                self.assertEqual(self.actor.hp, 5)


if __name__ == '__main__':
    unittest.main()
