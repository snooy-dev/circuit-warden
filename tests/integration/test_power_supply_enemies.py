"""전원 구역 몬스터의 배치와 공유 전투 판정."""

import json
import unittest
from itertools import product
from unittest.mock import Mock, patch

import pico2d.pico2d as pico

from game.character import HURT_RISE_SPEED
from game.enemy import CoilSentry, CoolingFan, DiodeHopper, Enemy, LeakingCapacitor, PowerAssembly
from game.scene import CharacterScene, DEFAULT_SIZE
from game.power_supply_map import MAP_FILE
from game_framework.collision import overlaps


class PowerSupplyFixture(unittest.TestCase):
    def author_point(self, x, y, room=None):
        transform = json.loads(MAP_FILE.read_text(encoding='utf-8'))['source_transform']
        x += sum(width for cut, width in transform['x_insertions'] if x > cut)
        y += transform['y_offset'] + transform['room_y_offsets'].get(room, 0)
        return self.level.layout._point(x, y)

    def setUp(self):
        surface = pico.SDL_CreateRGBSurfaceWithFormat(0, 800, 600, 32, pico.SDL_PIXELFORMAT_RGBA32)
        self.assertTrue(surface)
        self.addCleanup(pico.SDL_FreeSurface, surface)
        renderer = pico.SDL_CreateSoftwareRenderer(surface)
        self.assertTrue(renderer)
        self.addCleanup(pico.SDL_DestroyRenderer, renderer)
        self.enterContext(patch.object(pico, 'renderer', renderer, create=True))
        self.enterContext(patch.object(pico, 'canvas_height', 600, create=True))
        self.enterContext(patch.object(pico, 'window', None, create=True))
        self.enterContext(patch.object(pico, 'SDL_SetWindowTitle'))
        self.scene = CharacterScene(power_supply=True)
        self.scene.enter(Mock(reset_generation=0, output_valid=True, viewport=(0, 0, 800, 600),
                              fullscreen=False, window_size=DEFAULT_SIZE))
        self.addCleanup(self.scene.exit)
        self.level = self.scene.level
        self.level.finish_power_entry()


