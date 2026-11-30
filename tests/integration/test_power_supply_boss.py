"""보스의 세 공격, 몸통 고도, 셔터와 재시작."""

from types import SimpleNamespace

import pico2d.pico2d as pico

from game_framework.collision import overlaps
from .test_power_supply_enemies import PowerSupplyFixture


class PowerSupplyBossTests(PowerSupplyFixture):
    def test_enlarged_leap_clears_terrain_at_both_lane_ends(self):
        boss, actor = self.level.boss, self.level.player
        terrain = [c.bounds for c in self.level.layout.terrain]
        for destination in boss.x_limits:
            boss.x, boss.y = destination, boss.floor
            boss._charge_id = 2
            actor.x, actor.y = destination, boss.floor
            boss._choose_attack(actor, 0)
            for _ in range(162):
                boss.update(1 / 120)
                self.assertFalse(any(overlaps(boss.hurt_box, rect) for rect in terrain),
                                 (destination, boss.state, boss.hurt_box))
            self.assertEqual(boss.state, 'slam')

    def test_enlarged_projectile_stops_at_thin_terrain(self):
        from game_framework import Collider, GameObject
        boss, actor = self.level.boss, self.level.player
        actor.x, actor.y = boss.x + 430, boss.floor
        boss.facing = 1
        boss._charge_id = 1
        boss._set_state('shot')
        x, y = boss.bolt
        wall = GameObject()
        wall.colliders = (Collider((x + 50, y - 30, x + 51, y + 30), 'terrain', blocks={'enemy'}),)
        self.level.spawn(wall)
        boss._advance_bolt(0, .3)
        self.assertIsNone(boss.bolt)
        motion = boss.extra_attacks[-1][1]
        self.assertAlmostEqual(motion[1][0] + motion[2][0] + boss.bolt_box.bounds[2], x + 50)

    def place(self, map_x, map_y):
        self.level.player.x, self.level.player.y = self.author_point(map_x, map_y)

    def test_gate_requires_both_relay_and_boss_and_resets(self):
        level = self.level
        actor, layout, boss = level.player, level.layout, level.boss
        self.assertIn(layout.boss_gate, layout.closed_shutters)
        self.place(6550, 2796)
        layout.interact(actor)
        self.assertTrue(layout.power_restored)
        self.place(1350, 632)
        self.assertNotEqual(layout.navigation_hint(actor), 'RIGHT TO OUTPUT TERMINAL')
        floor = actor.y
        self.assertLess(level.blocking_contact(actor, actor.body, (-150, 0)), 1)
        actor.y += 112
        self.assertLess(level.blocking_contact(actor, actor.body, (-150, 0)), 1)
        actor.y = floor
        self.assertTrue(layout.blocks_teleport(actor, *self.author_point(1278, 590.5)))
        self.place(570, 632)
        self.assertFalse(layout.check_output(actor))
        for _ in range(boss.MAX_HP):
            boss.take_hit()
        level.update(.016)
        self.assertIsNone(boss.level)
        self.assertNotIn(layout.boss_gate, layout.closed_shutters)
        self.assertEqual(layout.navigation_hint(actor), 'RIGHT TO OUTPUT TERMINAL')
        self.place(670, 632)
        self.assertEqual(layout.navigation_hint(actor), 'LEFT TO OUTPUT TERMINAL')
        self.place(570, 632)
        self.assertTrue(layout.check_output(actor))
        self.assertIsNone(layout.navigation_hint(actor))
        self.place(1350, 632)
        self.assertIsNone(level.blocking_contact(actor, actor.body, (-150, 0)))
        level.reset_combat()
        self.assertIsNot(level.boss, boss)
        self.assertEqual(level.boss.hp, boss.MAX_HP)
        self.assertIn(layout.boss_gate, layout.closed_shutters)
        self.assertFalse(layout.power_restored or layout.boss_defeated or layout.reached_output)

    def test_lash_warns_and_only_damages_its_locked_side(self):
        for face, cross in ((-1, False), (1, False), (-1, True)):
            with self.subTest(face=face, cross=cross):
                level = self.level
                level.reset_combat()
                level.finish_power_entry()
                boss, actor = level.boss, level.player
                actor.x, actor.y = boss.x + face * 230, boss.floor
                level.update(boss.TIMINGS['intro'] + 1.00)
                self.assertEqual((boss.state, boss.facing, actor.hp), ('lash_windup', face, 5))
                if cross:
                    actor.x = boss.x - face * 230
                level.update(.12)
                self.assertEqual(actor.hp, 5 if cross else 4)
                self.assertEqual(boss.state, 'lash')

    def test_bolt_sweeps_player_without_pushing_into_boss_body(self):
        level = self.level
        boss, actor = level.boss, level.player
        actor.x, actor.y = boss.x - 430, boss.floor
        level.update(boss.TIMINGS['intro'] + 1.04)
        self.assertEqual((boss.state, actor.hp), ('shot_windup', 5))
        level.update(.80)
        self.assertEqual((boss.state, actor.hp, boss.last_contact_charge), ('shot', 4, 1))
        level.update(.4)
        self.assertLess(actor.x, boss.x - 430)
        self.assertEqual(actor.hp, 4)

    def test_leap_allows_underpass_then_slam_uses_marked_low_area(self):
        level = self.level
        boss, actor = level.boss, level.player
        actor.x, actor.y = boss.x - 300, boss.floor
        boss._charge_id = 2
        level.update(boss.TIMINGS['intro'] + .4)
        self.assertEqual(boss.state, 'jump_windup')
        landing = boss.landing
        actor.x = landing - 200
        level.update(.91)
        self.assertEqual(boss.state, 'leap')
        self.assertGreater(boss.y, boss.floor + 180)
        self.assertTrue(actor.can_place_center((boss.x, actor.center[1])))
        self.assertFalse(overlaps(actor.hurt_box, boss.hurt_box))
        level.update(.44)
        self.assertEqual((boss.state, boss.x, actor.hp), ('slam', landing, 4))
        self.assertAlmostEqual(boss.y, boss.floor)
        self.assertEqual(boss.last_contact_charge, 3)

    def test_retreat_clears_projectile_and_keeps_damage(self):
        boss, actor = self.level.boss, self.level.player
        actor.x, actor.y = boss.x - 430, boss.floor
        self.level.update(boss.TIMINGS['intro'] + 1.19)
        self.assertIsNotNone(boss.bolt)
        boss.take_hit(1)
        actor.x, actor.y = self.level.layout.player_start
        self.level.update(.016)
        self.assertEqual((boss.hp, boss.state, boss.bolt), (boss.MAX_HP - 1, 'idle', None))
        self.assertIn(self.level.layout.boss_gate, self.level.layout.closed_shutters)

    def test_ground_sword_does_not_hit_boss_above_its_sweep(self):
        boss, actor = self.level.boss, self.level.player
        actor.x, actor.y = boss.x - 185, boss.floor
        boss._charge_id = 2
        self.level.update(boss.TIMINGS['intro'] + 1.27)
        self.assertEqual(boss.state, 'leap')
        actor.x, actor.facing = boss.x - 105, 1
        actor.view_bounds = self.level.layout.rooms[boss.room]
        actor.control(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_j))
        self.level.update(.016)
        self.level.update(.04)
        self.assertTrue(actor.attack_sweeps)
        self.assertGreater(boss.hurt_box[1], actor.y + 70)
        self.assertEqual(boss.hp, boss.MAX_HP)
