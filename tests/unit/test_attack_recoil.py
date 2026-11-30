from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pico2d.pico2d as pico

from game import downstrike
from game.character import (ATTACK_ACTIVE_END, ATTACK_ACTIVE_START, ATTACK_COOLDOWN_SECONDS,
                            ATTACK_RECOIL_SECONDS, ATTACK_RECOIL_SPEED, ATTACK_SECONDS,
                            BODY_HEIGHT, GRAVITY, HURT_FLASH_AMOUNT, HURT_FLASH_END,
                            HURT_FLASH_HOLD, HURT_INVULNERABILITY, HURT_PUSH_SPEED,
                            HURT_RISE_SPEED, HURT_SECONDS, Character, _attack_clip)
from game_framework import Collider, GameObject, ImageRef, SpriteClip
from tests.unit.test_basic_enemy import CombatFixture


class AttackRecoilTests(CombatFixture):
    def set_attack_clip(self):
        frame = self.actor.clips['idle'].frames[0]
        source = SpriteClip((frame,) * 3, (.10, .10, .13), loop=False)
        self.actor.clips['attack'] = _attack_clip(source)

    def test_slash_phases_use_elapsed_time_from_the_starting_update(self):
        actor = self.actor
        self.set_attack_clip()
        attack = actor.clips['attack']
        for actual, expected in zip(attack.durations, (.02, .08, .25), strict=True):
            self.assertAlmostEqual(actual, expected)
        actor._queue_action('attack')
        actor.update(ATTACK_ACTIVE_START - .001)
        self.assertEqual(actor.state, 'attack')
        self.assertIsNone(actor.active_attack)
        actor.update(.001)
        self.assertAlmostEqual(actor.player.elapsed, ATTACK_ACTIVE_START)
        self.assertIsNotNone(actor.active_attack)
        actor.update(ATTACK_ACTIVE_END - ATTACK_ACTIVE_START)
        self.assertIsNotNone(actor.active_attack)
        actor.update(.001)
        self.assertIsNone(actor.active_attack)
        actor.update(ATTACK_SECONDS - ATTACK_ACTIVE_END - .001)
        self.assertEqual(actor.state, 'idle')

    def test_recent_attack_waits_for_cooldown_after_a_charge_cancels_it(self):
        actor = self.actor
        self.set_attack_clip()
        actor._queue_action('attack')
        actor.update(.05)
        actor.arrive_at_charge((50, actor.center[1]))
        self.assertEqual(actor.state, 'idle')
        self.assertAlmostEqual(actor.attack_cooldown_remaining, ATTACK_COOLDOWN_SECONDS - .05)
        actor._queue_action('attack')
        actor.update(.28)
        self.assertEqual(actor.attack_id, 1)
        self.assertIsNone(actor.buffered_action)

        actor._queue_action('attack')
        actor.update(.10)
        self.assertEqual((actor.state, actor.attack_id), ('attack', 2))
        self.assertAlmostEqual(actor.player.elapsed, .02)

    def test_swing_recoils_once_even_when_the_same_sweep_hits_several_enemies(self):
        actor = self.actor
        actor.recoil_from_attack(1, 1)
        actor.update(.05)
        actor.recoil_from_attack(-1, 1)
        actor.update(ATTACK_RECOIL_SECONDS - .05)
        backward = ATTACK_RECOIL_SECONDS * ATTACK_RECOIL_SPEED
        self.assertAlmostEqual(actor.x, -backward)
        actor.recoil_from_attack(1, 1)
        actor.update(.02)
        self.assertAlmostEqual(actor.x, -backward)

        actor.recoil_from_attack(-1, 2)
        actor.update(ATTACK_RECOIL_SECONDS)
        self.assertAlmostEqual(actor.x, 0)

    def test_air_swing_recoil_keeps_gravity_and_takes_priority_over_steering(self):
        actor = self.actor
        actor._machine.jump()
        actor.jump_phase, actor.velocity_y = 'fall', -50
        actor.y = 100
        actor.pressed.add(pico.SDLK_d)
        actor.recoil_from_attack(1, 1)
        actor.update(.10)
        self.assertAlmostEqual(actor.x, -ATTACK_RECOIL_SPEED * .10)
        self.assertAlmostEqual(actor.y, 100 - 5 - GRAVITY * .10 ** 2 / 2)
        self.assertAlmostEqual(actor.velocity_y, -50 - GRAVITY * .10)

    def test_swing_recoil_respects_a_wall_and_dash_cancels_its_remaining_time(self):
        actor = self.actor
        wall = GameObject()
        wall.colliders = (Collider((-40, actor.y - 1, -39, actor.y + BODY_HEIGHT + 1),
                                   'terrain', blocks={'player'}),)
        self.level.spawn(wall)
        actor.recoil_from_attack(1, 1)
        actor.update(.10)
        self.assertAlmostEqual(actor.hurt_box[0], -39)
        actor._queue_action('dash')
        actor.update(.01)
        self.assertEqual((actor.state, actor._attack_recoil_remaining), ('dash', 0))

    def test_hurt_moves_at_constant_speed_through_lock_then_releases_with_no_drift(self):
        for side, airborne in ((-1, False), (1, True)):
            with self.subTest(side=side, airborne=airborne):
                actor = Character(self.actor.clips)
                actor.view_bounds = self.actor.view_bounds
                if airborne:
                    actor._machine.jump()
                    actor.jump_phase, actor.velocity_y = 'fall', -100
                    actor.y += 100
                y = actor.y
                actor.recoil_from_attack(side, 1)
                self.assertTrue(actor.take_hit(side, .04))
                self.assertEqual((actor.state, actor.facing, actor.velocity_y), ('hurt', -side, HURT_RISE_SPEED))
                self.assertEqual(actor._attack_recoil_remaining, 0)
                self.assertAlmostEqual(actor.x, side * HURT_PUSH_SPEED * .04)
                self.assertAlmostEqual(actor.y, y + HURT_RISE_SPEED * .04)
                actor.update(HURT_SECONDS - .04)
                self.assertEqual((actor.state, actor.jump_phase, actor.velocity_y), ('jump', 'fall', 0))
                self.assertAlmostEqual(actor.x, side * HURT_PUSH_SPEED * HURT_SECONDS)
                self.assertAlmostEqual(actor.y, y + HURT_RISE_SPEED * HURT_SECONDS)
                self.assertAlmostEqual(actor.invulnerability_remaining, HURT_INVULNERABILITY - HURT_SECONDS)
                x = actor.x
                actor.update(.05)
                self.assertEqual(actor.x, x)
                self.assertLess(actor.velocity_y, 0)

    def test_hurt_flash_follows_the_same_sprite_and_fades_before_recovery(self):
        actor = self.actor
        frame = actor.clips['hurt'].frames[0]
        mask = ImageRef(Path('synthetic flash'), frame.image._borrow())
        frame.image.flash_image = mask
        self.assertTrue(actor.take_hit(1))
        with patch('game.character.draw_sprite') as draw:
            actor._draw(None, 1)
        body, flash = draw.call_args_list
        self.assertIs(flash.args[0].image, mask)
        self.assertEqual((flash.args[0].rect, flash.args[0].pivot), (frame.rect, frame.pivot))
        self.assertEqual(flash.args[1:4], body.args[1:4])
        self.assertEqual(flash.kwargs, body.kwargs)
        self.assertEqual(flash.args[4], HURT_FLASH_AMOUNT)

        actor.update((HURT_FLASH_HOLD + HURT_FLASH_END) / 2)
        with patch('game.character.draw_sprite') as draw:
            actor._draw(None, 1)
        self.assertAlmostEqual(draw.call_args.args[4], HURT_FLASH_AMOUNT / 2)
        actor.update(HURT_FLASH_END)
        with patch('game.character.draw_sprite') as draw:
            actor._draw(None, 1)
        draw.assert_called_once()

    def test_hit_freeze_keeps_recoil_pose_and_accepts_a_new_buffered_attack(self):
        actor = self.actor
        self.assertTrue(actor.take_hit(-1))
        actor.impact_frozen = True
        position = actor.collision_position
        actor.control(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_j))
        buffer_time = actor.buffer_remaining
        actor.update(.25)
        self.assertEqual(actor.collision_position, position)
        self.assertEqual((actor.player.elapsed, actor.hurt_remaining, actor.invulnerability_remaining),
                         (0, HURT_SECONDS, HURT_INVULNERABILITY))
        self.assertEqual((actor.buffered_action, actor.buffer_remaining), ('attack', buffer_time))
        actor.impact_frozen = False
        actor.update(.01)
        self.assertAlmostEqual(actor.x, position[0] - HURT_PUSH_SPEED * .01)

    def test_downstrike_holds_rise_speed_then_falls_and_ceiling_cuts_the_rise(self):
        actor = self.actor
        y = actor.y
        actor.rebound_from_downstrike(y)
        actor.update(.15)
        self.assertEqual(actor.velocity_y, downstrike.BOUNCE_SPEED)
        self.assertAlmostEqual(actor.y, y + .15 * downstrike.BOUNCE_SPEED)
        actor.update(downstrike.BOUNCE_SECONDS - .15)
        self.assertEqual((actor.velocity_y, actor.jump_phase), (0, 'fall'))
        self.assertAlmostEqual(actor.y, y + downstrike.BOUNCE_SECONDS * downstrike.BOUNCE_SPEED)
        actor.update(.03)
        self.assertAlmostEqual(actor.velocity_y, -GRAVITY * .03)

        y = actor.y
        roof = GameObject()
        roof.colliders = (Collider((-50, y + BODY_HEIGHT + 12, 50, y + BODY_HEIGHT + 24),
                                   'terrain', blocks={'player'}),)
        self.level.spawn(roof)
        actor.rebound_from_downstrike(y)
        actor.update(.05)
        self.assertEqual((actor._downstrike_rise_remaining, actor.jump_phase), (0, 'fall'))
        self.assertLess(actor.y, y + 12)
