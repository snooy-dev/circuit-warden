"""실제 갭의 양방향 낙하·상태 정리·진행 보존을 SDL 자산으로 검사한다."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

import pico2d.pico2d as pico

from game.character import BODY_HEIGHT
from game.charge import Charge
from game.enemy import Enemy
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
        for x, feet, key in ((1010, 250, pico.SDLK_d), (1185, 245, pico.SDLK_a)):
            actor = self.stand('S04', x, feet)
            actor.control(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_SPACE))
            actor.pressed.add(key)
            for _ in range(100):
                level.update(.01)
                if actor.grounded and (actor.x > 1194 if x < 1100 else actor.x < 996):
                    break
            self.assertTrue(actor.grounded)
            self.assertEqual(actor.hp, actor.MAX_HP)
            self.assertTrue(actor.x > 1168 if x < 1100 else actor.x < 1032)
        actor = self.stand('S04', 1016, 250)
        actor.pressed.add(pico.SDLK_d)
        level.update(.62)
        self.assertEqual(actor.hp, actor.MAX_HP - 1)

    def test_downstrike_on_finger_reaches_upper_shelf(self):
        level = self.scene.level
        actor = self.stand('S02', 892, 105)
        jump = SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_SPACE)
        actor.control(jump)
        actor.pressed.add(pico.SDLK_d)
        peak = actor.y
        for _ in range(100):
            level.update(.01)
            peak = max(peak, actor.y)
        self.assertGreater(peak, 250)
        self.assertLess(peak, 360)
        self.assertEqual(actor.y, 85)

        actor = self.stand('S02', 997, 85)
        actor.control(jump)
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
            if actor.y >= 362:
                break
            level.update(.01)
        self.assertGreaterEqual(actor.y, 362)
        actor.pressed.add(pico.SDLK_d)
        level.update(.48)
        self.assertTrue(actor.grounded)
        self.assertEqual(actor.y, 360)
        self.assertEqual(actor.hp, actor.MAX_HP)

    def test_distribution_pins_limit_retreat_and_can_be_jumped_from_the_right(self):
        level = self.scene.level
        actor = self.stand('S07', 550, 148)
        actor.pressed.add(pico.SDLK_a)
        for _ in range(50):
            level.update(.01)
            if actor.hp < actor.MAX_HP:
                actor.pressed.clear()
                break
        self.assertEqual(actor.hp, actor.MAX_HP - 1)
        for _ in range(150):
            level.update(.01)
            if actor.grounded and actor.state == 'idle':
                break
        self.assertGreater(actor.x, 508)
        actor.pressed.add(pico.SDLK_a)
        for _ in range(100):
            level.update(.01)
            if actor.x <= 550:
                break
        self.assertAlmostEqual(actor.x, 550, delta=3)
        actor.pressed.clear()
        level.update(actor.invulnerability_remaining)
        actor.control(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_SPACE))
        actor.pressed.add(pico.SDLK_a)
        level.update(.9)
        self.assertLess(actor.x, 396)
        self.assertTrue(actor.grounded)
        self.assertEqual(actor.hp, actor.MAX_HP - 1)

    def test_harness_upper_jump_clears_the_pins_and_a_missed_jump_has_a_low_exit(self):
        level = self.scene.level
        for jump in (True, False):
            with self.subTest(jump=jump):
                actor = self.stand('S08', 550, 265)
                for enemy in level.enemies:
                    enemy.destroy()
                actor.pressed.add(pico.SDLK_d)
                if jump:
                    actor.control(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_SPACE))
                    level.update(.8)
                    self.assertEqual((actor.y, actor.hp), (395, actor.MAX_HP))
                    self.assertTrue(actor.grounded)
                else:
                    for _ in range(85):
                        level.update(.01)
                        if actor.x >= 647:
                            actor.pressed.clear()
                    for _ in range(150):
                        level.update(.01)
                        if actor.grounded and actor.state == 'idle':
                            break
                    self.assertEqual((actor.y, actor.hp), (126, actor.MAX_HP - 1))
                    level.update(actor.invulnerability_remaining)
                    actor.control(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_SPACE))
                    actor.pressed.add(pico.SDLK_d)
                    level.update(.9)
                    self.assertGreater(actor.x, 732)
                    self.assertEqual((actor.y, actor.hp), (199, actor.MAX_HP - 1))

    def test_s06_sheet_metal_platform_supports_player_after_prolonged_standing(self):
        level = self.scene.level
        actor = self.stand('S06', 905, 350)
        level.update(4.)
        self.assertTrue(actor.grounded)
        self.assertEqual((actor.x, actor.y, actor.hp), (905, 350, actor.MAX_HP))
        self.assertIn((835, 310, 1000, 350), level.layout.room.terrain)

    def test_c03_has_no_drift_in_the_first_fin_jump(self):
        level = self.scene.level
        actor = self.stand('C03', 470, 305)
        level.update(1.7)
        actor.control(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_SPACE))
        level.update(.22)
        self.assertEqual(actor.x, 470)
        self.assertGreater(actor.y, 305)
        self.assertEqual(len(level.pits.rooms['C04']), 2)

    def test_c07_clear_floor_allows_waiting_and_walking_to_both_exits(self):
        level = self.scene.level
        level.layout.opened.add('cooling')
        for key, destination in ((pico.SDLK_d, 'C08'), (pico.SDLK_a, 'C06')):
            with self.subTest(destination=destination):
                actor = self.stand('C07', 1050, 167)
                for enemy in level.enemies:
                    enemy.destroy()
                level.update(5.)
                self.assertEqual((actor.x, actor.y, actor.hp), (1050, 167, actor.MAX_HP))
                actor.pressed.add(key)
                for _ in range(180):
                    self.scene.update(1/30)
                    if level.layout.room_id == destination:
                        break
                self.assertEqual(level.layout.room_id, destination)
                self.assertTrue(actor.grounded)
                self.assertEqual(actor.hp, actor.MAX_HP)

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