class PowerSupplyEnemyTests(PowerSupplyFixture):
    def test_spawns_clear_terrain_and_controls_and_reset(self):
        level = self.level
        layout = level.layout
        enemies = tuple(level.enemies)
        self.assertGreaterEqual([type(enemy) for enemy in enemies].count(Enemy), 4)
        self.assertGreaterEqual(sum(isinstance(enemy, CoolingFan) for enemy in enemies), 2)
        self.assertGreaterEqual(sum(isinstance(enemy, LeakingCapacitor) for enemy in enemies), 2)
        self.assertIsInstance(level.boss, PowerAssembly)
        self.assertNotIn(None, {enemy.room for enemy in enemies})
        self.assertFalse({'intake', 'output-terminal'} & {enemy.room for enemy in enemies})
        terrain = tuple(c.bounds for c in layout.terrain) + tuple(b for _, b in layout.devices)
        for enemy in enemies:
            with self.subTest(room=enemy.room, position=enemy.collision_position):
                left, bottom, _, top = enemy.body.bounds_at((enemy.x_limits[0], enemy.y))
                right = enemy.body.bounds_at((enemy.x_limits[1], enemy.y))[2]
                swept = (left, bottom, right, top)
                self.assertFalse(any(overlaps(swept, b) for b in (*terrain, layout.busbar)))
                self.assertEqual(layout.room_at((left, top)), enemy.room)
                self.assertEqual(layout.room_at((right, top)), enemy.room)
                if not isinstance(enemy, CoolingFan):
                    self.assertTrue(any(b[3] == bottom and b[0] <= left and right <= b[2]
                                        for b in terrain))
                if enemy.attack_body is not enemy.body:
                    pulse = enemy.attack_body.bounds_at(enemy.collision_position)
                    self.assertFalse(any(overlaps(pulse, b) for b in terrain))
        positions = [enemy.collision_position for enemy in enemies]
        first = enemies[0]
        first.take_hit()
        first.x += 10
        enemies[-1].destroy()
        level.reset_combat()
        self.assertTrue(all(enemy.level is None for enemy in enemies))
        self.assertEqual([enemy.collision_position for enemy in level.enemies], positions)
        self.assertTrue(all(enemy.hp == enemy.MAX_HP for enemy in level.enemies))
        self.assertIs(level.enemies[0].clips, first.clips)

    def test_one_swing_hits_each_eligible_enemy_once(self):
        level = self.level
        actor = level.player
        first, second = [enemy for enemy in level.enemies if type(enemy) is Enemy][:2]
        second.x, second.y, second.room = first.x + 20, first.y, first.room
        actor.x, actor.y, actor.facing = first.x - 82, first.y, 1
        for enemy in (first, second):
            enemy.state, enemy.state_remaining = 'recover', 3
        event = Mock(type=pico.SDL_KEYDOWN, key=pico.SDLK_j)
        self.scene.handle_event(event)
        for _ in range(30):
            self.scene.update(1 / 60)
        self.assertEqual((first.hp, second.hp), (first.MAX_HP - 1, second.MAX_HP - 1))
        self.assertEqual(actor.hp, actor.MAX_HP)

    def test_inactive_enemy_bodies_only_stop_falls_by_inflicting_damage(self):
        level = self.level
        kinds = Enemy, CoolingFan, LeakingCapacitor, DiodeHopper, CoilSentry, PowerAssembly
        for kind in kinds:
            for state, protected in product(('idle', 'recover'), (False, True)):
                with self.subTest(kind=kind.__name__, state=state, protected=protected):
                    level.reset_combat()
                    level.finish_power_entry()
                    enemy = next(enemy for enemy in level.enemies if type(enemy) is kind)
                    enemy.state, enemy.state_remaining = state, 1
                    actor = level.player
                    top = enemy.hurt_box[3]
                    actor.x, actor.y = enemy.x, top + 4
                    actor.invulnerability_remaining = .1 if protected else 0
                    actor._machine.jump()
                    actor.jump_phase, actor.velocity_y = 'fall', -170

                    level.update(.05)

                    if protected:
                        self.assertEqual((actor.hp, actor.state), (actor.MAX_HP, 'jump'))
                        self.assertEqual(actor.x, enemy.x)
                        self.assertLess(actor.y, top)
                        self.assertLess(actor.velocity_y, 0)
                    else:
                        self.assertEqual((actor.hp, actor.state), (actor.MAX_HP - 1, 'hurt'))
                        self.assertEqual(actor.velocity_y, HURT_RISE_SPEED)
                    self.assertIsNone(enemy.last_contact_charge)

    def test_dust_charge_and_recoil_cannot_leave_its_lane(self):
        enemy = next(enemy for enemy in self.level.enemies if type(enemy) is Enemy)
        actor = self.level.player
        actor.x, actor.y = enemy.x, enemy.y + 110
        enemy.x = enemy.x_limits[1] - 4
        enemy.state, enemy.state_remaining, enemy.facing = 'charge', .28, 1
        enemy.update(.1)
        self.assertEqual(enemy.x, enemy.x_limits[1])
        enemy.take_hit(1)
        enemy.update(.07)
        self.assertEqual(enemy.x, enemy.x_limits[1])

    def test_fan_warns_then_crosses_fixed_lane_in_both_directions(self):
        fan = next(enemy for enemy in self.level.enemies if isinstance(enemy, CoolingFan))
        actor = self.level.player
        actor.x, actor.y = fan.x - 110, fan.y - 28
        start = fan.collision_position
        fan.update(.38)
        self.assertEqual((fan.state, fan.facing, fan.collision_position), ('windup', -1, start))
        self.assertTrue(all(charge is None for _, _, _, charge in fan.motion))
        fan.update(.74)
        self.assertEqual(fan.state, 'recover')
        self.assertAlmostEqual(fan.x, fan.x_limits[0])
        self.assertEqual(fan.y, start[1])
        self.assertIn(1, [charge for _, _, _, charge in fan.motion])
        self.assertTrue(all(dx < 0 for _, _, (dx, _), charge in fan.motion if charge is not None))
        actor.x = fan.x + 75
        start_x = fan.x
        fan.update(fan.TIMINGS['recover'] + .18 + .48 + .46 + .01)
        self.assertEqual((fan.state, fan.y, fan.facing), ('recover', start[1], 1))
        self.assertAlmostEqual(fan.x, min(fan.x_limits[1], start_x + fan.FLIGHT_SPEED * fan.TIMINGS['charge']))
        fan.x = fan.x_limits[1]
        fan.state, fan.state_remaining = 'charge', .20
        fan.update(.10)
        self.assertTrue(fan.motion)
        self.assertTrue(all(delta == (0, 0) and charge is None for _, _, delta, charge in fan.motion))

    def test_dust_returns_to_its_spawn_when_player_is_above_detection(self):
        enemy, actor = next(enemy for enemy in self.level.enemies if type(enemy) is Enemy), self.level.player
        actor.x, actor.y = enemy.home_x, enemy.y + 130
        enemy.x -= 60
        enemy.state, enemy.state_remaining = 'recover', .05
        enemy.update(.50)
        self.assertGreater(enemy.x, enemy.home_x - 60)
        self.assertLess(enemy.x, enemy.home_x)
        for _ in range(150):
            enemy.update(.01)
            if enemy.state == 'idle':
                break
        self.assertAlmostEqual(enemy.x, enemy.home_x)
        self.assertEqual(enemy.state, 'idle')
        enemy.update(.20)
        self.assertEqual(enemy.state, 'patrol')
        self.assertTrue(all(charge is None for _, _, _, charge in enemy.motion))

    def test_dust_waits_for_actual_windup_range_at_lane_edge(self):
        enemy, actor = next(enemy for enemy in self.level.enemies if type(enemy) is Enemy), self.level.player
        enemy.x = enemy.x_limits[1]
        enemy.state = 'approach'
        actor.x, actor.y = enemy.x + 73, enemy.y
        enemy.update(1 / 60)
        self.assertEqual((enemy.state, enemy.x), ('approach', enemy.x_limits[1]))
        actor.x -= 1
        enemy.update(1 / 60)
        self.assertEqual(enemy.state, 'windup')

    def test_leaving_room_ends_attack_and_return_requires_new_windup(self):
        cap = next(enemy for enemy in self.level.enemies if isinstance(enemy, LeakingCapacitor))
        actor = self.level.player
        cap.state, cap.state_remaining, cap._charge_id = 'charge', .12, 1
        actor.x, actor.y = self.level.layout.player_start
        cap.update(.016)
        self.assertEqual((cap.state, cap.motion), ('idle', []))
        actor.x, actor.y = cap.x - 110, cap.y
        cap.update(.20)
        self.assertEqual(cap.state, 'windup')
        self.assertTrue(all(charge is None for _, _, _, charge in cap.motion))

    def test_capacitor_discharges_outside_its_body_after_windup(self):
        level = self.level
        cap = next(enemy for enemy in level.enemies if isinstance(enemy, LeakingCapacitor))
        actor = level.player
        actor.x, actor.y = cap.x - 104, cap.y
        start = cap.collision_position
        self.assertFalse(overlaps(actor.hurt_box, cap.hurt_box))
        self.assertTrue(actor.can_place_center(actor.center))
        level.update(cap.TIMINGS['idle'] + cap.TIMINGS['windup'] - .03)
        self.assertEqual((cap.state, actor.hp), ('windup', actor.MAX_HP))
        level.update(.05)
        self.assertEqual((cap.state, actor.hp, cap.collision_position),
                         ('charge', actor.MAX_HP - 1, start))
        self.assertEqual(cap.last_contact_charge, 1)

    def test_pulse_can_be_jumped_and_protection_consumes_its_contact(self):
        for airborne in (True, False):
            with self.subTest(airborne=airborne):
                level = self.level
                level.reset_combat()
                level.finish_power_entry()
                cap = next(enemy for enemy in level.enemies if isinstance(enemy, LeakingCapacitor))
                actor = level.player
                actor.x, actor.y = cap.x + 80, cap.y + (84 if airborne else 0)
                cap.state, cap.state_remaining = 'windup', .01
                cap._charge_id = 1
                actor.teleport_guard_remaining = 0 if airborne else .05
                level.update(.02)
                self.assertEqual(actor.hp, actor.MAX_HP)
                self.assertEqual(cap.last_contact_charge, None if airborne else 1)
                if not airborne:
                    level.update(.1)
                    self.assertEqual(actor.hp, actor.MAX_HP)
