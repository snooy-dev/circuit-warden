"""전투 확정·시간 반응·효과 수명의 연결 계약."""
import unittest
from types import SimpleNamespace

import pico2d.pico2d as pico

from game.combat_feedback import HURT_FREEZE, KILL_FREEZE
from game.effects import TransientEffect
from game.impact_effects import FallenEnemy, ImpactBurst
from game.enemy import Enemy
from tests.unit import test_basic_enemy
from tests.integration import test_character_scene
from game.scene import CharacterScene


class CombatImpactTests(test_basic_enemy.CombatFixture):
    def click(self):
        self.level.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_j))
        self.level.update(0)
        self.level.handle_event(SimpleNamespace(type=pico.SDL_KEYUP, key=pico.SDLK_j))

    def setUp(self):
        super().setUp()
        self.enemy.state, self.enemy.state_remaining = 'recover', 10
        self.enemy.x_limits = (-500, 500)

    def strike(self):
        self.click()
        self.level.update(.04)

    def test_survivor_has_feedback_without_global_freeze(self):
        self.strike()
        self.assertEqual(self.enemy.hp, self.enemy.MAX_HP - 1)
        self.assertIsNone(self.level.impact_clock.profile)
        self.assertEqual(self.level.impact_shake.duration, .16)
        self.assertTrue(any(isinstance(obj, ImpactBurst) for obj in self.level.objects))
        before = self.actor.x, self.enemy.x
        self.level.update(.02)
        self.assertLess(self.actor.x, before[0])
        self.assertGreater(self.enemy.x, before[1])
        self.assertTrue(any(self.level.impact_shake.offset))
        elapsed = self.level.impact_shake.elapsed
        self.level.update(.02)
        self.assertGreater(self.level.impact_shake.elapsed, elapsed)
        self.assertEqual(self.enemy.hp, self.enemy.MAX_HP - 1)

    def test_whiff_never_shakes_camera(self):
        self.enemy.x = 400
        self.click()
        for _ in range(40):
            self.level.update(.01)
            self.assertEqual(self.level.impact_shake.offset, (0., 0.))
            self.assertEqual(self.level.impact_shake.duration, 0.)
        self.assertEqual(self.enemy.hp, self.enemy.MAX_HP)

    def test_kill_is_immediate_but_visuals_remain_and_reset_clears_them(self):
        self.enemy.hp = 1
        self.strike()
        self.assertIsNone(self.enemy.level)
        self.assertEqual(self.level.impact_clock.profile, KILL_FREEZE)
        self.assertEqual(self.level.impact_shake.duration, .5)
        self.assertTrue(any(isinstance(obj, FallenEnemy) for obj in self.level.objects))
        self.level.update(max(0, .04 - self.level.impact_clock.elapsed))
        elapsed = self.actor.player.elapsed
        self.level.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_j))
        self.level.update(.02)
        self.assertAlmostEqual(self.actor.player.elapsed, elapsed)
        self.assertEqual(self.actor.buffered_action, 'attack')
        self.level.reset_combat()
        self.assertIsNone(self.level.impact_clock.profile)
        self.assertEqual(self.level.impact_shake.offset, (0, 0))
        self.assertFalse(any(isinstance(obj, TransientEffect) for obj in self.level.objects))

    def test_hurt_has_priority_and_death_effects_expire(self):
        self.actor.hp = 1
        self.actor.take_hit(-1)
        self.level._show_player_hit(self.actor.center, -1)
        self.level.impact_clock.trigger(KILL_FREEZE)
        self.assertEqual(self.level.impact_clock.profile, HURT_FREEZE)
        self.assertTrue(any(isinstance(obj, ImpactBurst) for obj in self.level.objects))
        for _ in range(100):
            self.level.update(.02)
        self.assertFalse(any(isinstance(obj, TransientEffect) for obj in self.level.objects))
        self.assertEqual(self.actor.hp, 0)

    def test_earlier_charge_cancels_later_sword_in_a_long_frame(self):
        for steps in ((.04,), (.001,) * 40):
            self.level.reset_combat()
            self.actor, self.enemy = self.level.player, self.level.enemy
            self.actor.view_bounds = (-500, -300, 500, 300)
            self.enemy.x = self.actor.body.bounds[2] - self.enemy.body.bounds[0] + 5
            self.enemy.hp = 1
            self.enemy.x_limits = (-500, 500)
            self.enemy.state, self.enemy.state_remaining = 'charge', .24
            self.enemy.facing = -1
            self.click()
            for dt in steps:
                self.level.update(dt)
            self.assertEqual((self.actor.hp, self.enemy.hp), (4, 1))

    def test_earlier_sword_recoil_interrupts_later_charge_in_same_step(self):
        for steps in ((.01,), (.001,) * 10):
            with self.subTest(steps=steps):
                self.level.reset_combat()
                self.actor, self.enemy = self.level.player, self.level.enemy
                self.actor.view_bounds = (-500, -300, 500, 300)
                self.enemy.x, self.enemy.state, self.enemy.state_remaining = 220, 'recover', 10
                self.click()
                self.level.update(.06)
                self.enemy.x, self.enemy.facing = 60, -1
                self.enemy.state, self.enemy.state_remaining = 'charge', .24
                for dt in steps:
                    self.level.update(dt)
                self.assertEqual((self.actor.hp, self.enemy.hp), (5, self.enemy.MAX_HP - 1))
                self.assertGreater(self.enemy._recoil_remaining, 0)

    def test_killed_charger_cannot_cancel_a_later_target_in_the_same_swing(self):
        for steps in ((.01,), (.001,) * 10):
            for reverse in (False, True):
                with self.subTest(steps=steps, reverse=reverse):
                    self.level.reset_combat()
                    self.actor, self.enemy = self.level.player, self.level.enemy
                    self.actor.view_bounds = (-500, -300, 500, 300)
                    self.enemy.x, self.enemy.state, self.enemy.state_remaining = 220, 'recover', 10
                    self.click()
                    self.level.update(.09)
                    self.enemy.x, self.enemy.hp = 58.7, 1
                    other = self.level.spawn(Enemy(self.enemy.clips, position=(120.1, self.enemy.y),
                                                  x_limits=(-500, 500)))
                    self.level.enemies.append(other)
                    for enemy in (self.enemy, other):
                        enemy.facing, enemy.state, enemy.state_remaining = -1, 'charge', .24
                    if reverse:
                        self.level.enemies.reverse()
                    for dt in steps:
                        self.level.update(dt)
                    self.assertEqual((self.actor.hp, self.enemy.hp, other.hp), (5, 0, other.MAX_HP - 1))

    def test_hurt_recoil_starts_only_after_freeze_recovery(self):
        self.actor.take_hit(-1)
        self.level._show_player_hit(self.actor.center, -1)
        position = self.actor.collision_position
        self.level.update(.301)
        self.assertEqual(self.actor.collision_position, position)
        self.assertAlmostEqual(self.actor.hurt_remaining, .2)
        self.level.update(.01)
        self.assertLess(self.actor.x, position[0])


