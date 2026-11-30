"""별도 아래 베기의 입력, 피해 반동 및 지형 차단."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

import pico2d.pico2d as pico

from game.downstrike import BOUNCE_SPEED
from game.effects import SpriteEffect
from game.enemy import Enemy
from game.scene import CharacterScene
from game_framework import Collider, GameObject
from . import test_character_scene
from .test_power_supply_enemies import PowerSupplyFixture


class DownstrikeTests(unittest.TestCase):
    setUp = test_character_scene.CharacterSceneTests.setUp

    def open_scene(self, height):
        self.scene = CharacterScene()
        self.scene.enter(self.app)
        self.addCleanup(self.scene.exit)
        self.scene.update(0)
        enemy = self.scene.level.enemy
        enemy.state, enemy.state_remaining = 'recover', 2
        actor = self.scene.character
        actor.x, actor.y = enemy.x, height
        actor.velocity_y = -100
        return actor, enemy

    def press_downstrike(self, mouse=False):
        self.scene.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_s))
        if mouse:
            x, y = self.scene.transform.point(
                self.scene.character.x, self.scene.character.y - 100)
            self.scene.handle_event(SimpleNamespace(type=pico.SDL_MOUSEBUTTONDOWN,
                                                    button=pico.SDL_BUTTON_LEFT, x=x, y=y))
        else:
            self.scene.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_j))

    def test_late_listed_enemy_is_hit_first_and_dash_is_restored(self):
        actor, low = self.open_scene(-5)
        high = self.scene.level.spawn(Enemy(low.clips, position=(low.x, low.y + 33)))
        self.scene.level.enemies.append(high)
        high.state, high.state_remaining = 'recover', 2
        actor.air_dash_used = True
        actor.facing = -1
        self.press_downstrike()
        self.scene.update(.02)
        self.assertEqual((actor.state, high.hp, low.hp), ('downstrike', 3, 3))
        self.scene.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_d))
        self.scene.update(.03)
        self.assertEqual((actor.state, actor.jump_phase, actor.velocity_y), ('jump', 'rise', BOUNCE_SPEED))
        self.assertEqual(actor.facing, 1)
        with patch('game.character.draw_sprite') as draw:
            actor._draw(self.scene.transform, 1)
            body, trail = draw.call_args_list
            self.assertIs(body.args[0], actor.clips['downstrike'].frames[1])
            self.assertIs(trail.args[0], actor.clips['down_fx'].frames[1])
            self.assertEqual(body.args[1:3], trail.args[1:3])
            self.assertEqual(body.args[0].pivot, trail.args[0].pivot)
            self.assertEqual((body.args[3], trail.args[3]), ((256, 224), (512, 448)))
            self.assertEqual(body.args[4], trail.args[4])
            self.assertTrue(body.kwargs['flip_x'] and trail.kwargs['flip_x'])
        self.assertFalse(actor.air_dash_used)
        self.assertEqual((actor.hp, high.hp, low.hp), (actor.MAX_HP, 2, 3))
        spark, = (obj for obj in self.scene.level.objects if isinstance(obj, SpriteEffect))
        self.assertIs(spark.player.clip, self.scene.level.combat_clips['hit_spark'])
        self.assertEqual((spark.angle, spark.facing), (90, 1))
        self.scene.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_LSHIFT))
        self.scene.update(.06)
        self.assertEqual(actor.state, 'dash')
        self.assertTrue(actor.air_dash_used)

    def test_strike_restores_one_use_of_the_winding_core(self):
        actor, enemy = self.open_scene(-5)
        actor.y = enemy.hurt_box[3] + 97
        actor.induction_jump = actor.induction_spent = True
        self.press_downstrike()
        self.scene.update(.12)
        self.assertTrue(actor.downstrike_impact)
        self.assertFalse(actor.induction_spent)
        self.scene.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_SPACE))
        self.scene.update(.05)
        self.assertTrue(actor.induction_spent)
        self.assertGreater(actor.velocity_y, BOUNCE_SPEED)

    def test_body_bounce_before_blade_activation_keeps_air_moves_spent(self):
        for steps in ((.016, .024), (.040,)):
            with self.subTest(steps=steps):
                actor, enemy = self.open_scene(0)
                actor.y = enemy.hurt_box[3] + 1
                # 바로 옆의 다른 적은 몸통 밖, 검 안에 있으며 판정 목록에서는 먼저 온다.
                other = self.scene.level.spawn(Enemy(enemy.clips, position=(enemy.x + 67, enemy.y)))
                other.state, other.state_remaining = 'recover', 2
                self.scene.level.enemies.insert(0, other)
                actor.induction_jump = actor.induction_spent = actor.air_dash_used = True
                self.press_downstrike()
                for step in steps:
                    self.scene.update(step)
                self.assertEqual((actor.state, actor.jump_phase), ('jump', 'rise'))
                with patch('game.character.draw_sprite') as draw:
                    actor._draw(self.scene.transform, 1)
                    self.assertIn(draw.call_args.args[0], actor.clips['rebound'].frames)
                self.assertEqual((enemy.hp, other.hp), (enemy.MAX_HP, other.MAX_HP))
                self.assertTrue(actor.induction_spent and actor.air_dash_used)

    def test_side_then_top_contact_preserves_a_later_attack_id(self):
        actor, enemy = self.open_scene(-100)
        self.press_downstrike()
        self.scene.update(0)
        x, y = actor.x, actor.y - enemy.body.bounds[3]
        gap = actor.body.bounds[2] - enemy.body.bounds[0]
        enemy.motion = [
            ((0, .005), (x - gap - 1, y + 1), (2, 0), None),
            ((.005, .010), (x - gap + 1, y + 1), (0, -2), None),
            ((.010, .020), (x - gap + 1, y - 1), (0, 2), None),
        ]
        # 이 궤적에서는 15ms에 상단 반동이 먼저 시작되고 20ms의 공격은 닿지 않는다.
        enemy.extra_attacks = [(enemy.body, ((.020, .030), (x, y + 5), (0, 0), 9))]
        strike = (.03, enemy, actor.attack_id, actor.center, actor.y)
        self.scene.level._resolve_enemy_contact(.04, actor.collision_position, 0, strike)
        self.assertEqual((actor.state, actor.jump_phase), ('jump', 'rise'))
        self.assertEqual((actor.hp, enemy.hp), (actor.MAX_HP, enemy.MAX_HP))
        self.assertIsNone(enemy.last_contact_charge)

    def test_platform_blocks_blade_and_landing_does_not_bounce(self):
        actor, enemy = self.open_scene(-18)
        shelf = GameObject()
        shelf.colliders = (Collider((enemy.x - 50, -65, enemy.x + 50, -60),
                                    'terrain', blocks={'player'}),)
        self.scene.level.spawn(shelf)
        self.press_downstrike(mouse=True)
        self.scene.update(.09)
        self.assertEqual(actor.state, 'downstrike')
        self.scene.update(.14)
        self.assertTrue(actor.grounded)
        self.assertEqual((actor.y, actor.velocity_y, enemy.hp), (-60, 0, 3))
        effects = [obj.player.clip for obj in self.scene.level.objects if isinstance(obj, SpriteEffect)]
        self.assertEqual(effects, [self.scene.level.combat_clips['land']])

    def test_empty_space_falls_and_teleport_clears_the_strike(self):
        actor, enemy = self.open_scene(-18)
        actor.x -= 130
        actor.air_dash_used = True
        actor.induction_jump = actor.induction_spent = True
        self.press_downstrike()
        self.scene.update(.16)
        self.assertEqual((actor.state, enemy.hp), ('downstrike', 3))
        self.assertLess(actor.velocity_y, 0)
        self.assertTrue(actor.air_dash_used)
        self.assertTrue(actor.induction_spent)
        self.assertTrue(actor.teleport((actor.x - 40, 0)))
        self.assertEqual(actor.state, 'jump')
        self.assertIsNone(actor.active_attack)

    def test_down_held_on_ground_still_uses_ground_attack(self):
        actor, enemy = self.open_scene(-18)
        actor.x, actor.y, actor.velocity_y = 0, enemy.y, 0
        self.press_downstrike()
        self.scene.update(0)
        self.assertEqual(actor.state, 'attack')
        self.assertFalse(actor.airborne_swing)

    def test_active_charge_keeps_priority_over_downstrike_click(self):
        actor, _ = self.open_scene(-18)
        charge = self.scene.level.charges[0]
        charge.position = actor.x + 52, 30
        x, y = self.scene.transform.point(*charge.position)
        self.scene.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_s))
        self.scene.handle_event(SimpleNamespace(type=pico.SDL_MOUSEBUTTONDOWN,
                                                button=pico.SDL_BUTTON_LEFT, x=x, y=y))
        self.assertTrue(charge.spent)
        self.assertEqual(actor.center, charge.position)
        self.assertIsNone(actor.buffered_action)


class PowerSupplyDownstrikeTests(PowerSupplyFixture):
    def test_strike_bounces_from_the_boss_without_defeating_it(self):
        actor, boss = self.scene.character, self.level.boss
        actor.x, actor.y = boss.x, boss.hurt_box[3] + 70
        actor.velocity_y = -65
        for symbol in (pico.SDLK_s, pico.SDLK_j):
            self.scene.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=symbol))
        self.scene.update(.09)
        self.assertEqual((boss.hp, actor.hp), (boss.MAX_HP - 1, actor.MAX_HP))
        self.assertEqual(actor.velocity_y, BOUNCE_SPEED)
        self.assertFalse(self.level.layout.boss_defeated)
        self.scene.update(.06)
        with patch('game.character.draw_sprite') as draw:
            actor._draw(self.scene.transform, 1)
            self.assertIn(draw.call_args.args[0], actor.clips['rebound'].frames)
