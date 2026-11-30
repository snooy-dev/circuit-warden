import unittest
from math import inf
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pico2d.pico2d as pico

from game.character import (ATTACK_ACTIVE_END, ATTACK_ACTIVE_START, ATTACK_REACH, ATTACK_RECOIL_SECONDS,
                            ATTACK_RECOIL_SPEED, DASH_SECONDS, GROUND_Y, HURT_INVULNERABILITY,
                            HURT_PUSH_SPEED, HURT_RISE_SPEED, HURT_SECONDS)
from game import enemy as enemy_rules
from game.encounters import room_encounters
from game.combat_feedback import HURT_FREEZE
from game.effects import SpriteEffect, TransientEffect
from game.scene import GameplayLevel
from game.training_map import LOW_WALL, REJOIN_ENCOUNTER, TrainingMap
from game_framework import Collider, GameObject, ImageRef, SpriteClip, SpriteFrame
from game_framework.collision import overlaps


class CombatFixture(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(pico, 'renderer', object(), create=True))
        image = ImageRef(Path('synthetic'), SimpleNamespace(w=128, h=104))
        frame = SpriteFrame(image, (0, 0, 128, 104), (.5, 92 / 104))
        idle = SpriteClip((frame,), (.5,))
        attack = SpriteClip((frame,) * 7, (.05,) * 7, loop=False)
        clips = dict(idle=idle, run_left=idle, run_right=idle, attack=attack,
                     air_attack=attack, hurt=SpriteClip((frame,), (HURT_SECONDS,), loop=False),
                     walk=idle, sprint=idle, rebound=idle)
        clips['run-start'] = clips['teleport-front'] = idle
        for direction in ('left', 'right'):
            for phase in ('start', 'rise', 'fall', 'land'):
                clips[f'jump_{phase}_{direction}'] = idle
        clips.update(prepare_idle_right=SpriteClip((frame,), (.1,), loop=False),
                     dash_right=SpriteClip((frame,), (DASH_SECONDS,), loop=False))
        clips['air_prepare_right'] = clips['prepare_idle_right']
        clips['air_dash_right'] = clips['dash_right']
        enemy_clips = {
            'idle': SpriteClip((frame,), (.6,)),
            'approach': SpriteClip((frame, frame), (.2, .2)),
            'windup': SpriteClip((frame, frame), (.15, .30), loop=False),
            'charge': SpriteClip((frame,), (.28,), loop=False),
            'recover': SpriteClip((frame, frame), (.30, .30), loop=False),
        }
        encounters = [dict(entry) for entry in room_encounters('training')]
        encounters[0]['x_limits'] = (-1000, 1000)
        self.enterContext(patch('game.scene.room_encounters', return_value=encounters))
        self.level = GameplayLevel(SimpleNamespace(load=lambda _: image))
        with patch('game.scene.TrainingMap', return_value=TrainingMap()), patch(
                'game.scene.load_clips', return_value=clips), patch(
                'game.scene.load_enemy_clips', return_value=enemy_clips), patch(
                'game.scene.ChargeArt'), patch('game.scene.LinkArt'), patch(
                'game.scene.load_combat_clips', return_value={
                    name: SpriteClip((frame,), (.2,), loop=False)
                    for name in ('hit_spark', 'hurt', 'dash', 'dash_front', 'jump', 'land')}):
            self.level.open()
        self.addCleanup(self.level.close)
        self.actor = self.level.player
        self.enemy = self.level.enemy
        self.actor.view_bounds = (-500, -300, 500, 300)
        self.enemy.x = 70
        self.enemy.x_limits = (-inf, inf)

    def click(self):
        self.level.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_j))
        self.level.handle_event(SimpleNamespace(type=pico.SDL_KEYUP, key=pico.SDLK_j))
        self.level.update(0)