class CombatCameraTests(unittest.TestCase):
    setUp = test_character_scene.CharacterSceneTests.setUp

    def test_shake_restores_camera_and_input_transform(self):
        scene = CharacterScene()
        scene.enter(self.app)
        self.addCleanup(scene.exit)
        center = scene.camera_center
        bounds = scene.transform.bounds
        event = SimpleNamespace(x=400, y=300)
        point = scene.event_to_world(event)
        scene.level.impact_shake.offset = (4.2, -3.6)
        scene.draw()
        self.assertEqual(scene.camera_center, center)
        self.assertEqual(scene.transform.bounds, bounds)
        self.assertEqual(scene.event_to_world(event), point)


class AttackReachTests(unittest.TestCase):
    setUp = test_character_scene.CharacterSceneTests.setUp

    def test_visible_swing_reaches_enemy_and_stops_outside_edge(self):
        for airborne in (False, True):
            for side in (-1, 1):
                for distance, expected_hp in ((120, 1), (166, 1), (170, 2)):
                    with self.subTest(airborne=airborne, side=side, distance=distance):
                        scene = CharacterScene()
                        scene.enter(self.app)
                        try:
                            actor, enemy = scene.character, scene.level.enemy
                            for other in scene.level.enemies:
                                if other is not enemy:
                                    other.destroy()
                            actor.x, actor.facing = 0, side
                            if airborne:
                                actor.y += 120
                                actor._begin_fall()
                            enemy.x, enemy.y = side * distance, actor.y
                            enemy.x_limits = (-500, 500)
                            enemy.state, enemy.state_remaining = 'recover', 10
                            scene.level.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_j))
                            scene.level.update(.03)
                            self.assertEqual(enemy.hp, expected_hp)
                            if expected_hp < enemy.MAX_HP:
                                self.assertGreater(side * (enemy.x - side * distance), 0)
                                self.assertEqual(scene.level.impact_shake.duration, .16)
                            scene.level.handle_event(SimpleNamespace(type=pico.SDL_KEYUP, key=pico.SDLK_j))
                            scene.level.update(.12)
                            self.assertEqual(enemy.hp, expected_hp)
                        finally:
                            scene.exit()

    def test_upper_slash_reaches_above_old_hitbox(self):
        scene = CharacterScene()
        scene.enter(self.app)
        try:
            actor, enemy = scene.character, scene.level.enemy
            actor.x = 0
            enemy.x, enemy.y = 120, actor.y + 82
            enemy.x_limits = (-500, 500)
            enemy.state, enemy.state_remaining = 'recover', 10
            scene.level.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_j))
            scene.level.update(.03)
            self.assertEqual(enemy.hp, enemy.MAX_HP - 1)
        finally:
            scene.exit()
