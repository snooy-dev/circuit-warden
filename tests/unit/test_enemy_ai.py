"""일반 적의 탐지·순찰과 공격 예고를 확인한다."""

import unittest
from math import inf
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pico2d.pico2d as pico

from game.character import BODY_HEIGHT
from game.enemy import CoilSentry, CoolingFan, DiodeHopper, Enemy, LeakingCapacitor
from game_framework import Collider, GameObject, ImageRef, Level, SpriteClip, SpriteFrame


FIELD_TYPES = (Enemy, CoolingFan, LeakingCapacitor, DiodeHopper, CoilSentry)
STEP = 1 / 120


class EnemyAITests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(pico, 'renderer', object(), create=True))

    def make_enemy(self, kind, *, floor=(-400, -20, 400, 0), limits=(-350, 350)):
        level = Level()
        level.open()
        self.addCleanup(level.close)
        level.player = SimpleNamespace(x=0, y=0, center=(0, 0))
        level.layout = SimpleNamespace(visible='room', rooms={'room': (-400, -100, 400, 250)})
        level.layout._visible_room = lambda: level.layout.visible
        self.add_terrain(level, floor)
        self.place_target(level, 120)
        image = ImageRef(Path('synthetic'), SimpleNamespace(w=32, h=38))
        frame = SpriteFrame(image, (0, 0, 32, 38), (.5, 1))
        clips = {name: SpriteClip((frame,), (max(kind.TIMINGS.get(name, .1), .1),),
                                  loop=name in kind.LOOP_CLIPS) for name in kind.CLIP_NAMES}
        enemy = level.spawn(kind(clips, position=(0, 0), x_limits=limits, room='room'))
        return level, enemy

    @staticmethod
    def place_target(level, x, y=0):
        level.player.x, level.player.y, level.player.center = x, y, (x, y + BODY_HEIGHT / 2)

    @staticmethod
    def add_terrain(level, bounds):
        terrain = GameObject()
        terrain.colliders = (Collider(bounds, 'terrain', blocks={'enemy'}),)
        return level.spawn(terrain)

    def wait_for_state(self, enemy, state, seconds=3.0):
        for _ in range(round(seconds / STEP)):
            if enemy.state == state:
                return
            enemy.update(STEP)
        self.fail(f'{type(enemy).__name__}: {state} 대기 초과, 현재 {enemy.state}')

    def test_five_enemies_acquire_after_wall_is_removed(self):
        for kind in FIELD_TYPES:
            with self.subTest(kind=kind.__name__):
                level, enemy = self.make_enemy(kind)
                wall = self.add_terrain(level, (65, 0, 67, 180))
                for _ in range(60):
                    enemy.update(STEP)
                    self.assertNotIn(enemy.state, ('windup', 'charge'))
                    self.assertTrue(all(motion[3] is None for motion in enemy.motion))
                    self.assertFalse(enemy.extra_attacks)
                wall.destroy()
                self.wait_for_state(enemy, 'windup')

    def make_turning_dust(self):
        level, enemy = self.make_enemy(Enemy)
        self.place_target(level, 180)
        self.wait_for_state(enemy, 'approach')
        self.assertEqual(enemy.facing, 1)
        enemy.update(.2)
        self.place_target(level, -180)
        self.wait_for_state(enemy, 'turn')
        return level, enemy

    def test_dust_pauses_before_turning_toward_a_crossing_target(self):
        _, enemy = self.make_turning_dust()
        x = enemy.x
        enemy.update(.05)
        self.assertEqual((enemy.state, enemy.x), ('turn', x))
        self.assertTrue(all(motion[3] is None for motion in enemy.motion))
        self.wait_for_state(enemy, 'approach')
        self.assertEqual(enemy.facing, -1)

    def test_turn_rechecks_the_target_before_starting_an_attack(self):
        for occluded in (False, True):
            with self.subTest(occluded=occluded):
                level, enemy = self.make_turning_dust()
                if occluded:
                    self.add_terrain(level, (-90, 0, -87, 180))
                    attack_id = enemy._charge_id
                    enemy.update(1)
                    self.assertEqual(enemy._charge_id, attack_id)
                    self.assertNotIn(enemy.state, ('windup', 'charge'))
                else:
                    self.place_target(level, enemy.x + 70)
                    self.wait_for_state(enemy, 'windup')
                    self.assertEqual(enemy.facing, 1)

    def test_room_exit_cancels_pending_turn_and_recoil(self):
        level, enemy = self.make_turning_dust()
        enemy.take_hit(1)
        self.assertTrue(enemy._engaged)
        self.assertGreater(enemy._recoil_remaining, 0)
        hp = enemy.hp
        level.layout.visible = 'other'
        enemy.update(STEP)
        self.assertEqual((enemy.state, enemy.hp), ('idle', hp))
        self.assertFalse(enemy._engaged)
        self.assertEqual(enemy._recoil_remaining, 0)
        self.assertFalse(enemy.motion)

        x = enemy.x
        level.layout.visible = 'room'
        self.wait_for_state(enemy, 'approach')
        enemy.update(.05)
        self.assertEqual(enemy.facing, -1)
        self.assertLess(enemy.x, x)

    def test_dust_returns_home_when_chase_is_occluded(self):
        level, enemy = self.make_enemy(Enemy)
        self.place_target(level, 220)
        self.wait_for_state(enemy, 'approach')
        enemy.update(.4)
        self.assertGreater(enemy.x, enemy.home_x + 25)
        self.add_terrain(level, (120, 0, 122, 200))
        self.wait_for_state(enemy, 'return')
        self.wait_for_state(enemy, 'idle')
        self.assertAlmostEqual(enemy.x, enemy.home_x)
        self.wait_for_state(enemy, 'patrol')

    def test_dust_patrol_turns_at_supported_edge_and_stays_on_floor(self):
        level, enemy = self.make_enemy(Enemy, floor=(-105, -20, 105, 0))
        self.place_target(level, 1000)
        self.assertEqual(enemy.x_limits, (-71, 71))
        self.wait_for_state(enemy, 'turn')
        x, facing = enemy.x, enemy.facing
        self.assertAlmostEqual(abs(x), 71)
        enemy.update(.05)
        self.assertEqual((enemy.state, enemy.x), ('turn', x))
        self.wait_for_state(enemy, 'patrol')
        self.assertEqual(enemy.facing, -facing)
        for _ in range(500):
            enemy.update(STEP)
            left, feet, right, _ = enemy.hurt_box
            self.assertGreaterEqual(left, -105 - 1e-8)
            self.assertLessEqual(right, 105 + 1e-8)
            self.assertEqual(feet, 0)

    def test_dust_does_not_patrol_without_space_on_its_support(self):
        for floor in ((-400, -40, 400, -20), (-34, -20, 34, 0), (-30, -20, 30, 0)):
            with self.subTest(floor=floor):
                level, enemy = self.make_enemy(Enemy, floor=floor)
                self.place_target(level, 1000)
                for _ in range(240):
                    enemy.update(STEP)
                    self.assertEqual((enemy.state, enemy.x), ('idle', enemy.home_x))

    def test_fan_does_not_attack_away_from_target_at_the_lane_end(self):
        level, fan = self.make_enemy(CoolingFan, limits=(-140, 40))
        for _ in range(120):
            fan.update(STEP)
            self.assertNotIn(fan.state, ('windup', 'charge'))
        self.assertEqual(fan.x, fan.home_x)
        self.place_target(level, -120)
        self.wait_for_state(fan, 'windup')
        self.assertEqual(fan.facing, -1)

    def test_sentry_checks_horizontal_fire_line_separately_from_sight(self):
        level, sentry = self.make_enemy(CoilSentry)
        self.place_target(level, 120, 20)
        obstruction = self.add_terrain(level, (93, 27, 95, 44))
        self.assertTrue(sentry._can_see(level.player))
        for _ in range(120):
            sentry.update(STEP)
            self.assertNotIn(sentry.state, ('windup', 'charge'))
        obstruction.destroy()
        self.wait_for_state(sentry, 'windup')
        self.wait_for_state(sentry, 'charge')
        sentry.update(STEP)
        self.assertIsNotNone(sentry.bolt)
        self.assertTrue(sentry.extra_attacks)

    def test_room_exit_clears_active_attacks_and_preserves_health(self):
        for kind in FIELD_TYPES:
            with self.subTest(kind=kind.__name__):
                level, enemy = self.make_enemy(kind)
                self.wait_for_state(enemy, 'windup')
                self.wait_for_state(enemy, 'charge')
                enemy.update(.05)
                enemy.take_hit(1)
                hp = enemy.hp
                attack_id = enemy._charge_id
                level.layout.visible = 'other'
                enemy.update(.1)
                self.assertEqual((enemy.state, enemy.hp), ('idle', hp))
                self.assertFalse(enemy.motion)
                self.assertFalse(enemy.extra_attacks)
                if kind is CoilSentry:
                    self.assertIsNone(enemy.bolt)
                level.layout.visible = 'room'
                self.wait_for_state(enemy, 'windup')
                self.assertGreater(enemy._charge_id, attack_id)
                self.assertEqual(enemy.hp, hp)
                self.assertTrue(all(motion[3] is None for motion in enemy.motion))

    def assert_same_enemy_phase(self, whole, split):
        self.assertEqual((whole.state, whole.facing, whole._charge_id),
                         (split.state, split.facing, split._charge_id))
        self.assertAlmostEqual(whole.state_remaining, split.state_remaining)
        self.assertAlmostEqual(whole.x, split.x)
        self.assertAlmostEqual(whole.y, split.y)

    def test_occluded_enemies_consume_time_identically_in_split_updates(self):
        for kind in FIELD_TYPES:
            with self.subTest(kind=kind.__name__):
                whole_level, whole = self.make_enemy(kind)
                split_level, split = self.make_enemy(kind)
                whole_wall = self.add_terrain(whole_level, (65, 0, 67, 180))
                split_wall = self.add_terrain(split_level, (65, 0, 67, 180))
                whole.update(.4)
                for _ in range(40):
                    split.update(.01)
                self.assert_same_enemy_phase(whole, split)
                self.assertEqual(whole._charge_id, 0)

                whole_wall.destroy()
                split_wall.destroy()
                for _ in range(150):
                    whole.update(.01)
                    split.update(.01)
                    self.assert_same_enemy_phase(whole, split)
                    if whole.state == 'windup':
                        self.assertEqual(whole._charge_id, 1)
                        break
                else:
                    self.fail(f'{kind.__name__}: 벽 제거 후 예고가 시작되지 않음')

    def test_patrol_detects_target_at_the_same_time_in_split_updates(self):
        whole_level, whole = self.make_enemy(Enemy)
        split_level, split = self.make_enemy(Enemy)
        self.place_target(whole_level, 300)
        self.place_target(split_level, 300)
        whole.facing = split.facing = 1
        whole.update(2.2)
        for _ in range(220):
            split.update(.01)
        self.assert_same_enemy_phase(whole, split)
        self.assertEqual(whole.state, 'approach')

        whole.update(.8)
        for _ in range(80):
            split.update(.01)
        self.assert_same_enemy_phase(whole, split)
        self.assertEqual((whole.state, whole._charge_id), ('windup', 1))

    def test_dust_rechecks_sight_at_the_position_where_windup_would_begin(self):
        enemies = []
        for _ in range(2):
            level, enemy = self.make_enemy(Enemy)
            enemy.x = 138
            enemy.state, enemy.state_remaining, enemy.facing = 'approach', 0, 1
            enemy._engaged = True
            self.place_target(level, 220, 60)
            # 현재 몸 중심 높이에서 출발할 때는 보이고, 예고 거리 직전에는 가려진다.
            self.add_terrain(level, (195, 75, 197, 77))
            self.assertTrue(enemy._can_see(level.player))
            enemies.append(enemy)
        whole, split = enemies
        whole.update(.1)
        for _ in range(20):
            split.update(.005)
        self.assert_same_enemy_phase(whole, split)
        self.assertNotIn(whole.state, ('windup', 'charge'))
        self.assertEqual(whole._charge_id, 0)
        self.assertFalse(whole._can_see(whole.level.player))

    def test_blocked_return_consumes_the_same_idle_time_in_split_updates(self):
        enemies = []
        for _ in range(2):
            level, enemy = self.make_enemy(Enemy)
            enemy.x = 27 - enemy.body.bounds[0] + 5
            enemy.state, enemy.state_remaining, enemy.facing = 'return', 0, -1
            self.place_target(level, 1000)
            self.add_terrain(level, (25, 0, 27, 80))
            enemies.append(enemy)
        whole, split = enemies
        whole.update(.1)
        for _ in range(20):
            split.update(.005)
        self.assert_same_enemy_phase(whole, split)
        self.assertEqual(whole.state, 'idle')
        self.assertAlmostEqual(whole.hurt_box[0], 27)

    def test_dust_without_a_defined_lane_does_not_start_patrolling(self):
        level, enemy = self.make_enemy(Enemy, limits=(-inf, inf))
        self.place_target(level, 1000)
        enemy.update(.4)
        self.assertEqual((enemy.state, enemy.x), ('idle', enemy.home_x))

    def test_long_update_matches_split_updates_across_patrol_turns(self):
        enemies = []
        for _ in range(2):
            level, enemy = self.make_enemy(Enemy, floor=(-105, -20, 105, 0))
            self.place_target(level, 1000)
            enemies.append(enemy)
        whole, split = enemies
        whole.update(7.35)
        for _ in range(735):
            split.update(.01)
        self.assert_same_enemy_phase(whole, split)