class BasicEnemyTests(CombatFixture):
    def setUp(self):
        super().setUp()
        self.enemy.state, self.enemy.state_remaining = 'recover', 10

    def test_body_contact_rebounds_from_either_side_without_damage_or_crossing(self):
        for side, key in ((-1, pico.SDLK_d), (1, pico.SDLK_a)):
            with self.subTest(side=side):
                self.level.reset_combat()
                actor, enemy = self.level.player, self.level.enemy
                enemy.x, enemy.state, enemy.state_remaining = -side * 70, 'recover', 10
                actor.pressed.add(key)
                self.level.update(1)
                self.assertGreater(side * (actor.x - enemy.x), 66)
                self.assertEqual(actor.hp, 5)

    def test_rebound_persists_with_forward_input_then_gives_control_back(self):
        self.enemy.x = self.actor.body.bounds[2] - self.enemy.body.bounds[0] + 4
        self.actor.pressed.add(pico.SDLK_d)
        self.level.update(.03)
        self.assertGreater(self.actor.pushback_remaining, 0)
        start_x = self.actor.x
        self.level.update(.06)
        self.assertLess(self.actor.x, start_x)
        self.level.update(.06)
        self.assertEqual(self.actor.pushback_remaining, 0)
        start_x = self.actor.x
        self.level.update(.03)
        self.assertGreater(self.actor.x, start_x)

    def test_falling_onto_enemy_ejects_and_lands_without_another_bounce(self):
        top = self.enemy.hurt_box[3]
        self.actor.x, self.actor.y = self.enemy.x, top + 4
        self.actor.velocity_y = -170
        self.actor._machine.jump()
        self.actor.jump_phase = 'fall'
        self.level.update(.05)
        self.assertNotEqual(self.actor.x, self.enemy.x)
        self.assertGreater(self.actor.y, top)
        self.assertGreater(self.actor.velocity_y, 0)
        self.assertEqual((self.actor.state, self.actor.jump_phase, self.actor.hp), ('jump', 'rise', 5))
        for _ in range(65):
            self.level.update(.01)
        self.assertTrue(self.actor.grounded)
        self.assertFalse(overlaps(self.actor.hurt_box, self.enemy.hurt_box))

    def test_falling_next_to_a_wall_ejects_to_the_open_side(self):
        wall = GameObject()
        wall.colliders = (Collider((0, GROUND_Y, 20, 0), 'terrain', blocks={'player'}),)
        self.level.spawn(wall)
        self.actor.x, self.actor.y = self.enemy.x - 4, self.enemy.hurt_box[3] + 4
        self.actor.velocity_y = -170
        self.actor._machine.jump()
        self.actor.jump_phase = 'fall'
        for _ in range(70):
            self.level.update(.01)
        self.assertTrue(self.actor.grounded)
        self.assertGreater(self.actor.hurt_box[0], self.enemy.hurt_box[2])
        self.assertEqual(self.actor.hp, 5)

    def test_steering_back_into_enemy_cannot_repeat_air_bounce(self):
        for facing in (-1, 1):
            with self.subTest(facing=facing):
                self.level.reset_combat()
                actor, enemy = self.level.player, self.level.enemy
                actor.view_bounds = (-500, -300, 500, 300)
                enemy.x, enemy.facing = 70, facing
                enemy.state, enemy.state_remaining = 'recover', 100
                actor.x, actor.y = enemy.x, enemy.hurt_box[3] + 4
                actor._machine.jump()
                actor.jump_phase, actor.velocity_y = 'fall', -170
                bounces = 0
                for _ in range(200):
                    actor.pressed = {pico.SDLK_d if actor.x < enemy.x else pico.SDLK_a}
                    previous_speed = actor.velocity_y
                    self.level.update(.01)
                    bounces += previous_speed <= 0 < actor.velocity_y
                    if actor.grounded:
                        break
                self.assertTrue(actor.grounded)
                self.assertEqual(bounces, 1)
                self.assertEqual(actor.hp, 5)
                actor.pressed.clear()
                self.level.update(.01)
                self.assertFalse(actor.body_bounce_used)

    def test_top_recontact_preserves_hurt_recoil(self):
        actor, enemy = self.actor, self.enemy
        actor.x, actor.y = enemy.x, enemy.hurt_box[3] - 1
        actor.take_hit(1)
        before = actor.y, actor.velocity_y, actor.hurt_remaining
        self.level._eject_from_enemy_top(enemy, actor.x, .005, False)
        self.assertEqual((actor.y, actor.velocity_y, actor.hurt_remaining), before)
        self.assertEqual(actor.state, 'hurt')
        self.assertEqual(actor.hp, 4)

    def test_enemy_body_blocks_teleport_but_can_be_passed_above(self):
        self.assertFalse(self.actor.teleport((self.enemy.x, self.actor.center[1])))
        self.actor.y = self.enemy.y + enemy_rules.BODY_HEIGHT + 1
        self.actor.pressed.add(pico.SDLK_d)
        with patch.object(self.actor, '_advance_vertical', side_effect=lambda dt: dt):
            self.level.update(.5)
        self.assertGreater(self.actor.x, self.enemy.x)
        self.assertEqual(self.actor.pushback_remaining, 0)

    def test_active_window_once_per_swing_and_removal(self):
        self.enemy.x_limits = (self.enemy.x, self.enemy.x)
        for hp in (2, 1, 0):
            self.actor.x = 0
            self.click()
            self.level.update(ATTACK_ACTIVE_START - .001)
            self.assertEqual(self.enemy.hp, hp + 1)
            self.level.update(.001)
            self.assertEqual(self.enemy.hp, hp)
            for _ in range(41):
                self.level.update(.01)
            self.assertEqual(self.enemy.hp, hp)
        self.assertIsNone(self.enemy.level)
        self.assertNotIn(self.enemy, self.level.objects)

    def test_sword_hit_advances_simulation_and_accepts_input_during_recoil(self):
        self.click()
        self.level.update(ATTACK_ACTIVE_START)
        self.assertEqual(self.enemy.hp, 2)
        spark, = (obj for obj in self.level.objects if isinstance(obj, SpriteEffect))
        elapsed, recovery = self.actor.player.elapsed, self.enemy.state_remaining
        position = self.enemy.x

        self.level.update(.02)
        self.assertAlmostEqual(self.actor.player.elapsed - elapsed, .02)
        self.assertAlmostEqual(spark.player.elapsed, .02)
        self.assertEqual(self.enemy.state_remaining, recovery)
        self.assertAlmostEqual(self.actor.x, -ATTACK_RECOIL_SPEED * .02)
        self.level.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_j))
        self.level.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_d))
        self.assertEqual(self.actor.buffered_action, 'attack')

        self.level.update(.03)
        self.assertAlmostEqual(self.actor.player.elapsed - elapsed, .05)
        self.assertEqual(self.enemy.state_remaining, recovery)
        self.assertAlmostEqual(spark.player.elapsed, .05)
        self.assertAlmostEqual(self.actor.buffer_remaining, .07)
        self.assertAlmostEqual(self.actor.x, -ATTACK_RECOIL_SPEED * .05)
        self.assertAlmostEqual(self.enemy.x, position + enemy_rules.HIT_RECOIL_SPEED * .05)
        self.level.handle_event(SimpleNamespace(type=pico.SDL_KEYUP, key=pico.SDLK_d))
        self.level.update(ATTACK_RECOIL_SECONDS - .05)
        self.assertAlmostEqual(self.actor.x, -ATTACK_RECOIL_SPEED * ATTACK_RECOIL_SECONDS)
        self.assertAlmostEqual(self.enemy.x, position + enemy_rules.HIT_RECOIL_SPEED * .15)
        self.assertAlmostEqual(self.enemy.state_remaining, recovery - .03)
        self.assertEqual(self.enemy.hp, 2)

    def test_miss_does_not_pause_and_restart_clears_left_hit_feedback(self):
        self.actor.facing = -1
        self.click()
        self.level.update(ATTACK_ACTIVE_START)
        self.assertEqual((self.enemy.hp, self.enemy.x), (3, 70))
        elapsed = self.actor.player.elapsed
        self.level.update(.02)
        self.assertAlmostEqual(self.actor.player.elapsed - elapsed, .02)

        self.enemy.x = -70
        self.level.update(.02)
        self.assertEqual(self.enemy.hp, 2)
        self.level.update(.05)
        self.assertLess(self.enemy.x, -70)
        self.level.reset_combat()
        self.assertFalse(any(isinstance(obj, TransientEffect) for obj in self.level.objects))
        self.level.update(.02)
        self.assertAlmostEqual(self.level.player.player.elapsed, .02)
        self.assertEqual(self.level.enemy.x, enemy_rules.SPAWN_X)

    def test_sword_recoil_stops_at_a_wall_and_suspends_a_charge(self):
        wall = GameObject()
        wall.colliders = (Collider((116, GROUND_Y, 117, 0), 'terrain', blocks={'enemy'}),)
        self.level.spawn(wall)
        self.click()
        self.level.update(ATTACK_ACTIVE_START)
        self.enemy.state, self.enemy.state_remaining, self.enemy.facing = 'charge', .2, -1

        self.level.update(.10)
        self.assertAlmostEqual(self.enemy.hurt_box[2], 116)
        self.assertAlmostEqual(self.enemy.state_remaining, .2)
        self.assertTrue(all(charge_id is None for _, _, _, charge_id in self.enemy.motion))

        self.level.update(.06)
        self.assertLess(self.enemy.hurt_box[2], 116)
        self.assertAlmostEqual(self.enemy.state_remaining, .19)

    def test_moving_ground_attack_stops_at_wall_without_reaching_beyond_it(self):
        wall = GameObject()
        wall.colliders = (Collider((30, GROUND_Y, 31, 0), 'terrain', blocks={'player'}),)
        self.level.spawn(wall)
        self.enemy.x = 6 + ATTACK_REACH + enemy_rules.HURT_HALF_WIDTH + 1
        self.click()
        self.level.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_d))
        self.level.update(ATTACK_ACTIVE_START - .001)
        self.assertLess(self.actor.x, 6)
        self.assertIsNone(self.actor.active_attack)
        self.assertEqual(self.enemy.hp, 3)
        self.level.update(.021)
        self.assertAlmostEqual(self.actor.x, 6)
        self.assertIsNotNone(self.actor.active_attack)
        self.assertEqual(self.actor.hurt_box[2], 30)
        self.assertEqual(self.enemy.hp, 3)

    def test_sword_hits_target_reached_only_during_active_horizontal_motion(self):
        for height in (0, 95):
            for facing, key, gap, expected_hp in (
                (1, pico.SDLK_d, 12, 2), (1, pico.SDLK_d, 36, 3),
                (-1, pico.SDLK_a, 12, 2), (-1, pico.SDLK_a, 36, 3),
            ):
                with self.subTest(height=height, facing=facing, gap=gap):
                    self.level.reset_combat()
                    actor, enemy = self.level.player, self.level.enemy
                    actor.y, enemy.y = GROUND_Y + height, GROUND_Y + min(height, 60)
                    enemy.x = facing * (ATTACK_REACH + enemy_rules.HURT_HALF_WIDTH + gap)
                    enemy.state, enemy.state_remaining = 'recover', 10
                    actor.facing = facing
                    self.click()
                    self.level.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=key))
                    self.level.update(.03)
                    self.assertEqual(enemy.hp, 3)
                    self.level.update(.04)
                    self.assertEqual(enemy.hp, expected_hp)
                    if expected_hp == 3:
                        self.level.update(.13)
                        self.assertGreater(facing * actor.x, gap)
                        self.assertEqual(enemy.hp, 3)

    def test_direction_and_strict_contact_edges(self):
        for facing, x, y, expected in ((-1, -70, GROUND_Y, 2),
                                        (-1, 70, GROUND_Y, 3),
                                        (1, ATTACK_REACH + enemy_rules.HURT_HALF_WIDTH, GROUND_Y, 3),
                                        (1, 70, GROUND_Y + 70, 3)):
            with self.subTest(facing=facing, x=x, y=y):
                self.actor.x = 0
                self.actor.facing = facing
                self.enemy.x, self.enemy.y, self.enemy.hp = x, y, 3
                self.click()
                self.level.update(.15)
                self.assertEqual(self.enemy.hp, expected)
                self.level.update(.36)

    def test_split_long_update_keeps_active_attack_snapshot(self):
        self.click()
        self.level.update(ATTACK_ACTIVE_START - .01)
        self.assertEqual(self.enemy.hp, 3)
        self.level.handle_event(SimpleNamespace(type=pico.SDL_MOUSEBUTTONDOWN,
                                               button=pico.SDL_BUTTON_LEFT))
        self.level.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_a))
        self.level.update(.5)
        self.assertEqual(self.actor.facing, -1)
        self.assertEqual(self.enemy.hp, 2)
        self.level.update(.05)
        self.assertEqual(self.enemy.hp, 2)

    def test_inactive_attack_and_trail_cannot_hit(self):
        self.enemy.x = 220
        self.click()
        self.level.update(ATTACK_ACTIVE_END + .01)
        self.assertEqual(self.actor.state, 'attack')
        self.enemy.x = 70
        self.level.update(.01)
        self.level.update(.3)
        self.assertEqual(self.enemy.hp, 3)



