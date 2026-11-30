"""실제 갭의 양방향 낙하·상태 정리·진행 보존을 SDL 자산으로 검사한다."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

import pico2d.pico2d as pico

from game.character import BODY_HEIGHT
from game.charge import Charge
from game.enemy import Enemy
from game.level_gimmicks import COVER_BOUNDS, COVER_KEY, WIND_SPEED
from game.region_scene import RegionScene
from game.teleport_link import TeleportLink
from tests.integration import test_character_scene


class LevelPitTests(unittest.TestCase):
    def setUp(self):
        fixture = test_character_scene.CharacterSceneTests()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        self.app = fixture.app
        self.scene = RegionScene('storage')
        self.scene.enter(self.app)
        self.addCleanup(self.scene.exit)

    def place(self, room, pit, side):
        level = self.scene.level
        level.enter_room(room)
        actor = level.player
        x, y = pit['respawn_' + side]
        actor.arrive_at_charge((x, y + BODY_HEIGHT / 2))
        actor.clear_input()
        actor.hp = actor.MAX_HP
        actor.invulnerability_remaining = 0
        level.pits.observe(actor)
        return actor

    def test_every_gap_falls_and_recovers_to_approach_side_without_reset(self):
        level = self.scene.level
        for room, pits in level.pits.rooms.items():
            for pit in pits:
                for side in ('left', 'right'):
                    with self.subTest(pit=pit['id'], side=side):
                        actor = self.place(room, pit, side)
                        level.layout.opened.add('storage')
                        level.layout.completed = True
                        wounded = level.spawn(Enemy(level._enemy_clips['metal_dust'],
                                              position=(100, pit['top']), x_limits=(90, 110), room=room))
                        wounded.hp = 1
                        level.enemies.append(wounded)
                        enemies = tuple(level.enemies)
                        health = tuple(enemy.hp for enemy in enemies)
                        actor.x = (pit['left'] + pit['right']) / 2
                        self.assertFalse(actor.grounded)
                        for _ in range(150):
                            self.scene.update(.01)
                            if actor.hp < actor.MAX_HP:
                                break
                        self.assertEqual(actor.hp, actor.MAX_HP - 1)
                        self.assertEqual(actor.collision_position, tuple(pit['respawn_' + side]))
                        self.assertTrue(actor.grounded)
                        self.assertEqual(tuple(level.enemies), enemies)
                        self.assertEqual(tuple(enemy.hp for enemy in enemies), health)
                        self.assertIn('storage', level.layout.opened)
                        self.assertTrue(level.layout.completed)
                        left, bottom, right, top = self.scene.transform.bounds
                        self.assertTrue(left <= actor.x <= right and bottom <= actor.y < top)
                        self.scene.update(.15)
                        self.assertEqual(actor.hp, actor.MAX_HP - 1)

    def test_invulnerable_fall_cancels_actions_and_queued_charge_before_sweeps(self):
        level = self.scene.level
        pit = level.pits.rooms['S04'][0]
        actor = self.place('S04', pit, 'left')
        actor.x, actor.y = (pit['left'] + pit['right']) / 2, pit['bottom'] - 1
        actor.invulnerability_remaining = 10
        actor._machine.dash()
        actor.dash_phase, actor.dash_remaining = 'dash', .1
        actor._attack_recoil_remaining = .1
        actor.buffered_action, actor.buffer_remaining = 'attack', .2
        actor.pressed.add(pico.SDLK_d)
        actor.attack_sweeps.append(object())
        link = level.spawn(TeleportLink(actor.center, actor.center, level.link_art,
                                       level.combat_clips['charge_spent']))
        actor.arrival_link = level.mode.teleport_link = link
        level.mode.pending_charge = level.spawn(Charge(level.charge_art, (344, 260)))
        with patch.object(level, '_resolve_sword') as sword, patch.object(level, '_resolve_enemy_contact') as contact:
            self.scene.update(0)
        sword.assert_not_called()
        contact.assert_not_called()
        self.assertEqual((actor.hp, actor.state, actor.velocity_y), (4, 'idle', 0))
        self.assertFalse(actor.pressed or actor.attack_sweeps or actor._attack_recoil_remaining)
        self.assertFalse(actor._attack_recoil_remaining or actor.dash_remaining)
        self.assertIsNone(actor.buffered_action)
        self.assertIsNone(actor.arrival_link)
        self.assertIsNone(level.mode.pending_charge)
        self.assertIsNone(level.mode.teleport_link)
        self.assertIsNone(link.level)
        self.assertGreater(actor.invulnerability_remaining, 0)

    def test_lethal_fall_stays_dead_then_restart_and_room_change_forget_approach(self):
        level = self.scene.level
        pit = level.pits.rooms['S04'][0]
        actor = self.place('S04', pit, 'right')
        actor.hp = 1
        actor.x, actor.y = (pit['left'] + pit['right']) / 2, pit['bottom'] - 1
        self.scene.update(0)
        self.assertEqual((actor.hp, actor.state), (0, 'hurt'))
        self.scene.update(.5)
        self.assertEqual(actor.hp, 0)
        self.scene.restart_from_pause()
        self.assertEqual(level.player.hp, level.player.MAX_HP)
        self.assertIsNone(level.pits.falling)
        self.assertFalse(level.pits.sides)
        level.enter_room('S04')
        self.assertEqual(level.pits.sides[pit['id']], 'left')
        level.enter_room('C04')
        level.pits.observe(level.player)
        self.assertEqual({entry['id'] for entry in level.pits.pits}, {'C04-medium'})
        self.assertNotIn(pit['id'], level.pits.sides)

    def test_cover_requires_a_reaching_blade_and_restores_on_return(self):
        level = self.scene.level
        for x, facing in ((1000, 1), (1180, -1)):
            with self.subTest(x=x):
                level.enter_room('S04')
                actor, layout = level.player, level.layout
                actor.x, actor.y = x, 172
                actor.view_bounds = (0, 0, 1490, 720)
                actor.facing = -facing
                strike = SimpleNamespace(type=pico.SDL_MOUSEBUTTONDOWN, button=pico.SDL_BUTTON_LEFT)
                actor.control(strike)
                level.update(.5)
                self.assertNotIn(COVER_KEY, layout.opened)
                actor.facing = facing
                actor.control(strike)
                level.update(.2)
                self.assertIn(COVER_KEY, layout.opened)
                self.assertLess(layout.cover_fraction, 1)
                level.update(.6)
                self.assertIn(COVER_BOUNDS, layout.physical_terrain)
                actor.x, actor.y = 1100, 172
                self.assertTrue(actor.grounded)
                level.enter_room('S05')
                level.enter_room('S04')
                self.assertIn(COVER_BOUNDS, layout.physical_terrain)
                level.reset_combat()
                level.enter_room('S04')
                self.assertNotIn(COVER_BOUNDS, layout.physical_terrain)
                self.assertNotIn(COVER_KEY, layout.opened)

    def test_fan_push_stays_on_ground_and_reverse_walk_and_guard_work(self):
        level = self.scene.level
        level.enter_room('C04')
        actor, layout = level.player, level.layout
        actor.x, actor.y = 500, 178
        actor.view_bounds = (0, 0, 1610, 720)
        layout.wind_elapsed = 1.6
        level.update(.2)
        self.assertAlmostEqual(actor.x, 500 + WIND_SPEED * .2)
        self.assertTrue(actor.grounded)
        actor.pressed.add(pico.SDLK_a)
        level.update(.2)
        self.assertLess(actor.x, 500)
        actor.pressed.clear()
        actor.teleport_guard_remaining = .25
        x = actor.x
        level.update(.2)
        self.assertEqual(actor.x, x)
        self.assertEqual(actor.hp, actor.MAX_HP)
        actor.x = 800
        level.update(.2)
        self.assertEqual(actor.x, 800)

    def test_charge_escape_rearms_fall_from_new_safe_side(self):
        level = self.scene.level
        pit = level.pits.rooms['S04'][0]
        actor = self.place('S04', pit, 'left')
        actor.x, actor.y = (pit['left'] + pit['right']) / 2, pit['top'] - 50
        self.scene.update(0)
        self.assertIsNotNone(level.pits.falling)
        x, y = pit['respawn_right']
        actor.arrive_at_charge((x, y + BODY_HEIGHT / 2))
        self.scene.update(0)
        self.assertIsNone(level.pits.falling)
        actor.x, actor.y = (pit['left'] + pit['right']) / 2, pit['bottom'] - 1
        self.scene.update(0)
        self.assertEqual(actor.collision_position, tuple(pit['respawn_right']))
        self.assertEqual(actor.hp, 4)

    def test_airborne_return_does_not_replace_last_safe_approach_side(self):
        level = self.scene.level
        pit = level.pits.rooms['S04'][0]
        for near_edge in (False, True):
            with self.subTest(partial_support=near_edge):
                actor = self.place('S04', pit, 'left')
                if near_edge:
                    # 발끝만 반대편에 걸친 상태는 온몸이 지지되는 안전 착지가 아니다.
                    actor.x, actor.y = pit['right'] + 8, pit['top']
                    self.assertTrue(actor.grounded)
                else:
                    actor.x, actor.y = pit['right'] + 50, pit['top'] + 50
                    actor.velocity_y = -100
                    self.assertFalse(actor.grounded)
                level.pits.observe(actor)
                actor.x, actor.y = (pit['left'] + pit['right']) / 2, pit['bottom'] - 1
                self.scene.update(0)
                self.assertEqual(actor.collision_position, tuple(pit['respawn_left']))
                self.assertEqual(actor.hp, 4)


if __name__ == '__main__':
    unittest.main()
