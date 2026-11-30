"""실제 갭의 양방향 낙하·상태 정리·진행 보존을 SDL 자산으로 검사한다."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

import pico2d.pico2d as pico

from game.character import BODY_HEIGHT
from game.charge import Charge
from game.enemy import Enemy
from game.level_gimmicks import BOARD_BOUNDS, FAN_OPENING, WIND_SPEED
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
        self.assertEqual({entry['id'] for entry in level.pits.pits}, {'C04-wide', 'C04-medium'})
        self.assertNotIn(pit['id'], level.pits.sides)

    def stand(self, room, x, feet):
        self.scene.level.enter_room(room)
        actor = self.scene.character
        actor.arrive_at_charge((x, feet + BODY_HEIGHT / 2))
        actor.view_bounds = (0, 0, *self.scene.level.layout.room.size)
        actor.clear_input()
        self.assertTrue(actor.grounded)
        return actor

    def test_pins_can_be_jumped_in_both_directions_but_walking_hurts(self):
        level = self.scene.level
        for x, key in ((1016, pico.SDLK_d), (1182, pico.SDLK_a)):
            actor = self.stand('S04', x, 172)
            actor.control(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_SPACE))
            actor.pressed.add(key)
            level.update(1.)
            self.assertTrue(actor.grounded)
            self.assertEqual(actor.hp, actor.MAX_HP)
            self.assertTrue(actor.x > 1168 if x < 1100 else actor.x < 1032)
        actor = self.stand('S04', 1016, 172)
        actor.pressed.add(pico.SDLK_d)
        level.update(.25)
        self.assertEqual(actor.hp, actor.MAX_HP - 1)

    def test_downstrike_on_finger_reaches_upper_shelf(self):
        level = self.scene.level
        actor = self.stand('S02', 997, 85)
        actor.control(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_SPACE))
        for _ in range(140):
            level.update(.01)
            if actor.velocity_y < 0 and 130 < actor.y < 165:
                break
        self.assertLess(actor.velocity_y, 0)
        self.assertGreater(actor.y, 130)
        actor.control(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_s))
        actor.control(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_j))
        level.update(.10)
        self.assertGreater(level.layout.spring_fraction, 0)
        for _ in range(50):
            if actor.y >= 314:
                break
            level.update(.01)
        self.assertGreaterEqual(actor.y, 314)
        actor.pressed.add(pico.SDLK_d)
        level.update(.48)
        self.assertTrue(actor.grounded)
        self.assertEqual(actor.y, 312)
        self.assertEqual(actor.hp, actor.MAX_HP)

    def test_board_gives_time_to_leave_then_drops_to_safe_recovery_and_waits_for_clearance(self):
        level = self.scene.level
        actor = self.stand('S06', 905, 350)
        layout = level.layout
        level.update(.52)
        self.assertIn(BOARD_BOUNDS, layout.physical_terrain)
        self.assertGreater(layout.board_load, .5)
        level.update(.65)
        self.assertNotIn(BOARD_BOUNDS, layout.physical_terrain)
        self.assertEqual((actor.y, actor.hp), (180, actor.MAX_HP))
        self.assertTrue(actor.grounded)
        level.update(2.5)
        self.assertEqual(layout.board_fraction, 1)
        self.assertNotIn(BOARD_BOUNDS, layout.physical_terrain)
        actor.control(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_SPACE))
        actor.pressed.add(pico.SDLK_a)
        for _ in range(120):
            level.update(.01)
            if actor.x <= 795:
                actor.pressed.discard(pico.SDLK_a)
            if actor.grounded and actor.y == 260:
                break
        self.assertTrue(actor.grounded)
        self.assertEqual(actor.y, 260)
        level.update(.3)
        self.assertEqual(layout.board_fraction, 0)
        self.assertIn(BOARD_BOUNDS, layout.physical_terrain)

    def test_tier_wind_changes_takeoff_drift_and_is_absent_in_c04(self):
        level = self.scene.level
        positions = []
        for time in (0., 1.7):
            actor = self.stand('C03', 470, 305)
            level.layout.wind_elapsed = time
            actor.control(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_SPACE))
            level.update(.22)
            positions.append(actor.x)
            self.assertGreater(actor.y, 305)
        self.assertAlmostEqual(positions[0], 470)
        self.assertGreater(positions[1], 470 + WIND_SPEED * .15)
        actor = self.stand('C04', 400, 178)
        level.update(2)
        self.assertEqual(actor.x, 400)
        self.assertEqual(len(level.pits.rooms['C04']), 2)

    def test_rotor_only_damages_in_the_broken_opening_while_running(self):
        level = self.scene.level
        actor = self.stand('C07', 1050, 167)
        layout = level.layout
        level.update(.2)
        self.assertEqual(actor.hp, actor.MAX_HP)
        actor.x = FAN_OPENING[0] - 30
        layout.fan_elapsed = 2.9
        level.update(.15)
        self.assertEqual(actor.hp, actor.MAX_HP)
        actor.x = 1050
        actor.y = 375
        level.update(.15)
        self.assertEqual(actor.hp, actor.MAX_HP)
        actor.y = 167
        level.update(.15)
        self.assertEqual(actor.hp, actor.MAX_HP - 1)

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