class EnemyChargeTests(CombatFixture):
    def start_charge(self):
        self.level.update(enemy_rules.IDLE_SECONDS)
        self.level.update(.01)
        self.assertEqual(self.enemy.state, 'windup')
        self.level.update(self.enemy.state_remaining)
        self.assertEqual(self.enemy.state, 'charge')

    def finish_hurt_freeze(self):
        clock = self.level.impact_clock
        self.assertEqual(clock.profile, HURT_FREEZE)
        self.level.update(sum(HURT_FREEZE[:3]) - clock.elapsed)
        self.assertIsNone(clock.profile)

    def test_approach_then_locks_charge_direction_during_windup(self):
        self.enemy.x = 220
        self.level.update(enemy_rules.IDLE_SECONDS + .1)
        self.assertEqual(self.enemy.state, 'approach')
        self.assertLess(self.enemy.x, 220)
        self.level.update(1.4)
        self.assertEqual((self.enemy.state, self.enemy.facing), ('windup', -1))
        self.assertAlmostEqual(self.enemy.x, enemy_rules.WINDUP_RANGE)
        self.assertEqual(self.actor.hp, 5)
        self.actor.x = 150
        self.level.update(self.enemy.state_remaining + .1)
        self.assertEqual((self.enemy.state, self.enemy.facing), ('charge', -1))
        self.assertLess(self.enemy.x, enemy_rules.WINDUP_RANGE)
        self.assertEqual(self.actor.hp, 5)

    def test_swept_charge_hits_once_and_leaves_recovery(self):
        self.start_charge()
        self.level.update(.14)
        self.assertEqual(self.actor.hp, 4)
        self.assertEqual(self.actor.invulnerability_remaining, HURT_INVULNERABILITY)
        self.finish_hurt_freeze()
        self.actor.invulnerability_remaining = 0
        self.level.update(enemy_rules.CHARGE_SECONDS)
        self.assertEqual((self.enemy.state, self.actor.hp), ('recover', 4))

    def test_enemy_charge_stops_at_training_low_wall(self):
        left, _, right, _ = LOW_WALL
        for facing, edge in ((1, left), (-1, right)):
            with self.subTest(facing=facing):
                self.enemy.x = edge - facing * (enemy_rules.HURT_HALF_WIDTH + 20)
                self.enemy.state, self.enemy.state_remaining = 'charge', enemy_rules.CHARGE_SECONDS
                self.enemy.facing = facing
                self.level.update(enemy_rules.CHARGE_SECONDS)
                self.assertAlmostEqual(self.enemy.x + facing * enemy_rules.HURT_HALF_WIDTH, edge)
                self.assertEqual(self.enemy.state, 'recover')

    def test_ground_damage_interrupts_attack_and_has_a_distinct_recovery(self):
        self.start_charge()
        self.enemy.x = self.actor.body.bounds[2] - self.enemy.body.bounds[0] + 4
        self.actor.facing = 1
        self.click()
        self.level.update(.04)
        self.assertEqual((self.actor.state, self.actor.hp), ('hurt', 4))
        self.assertIs(self.actor.player.clip, self.actor.clips['hurt'])
        self.assertEqual(self.actor.hurt_remaining, HURT_SECONDS)
        self.assertEqual(self.actor.y, GROUND_Y)
        self.assertIsNone(self.actor.active_attack)
        self.finish_hurt_freeze()
        x = self.actor.x
        self.level.update(HURT_SECONDS)
        self.assertEqual((self.actor.state, self.actor.hurt_remaining), ('jump', 0))
        self.assertAlmostEqual(self.actor.x, x - HURT_PUSH_SPEED * HURT_SECONDS)
        self.assertAlmostEqual(self.actor.y - GROUND_Y, HURT_RISE_SPEED * HURT_SECONDS)
        self.level.update(.26)
        self.assertTrue(self.actor.grounded)

    def test_charge_knocks_the_player_clear_with_movement_held(self):
        for side, key in ((-1, pico.SDLK_d), (1, pico.SDLK_a)):
            with self.subTest(side=side):
                self.level.reset_combat()
                self.actor, self.enemy = self.level.player, self.level.enemy
                self.enemy.x = -side * 70
                self.enemy.x_limits = (-inf, inf)
                self.start_charge()
                self.actor.pressed.add(key)
                self.level.update(.05)
                self.assertEqual((self.actor.state, self.actor.hp), ('hurt', 4))
                self.assertEqual(self.actor.y, GROUND_Y)
                self.finish_hurt_freeze()
                x = self.actor.x
                self.level.update(.14)
                self.assertEqual(self.actor.state, 'hurt')
                self.assertAlmostEqual(side * (self.actor.x - x), HURT_PUSH_SPEED * .14)
                self.assertAlmostEqual(self.actor.y - GROUND_Y, HURT_RISE_SPEED * .14)
                self.assertGreater(side * (self.actor.x - self.enemy.x), 90)

    def test_air_damage_replaces_fall_with_recoil_before_resuming_air_control(self):
        self.start_charge()
        self.enemy.x = self.actor.body.bounds[2] - self.enemy.body.bounds[0] + 4
        self.actor.y = self.enemy.hurt_box[3] - 9
        self.actor.velocity_y = -130
        self.actor._machine.jump()
        self.actor.jump_phase = 'fall'
        self.level.update(.03)
        self.assertEqual((self.actor.state, self.actor.hp), ('hurt', 4))
        self.assertEqual(self.actor.velocity_y, HURT_RISE_SPEED)
        self.assertEqual(self.actor.hurt_remaining, HURT_SECONDS)
        self.finish_hurt_freeze()
        x, y = self.actor.collision_position
        self.level.update(.1)
        self.assertAlmostEqual(self.actor.x, x - HURT_PUSH_SPEED * .1)
        self.assertAlmostEqual(self.actor.y, y + HURT_RISE_SPEED * .1)
        self.level.update(HURT_SECONDS - .1)
        self.assertEqual(self.actor.state, 'jump')
        self.assertFalse(self.actor.grounded)
        self.actor._queue_action('attack')
        self.actor.update(0)
        self.assertEqual(self.actor.state, 'attack')
        self.assertGreater(self.actor.invulnerability_remaining, 0)
        attack_x = self.actor.x
        self.actor.update(.02)
        self.assertAlmostEqual(self.actor.x, attack_x)

    def test_air_damage_recoil_ends_before_falling_without_drift(self):
        self.start_charge()
        self.actor.y = self.enemy.hurt_box[3] - 9
        self.actor.velocity_y, self.actor.jump_phase = -130, 'fall'
        self.actor._machine.jump()
        self.level.update(.05)
        self.assertEqual((self.actor.state, self.actor.hp), ('hurt', 4))
        self.finish_hurt_freeze()
        start_x = self.actor.x
        self.level.update(HURT_SECONDS)
        self.assertEqual((self.actor.state, self.actor.jump_phase, self.actor.velocity_y), ('jump', 'fall', 0))
        fall_x, fall_y = self.actor.collision_position
        self.assertAlmostEqual(fall_x, start_x - HURT_PUSH_SPEED * HURT_SECONDS)
        self.level.update(.12)
        self.assertLess(self.actor.velocity_y, 0)
        self.assertLess(self.actor.y, fall_y)
        self.assertAlmostEqual(self.actor.x, fall_x)
        self.level.update(.40)
        self.assertTrue(self.actor.grounded)
        self.assertAlmostEqual(self.actor.x, fall_x)

    def test_falling_onto_a_charging_enemy_ejects_once_with_damage(self):
        self.start_charge()
        self.actor.x, self.actor.y = self.enemy.x, self.enemy.hurt_box[3] + 4
        self.actor.velocity_y = -170
        self.actor._machine.jump()
        self.actor.jump_phase = 'fall'
        self.level.update(.05)
        self.assertEqual((self.actor.state, self.actor.hp), ('hurt', 4))
        self.finish_hurt_freeze()
        self.level.update(.12)
        self.assertGreater(self.actor.x, self.enemy.x)
        for _ in range(65):
            self.level.update(.01)
        self.assertTrue(self.actor.grounded)
        self.assertFalse(overlaps(self.actor.hurt_box, self.enemy.hurt_box))
        self.assertEqual(self.actor.hp, 4)

    def test_dash_movement_does_not_prevent_charge_damage(self):
        self.start_charge()
        self.enemy.x = 120
        self.level.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_LSHIFT))
        self.level.update(.10)
        effects = [obj.player.clip for obj in self.level.objects if isinstance(obj, SpriteEffect)]
        self.assertEqual(effects, [self.level.combat_clips['dash']])
        self.level.update(.04)
        self.assertEqual((self.actor.state, self.actor.dash_phase), ('hurt', None))
        self.assertEqual(self.actor.hp, 4)
        effects = [obj.player.clip for obj in self.level.objects if isinstance(obj, SpriteEffect)]
        self.assertEqual(effects, [self.level.combat_clips['hurt']])

    def test_protected_player_at_wall_clips_the_charging_enemy(self):
        wall = GameObject()
        wall.colliders = (Collider((-25, GROUND_Y, -24, 0), 'terrain', blocks={'player'}),)
        self.level.spawn(wall)
        self.start_charge()
        self.actor.invulnerability_remaining = .75
        for _ in range(3):
            self.level.update(.09)
            self.assertAlmostEqual(self.actor.x, 0)
            self.assertAlmostEqual(self.enemy.hurt_box[0], self.actor.hurt_box[2])
            self.assertEqual(self.actor.hp, 5)

    def test_damage_at_wall_lifts_without_crossing_the_wall(self):
        wall = GameObject()
        wall.colliders = (Collider((-25, GROUND_Y, -24, 0), 'terrain', blocks={'player'}),)
        self.level.spawn(wall)
        self.start_charge()
        for _ in range(6):
            self.level.update(.02)
            self.assertAlmostEqual(self.actor.hurt_box[0], -24)
        self.assertEqual(self.actor.hp, 4)
        self.assertEqual(self.actor.y, GROUND_Y)
        self.finish_hurt_freeze()
        self.level.update(.10)
        self.assertAlmostEqual(self.actor.hurt_box[0], -24)
        self.assertAlmostEqual(self.actor.y - GROUND_Y, HURT_RISE_SPEED * .10)
        self.assertAlmostEqual(self.enemy.hurt_box[0], self.actor.hurt_box[2])

    def test_long_update_reaches_charge_but_height_can_avoid_it(self):
        for airborne, expected_hp in ((True, 5), (False, 4)):
            with self.subTest(airborne=airborne):
                self.level.reset_combat()
                self.actor, self.enemy = self.level.player, self.level.enemy
                self.enemy.x = 70
                self.enemy.x_limits = (-inf, inf)
                if airborne:
                    self.actor.y += 79
                with patch.object(self.actor, 'update'):
                    self.level.update(enemy_rules.IDLE_SECONDS + enemy_rules.WINDUP_SECONDS
                                      + enemy_rules.CHARGE_SECONDS + .05)
                self.assertEqual(self.actor.hp, expected_hp)
                if not airborne:
                    self.assertEqual(self.enemy.state, 'charge')
                    self.finish_hurt_freeze()
                    self.level.update(self.enemy.state_remaining + .05)
                self.assertEqual(self.enemy.state, 'recover')
                self.assertIs(self.enemy.animation.clip, self.enemy.clips['recover'])
                self.assertAlmostEqual(self.enemy.animation.elapsed, .05)

    def test_animation_starts_new_clip_at_exact_state_boundary(self):
        self.start_charge()
        self.actor.invulnerability_remaining = 1
        self.assertIs(self.enemy.animation.clip, self.enemy.clips['charge'])
        self.assertEqual(self.enemy.animation.elapsed, 0)
        self.level.update(enemy_rules.CHARGE_SECONDS)
        self.assertIs(self.enemy.animation.clip, self.enemy.clips['recover'])
        self.assertEqual(self.enemy.animation.elapsed, 0)
        self.level.update(.05)
        self.assertAlmostEqual(self.enemy.animation.elapsed, .05)

    def test_player_protection_expires_and_dead_player_can_reset(self):
        initial_count = len(self.level.objects)
        self.click()
        self.actor.take_hit()
        self.actor.take_hit()
        self.assertEqual(self.actor.hp, 4)
        self.actor.update(HURT_INVULNERABILITY - .001)
        self.assertFalse(self.actor.take_hit())
        self.actor.update(.002)
        self.actor.take_hit()
        self.assertEqual(self.actor.hp, 3)
        for _ in range(4):
            self.actor.invulnerability_remaining = 0
            self.actor.take_hit()
        self.assertEqual(self.actor.hp, 0)
        stopped = self.actor.x
        encounter = self.level.enemies[1]
        self.level.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_d))
        self.level.update(3)
        self.assertEqual((self.enemy.state, self.actor.x, self.actor.pressed), ('idle', stopped, set()))

        self.level.reset_combat()
        player, enemy = self.level.player, self.level.enemy
        self.assertEqual((player.hp, player.x, enemy.hp, enemy.x), (5, 0, 3, 220))
        self.assertIsNone(self.actor.level)
        self.assertIsNone(self.enemy.level)
        self.assertIsNone(encounter.level)
        respawned = self.level.enemies[1]
        self.assertEqual((respawned.collision_position, respawned.x_limits), REJOIN_ENCOUNTER)
        self.assertEqual(len(self.level.objects), initial_count)
        self.assertIs(enemy.clips, self.enemy.clips)
        self.assertIs(enemy.animation.clip, enemy.clips['idle'])
        self.assertEqual(enemy.animation.elapsed, 0)

    def test_sword_hits_enemy_leaving_during_active_window(self):
        self.start_mid_swing()
        self.enemy.x, self.enemy.facing = 110, 1
        self.level.update(.1)
        self.assertEqual(self.enemy.hp, 2)

    def test_buffer_split_preserves_contact_in_first_substep(self):
        self.start_mid_swing()
        self.level.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_j))
        self.actor.buffer_remaining = .005
        reach = ATTACK_REACH + enemy_rules.HURT_HALF_WIDTH
        self.enemy.x, self.enemy.facing = reach - 1, 1
        self.level.update(.01)
        self.assertIsNone(self.actor.buffered_action)
        self.assertGreater(self.enemy.x, reach)
        self.assertEqual(self.enemy.hp, 2)

    def test_enemy_entering_at_sword_window_end_is_not_hit(self):
        self.start_mid_swing()
        end_of_window = ATTACK_ACTIVE_END - self.actor.player.elapsed
        self.enemy.x = ATTACK_REACH + enemy_rules.HURT_HALF_WIDTH + enemy_rules.CHARGE_SPEED * end_of_window
        self.enemy.facing = -1
        self.level.update(.15)
        self.assertEqual(self.enemy.hp, 3)

    def test_enemy_entering_after_sword_active_window_is_not_hit(self):
        self.start_mid_swing()
        self.enemy.x, self.enemy.facing = 160, -1
        self.level.update(.15)
        self.assertEqual(self.enemy.hp, 3)

    def start_mid_swing(self):
        self.enemy.x = 220
        self.enemy.state, self.enemy.state_remaining = 'recover', 10
        self.click()
        self.level.update((ATTACK_ACTIVE_START + ATTACK_ACTIVE_END) / 2)
        self.enemy.state, self.enemy.state_remaining = 'charge', enemy_rules.CHARGE_SECONDS

    def test_charge_contact_ending_before_protection_expires_is_not_hit(self):
        self.actor.invulnerability_remaining = .05
        self.enemy.state, self.enemy.state_remaining = 'charge', enemy_rules.CHARGE_SECONDS
        self.enemy.x, self.enemy.facing = -65, -1
        self.level.update(.1)
        self.assertEqual(self.actor.hp, 5)

    def test_teleport_guard_only_prevents_damage_before_contact_deadline(self):
        for gap, expected_hp in ((34, 5), (36, 4)):
            with self.subTest(gap=gap):
                self.level.reset_combat()
                actor, enemy = self.level.player, self.level.enemy
                actor.teleport_guard_remaining = .1
                enemy.x = actor.body.bounds[2] - enemy.body.bounds[0] + gap
                enemy.facing = -1
                enemy.x_limits = (-inf, inf)
                enemy.state, enemy.state_remaining = 'charge', enemy_rules.CHARGE_SECONDS
                self.level.update(.11)
                self.assertEqual(actor.hp, expected_hp)
                self.assertEqual(actor.teleport_guard_remaining, 0)
                if expected_hp == 4:
                    self.assertEqual(actor.hurt_remaining, HURT_SECONDS)
                else:
                    self.assertGreater(actor.pushback_remaining, 0)

    def test_charge_can_hit_warden_before_the_warden_moves_away(self):
        self.enemy.state, self.enemy.state_remaining = 'charge', enemy_rules.CHARGE_SECONDS
        self.enemy.x, self.enemy.facing = 0, 1
        self.actor.x = 20
        with patch.object(self.actor, 'update', side_effect=lambda dt: setattr(self.actor, 'x', 103)):
            self.level.update(.1)
        self.assertEqual(self.actor.hp, 4)

    def test_lethal_sword_hit_prevents_same_frame_charge_damage(self):
        self.start_charge()
        self.enemy.hp = 1
        body_gap = self.actor.body.bounds[2] + enemy_rules.HURT_HALF_WIDTH
        self.enemy.x = body_gap + enemy_rules.CHARGE_SPEED * ATTACK_ACTIVE_START
        self.click()
        self.level.update(.15)
        self.assertIsNone(self.enemy.level)
        self.assertEqual(self.actor.hp, 5)
