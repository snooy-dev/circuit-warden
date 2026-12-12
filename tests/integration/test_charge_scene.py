import json
import unittest
import weakref
from itertools import combinations
from math import dist
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pico2d.pico2d as pico

from game.charge import ACTIVATION_DISTANCE, ASSETS, MAX_CAST_CHARGES
from game.character import BODY_HEIGHT, GROUND_Y
from game.scene import CAST_COOLDOWN, CAST_LIFETIME, CAST_LIMIT, CAST_SPACING, ENVIRONMENT_RECHARGE, CharacterScene
from game.teleport_link import DURATION, TeleportLink
from game.training_map import TrainingMap
from tests.integration import test_character_scene as fixtures


class ChargeSceneTests(unittest.TestCase):
    setUp = fixtures.CharacterSceneTests.setUp

    def open_scene(self, scene=None):
        self.scene = scene or CharacterScene()
        self.scene.enter(self.app)
        self.addCleanup(self.scene.exit)
        return self.scene

    def click(self, position, button=pico.SDL_BUTTON_LEFT):
        x, y = self.scene.transform.point(*position)
        self.scene.handle_event(SimpleNamespace(type=pico.SDL_MOUSEBUTTONDOWN,
                                                button=button, x=x, y=y))

    def key(self, key, kind=pico.SDL_KEYDOWN, *, repeat=False):
        self.scene.handle_event(SimpleNamespace(type=kind, key=key, repeat=repeat))

    def test_capacitor_extends_cast_and_selection_and_travels_to_standby(self):
        scene = self.open_scene(CharacterScene(power_supply=True))
        level, actor = scene.level, scene.character
        x, y = actor.center
        target_point = (x + 216, y + 288)
        with patch.object(level, '_can_place_skill_charge', side_effect=lambda p: p == target_point):
            self.assertFalse(level._cast_positions())
            level.layout.buffer_cell = True
            self.key(pico.SDLK_r)
        charges = tuple(level.skill_charges)
        self.assertEqual(len(charges), 1)
        self.assertGreater(dist(actor.center, charges[0].position), ACTIVATION_DISTANCE)
        self.assertTrue(charges[0].active)
        level.cast_charge()
        scene.update(.25)
        scene._service_transfer('standby')

        standby = self.open_scene(self.app.change_scene.call_args.args[0])
        self.assertFalse(standby.level.skill_charges)
        self.assertEqual(standby.level.cast_charges, 1)
        self.assertAlmostEqual(standby.level._cast_cooldown, CAST_COOLDOWN - .25)
        scene.exit()
        self.assertTrue(all(charge.level is None for charge in charges))
        self.assertFalse(level.skill_charges)
        charge = standby.level.charges[0]
        cx, cy = charge.position
        self.assertTrue(charge.in_range((cx - 420, cy)))
        self.assertFalse(charge.in_range((cx - 421, cy)))

    def test_skill_cast_preserves_air_action_and_each_charge_is_spent_once(self):
        scene = self.open_scene()
        actor, level = scene.character, scene.level
        self.key(pico.SDLK_SPACE)
        scene.update(.18)
        self.assertFalse(actor.grounded)
        before = actor.center, actor.state

        self.key(pico.SDLK_r)
        charges = tuple(level.skill_charges)
        self.assertEqual(len(charges), CAST_LIMIT)
        self.assertEqual((actor.center, actor.state), before)
        previous = actor.center
        for charge in charges:
            self.assertTrue(charge.can_activate(previous))
            previous = charge.position
            self.assertTrue(actor.can_teleport(charge.position))
            self.assertIs(charge.art, level.charges[0].art)
        for first, second in combinations(level.charges, 2):
            if first in charges or second in charges:
                self.assertGreaterEqual(dist(first.position, second.position), CAST_SPACING)

        charge = charges[0]
        self.click(charge.position)
        self.assertEqual(actor.center, charge.position)
        self.assertTrue(charge.spent)
        self.assertIsNone(charge.level)
        self.assertNotIn(charge, level.charges)
        self.assertEqual(level.skill_charges, list(charges[1:]))

    def test_skill_lifetime_pause_and_restart(self):
        scene = self.open_scene()
        level = scene.level
        for enemy in level.enemies:
            enemy.destroy()
        self.key(pico.SDLK_r)
        first = tuple(level.skill_charges)
        self.assertEqual(len(first), CAST_LIMIT)
        self.assertEqual(level.cast_charges, 2)
        scene.handle_escape()
        self.assertTrue(scene.pause_menu.visible)
        scene.update(CAST_COOLDOWN)
        self.assertEqual(set(level._cast_lifetimes.values()), {CAST_LIFETIME})
        self.assertEqual(level._cast_cooldown, CAST_COOLDOWN)
        self.assertEqual(level.cast_charges, 2)
        scene.pause_menu.hide()

        scene.update(CAST_LIFETIME - .001)
        self.assertEqual(tuple(level.skill_charges), first)
        level.mode.pending_charge = first[-1]
        scene.update(.001)
        self.assertFalse(level.skill_charges)
        self.assertIsNone(level.mode.pending_charge)
        self.assertTrue(all(charge.level is None and charge not in level.charges for charge in first))
        self.key(pico.SDLK_r, pico.SDL_KEYUP)
        self.key(pico.SDLK_r)
        second = tuple(level.skill_charges)
        self.assertEqual(len(second), CAST_LIMIT)
        self.assertEqual(level.cast_charges, 1)

        self.scene.restart_from_pause()
        self.assertTrue(all(charge.level is None for charge in second))
        self.assertFalse(level.skill_charges)
        self.assertFalse(level._cast_lifetimes)
        self.assertEqual(level._cast_cooldown, 0.)
        self.assertEqual(level.cast_charges, MAX_CAST_CHARGES)
        self.key(pico.SDLK_r, pico.SDL_KEYUP)
        self.key(pico.SDLK_r)
        self.assertTrue(level.skill_charges)

    def test_three_casts_accumulate_nine_and_recover_one_by_one(self):
        scene = self.open_scene()
        level = scene.level
        for enemy in level.enemies:
            enemy.destroy()
        # 재고·수명 검사는 아홉 개를 수용할 수 있는 빈 공간에서 진행한다.
        self.enterContext(patch.object(level, '_can_place_skill_charge', return_value=True))
        self.enterContext(patch('game.scene.uniform', side_effect=lambda a, b: (a + b) / 2))
        environment = tuple(level.charges)
        self.assertEqual(level.cast_charges, 3)
        self.key(pico.SDLK_r)
        first = tuple(level.skill_charges)
        scene.update(.25)
        for remaining in (1, 0):
            previous = tuple(level.skill_charges)
            level.mode.pending_charge = previous[-1]
            self.key(pico.SDLK_r, pico.SDL_KEYUP)
            self.key(pico.SDLK_r)
            self.assertEqual(level.cast_charges, remaining)
            self.assertAlmostEqual(level._cast_cooldown, CAST_COOLDOWN - .25)
            self.assertTrue(all(charge.level is level for charge in previous))
            self.assertIs(level.mode.pending_charge, previous[-1])
            self.assertEqual(len(level.skill_charges), (3 - remaining) * 3)
            self.assertEqual(level.charges, [*environment, *level.skill_charges])
        for a, b in combinations(level.charges, 2):
            if a in level.skill_charges or b in level.skill_charges:
                self.assertGreaterEqual(dist(a.position, b.position), CAST_SPACING)
        current = tuple(level.skill_charges)
        self.key(pico.SDLK_r, pico.SDL_KEYUP)
        self.key(pico.SDLK_r)
        self.assertEqual(tuple(level.skill_charges), current)
        scene.update(CAST_LIFETIME - .25)
        self.assertTrue(all(charge.level is None for charge in first))
        self.assertEqual(len(level.skill_charges), 6)
        self.assertIs(level.mode.pending_charge, current[5])
        scene.update(.25)
        self.assertFalse(level.skill_charges)
        self.assertFalse(level._cast_lifetimes)
        self.assertIsNone(level.mode.pending_charge)
        scene.update(CAST_COOLDOWN - CAST_LIFETIME - .251)
        self.assertEqual(level.cast_charges, 0)
        scene.update(.001)
        self.assertEqual(level.cast_charges, 1)
        self.assertAlmostEqual(level._cast_cooldown, CAST_COOLDOWN)
        self.key(pico.SDLK_r)
        self.assertFalse(level.skill_charges, '누르고 있는 R은 재충전 후에도 시전하지 않는다.')
        level.mode.clear_input()
        self.key(pico.SDLK_r, repeat=True)
        self.assertEqual(level.cast_charges, 1)
        scene.update(CAST_COOLDOWN)
        self.assertEqual(level.cast_charges, 2)
        scene.update(CAST_COOLDOWN + .5)
        self.assertEqual((level.cast_charges, level._cast_cooldown), (3, 0.))

    def test_skill_skips_blocked_or_invalid_output(self):
        scene = self.open_scene()
        actor, level = scene.character, scene.level
        with patch.object(actor, 'can_teleport', return_value=False):
            self.key(pico.SDLK_r)
        self.key(pico.SDLK_r, pico.SDL_KEYUP)
        self.assertFalse(level.skill_charges)
        self.assertEqual(level._cast_cooldown, 0.)
        self.assertEqual(level.cast_charges, 3)

        self.app.output_valid = False
        self.key(pico.SDLK_r)
        self.key(pico.SDLK_r, pico.SDL_KEYUP)
        self.assertFalse(level.skill_charges)
        self.assertEqual(level._cast_cooldown, 0.)
        self.assertEqual(level.cast_charges, 3)
        self.app.output_valid = True
        self.key(pico.SDLK_r)
        self.assertEqual(len(level.skill_charges), CAST_LIMIT)
        self.key(pico.SDLK_r, pico.SDL_KEYUP)
        previous = tuple(level.skill_charges)
        scene.update(.125)
        timers = level._cast_lifetimes.copy(), level._cast_cooldown
        level.mode.pending_charge = previous[-1]
        with patch.object(actor, 'can_teleport', return_value=False):
            self.key(pico.SDLK_r)
        self.assertEqual(tuple(level.skill_charges), previous)
        self.assertIs(level.mode.pending_charge, previous[-1])
        self.assertEqual((level._cast_lifetimes, level._cast_cooldown), timers)
        self.assertEqual(level.cast_charges, 2)

    def test_cursor_chain_advances_and_can_be_used_in_order(self):
        scene = self.open_scene()
        actor, level = scene.character, scene.level
        for charge in level.charges:
            charge.spend()
        for enemy in level.enemies:
            enemy.destroy()
        actor.facing = -1
        x, y = actor.center

        def mouse(px, py):
            px._obj.value, py._obj.value = map(round, scene.transform.point(x + 320, y + 200))

        with patch.object(pico, 'SDL_GetMouseFocus', return_value=True), patch.object(
                pico, 'SDL_GetMouseState', side_effect=mouse):
            self.key(pico.SDLK_r)
        a, b, c = points = [charge.position for charge in level.skill_charges]
        self.assertEqual(CAST_SPACING, 160)
        self.assertNotEqual((b[0]-a[0])*(c[1]-b[1]), (b[1]-a[1])*(c[0]-b[0]))
        self.assertTrue(all(dist(i, j) >= 160 for i, j in combinations(points, 2)))
        for point in points:
            self.assertGreater((point[0]-x)*320 + (point[1]-y)*200, 0)
            self.assertLessEqual(dist((x, y), point), level.charge_range)
            self.click(point)
            if point == a:
                self.assertEqual(actor.center, a)
                scene.update(0)
            else:
                scene.update(DURATION)
                self.assertEqual(actor.center, point)
            x, y = point
        self.assertFalse(level.skill_charges)

    def test_cast_changes_with_aim_and_random_offset(self):
        scene = self.open_scene()
        actor, level = scene.character, scene.level
        x, y = actor.center
        for charge in level.charges:
            charge.spend()
        with patch.object(level, '_can_place_skill_charge', return_value=True):
            for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                paths = []
                for offset in (-.25, .25):
                    with patch('game.scene.uniform', side_effect=[.72, offset] * 3):
                        path = level._cast_positions((x + dx, y + dy))
                    self.assertEqual(len(path), 3)
                    self.assertGreater(dist(actor.center, path[-1]), level.charge_range)
                    for a, b in zip([actor.center, *path], path):
                        self.assertGreater((b[0]-a[0])*dx + (b[1]-a[1])*dy, 0)
                    paths.append(path)
                self.assertNotEqual(*paths)

    def test_cast_backtracks_and_leaves_unreachable_slots_empty(self):
        scene = self.open_scene()
        actor, level = scene.character, scene.level
        x, y = actor.center
        for charge in level.charges:
            charge.spend()
        first, second, last = (x + 96, y + 48), (x + 264, y + 48), (x + 456, y + 144)
        valid = {(x + 216, y + 48), first, second, last}
        with patch.object(level, '_can_place_skill_charge', side_effect=valid.__contains__), patch(
                'game.scene.uniform', side_effect=[.72, .16] * 6):
            self.assertEqual(level._cast_positions(), [first, second, last])
            valid.remove(last)
            self.assertEqual(level._cast_positions(), [first, second])

    def test_teleport_guard_covers_first_frame_and_expires_with_link(self):
        scene = self.open_scene()
        actor, level = scene.character, scene.level
        enemy = level.enemy
        charge = level.charges[0]
        charge.position = (-100, actor.center[1])
        self.click(charge.position)
        self.assertTrue(charge.spent)
        hp = actor.hp
        enemy.x_limits = (-400, 400)
        enemy.x = actor.x
        enemy.state, enemy.state_remaining = 'idle', 1
        scene.update(.15)
        self.assertEqual(actor.teleport_guard_remaining, DURATION)
        scene.update(DURATION - .001)
        self.assertEqual(actor.hp, hp)
        self.assertIsNotNone(level.mode.teleport_link)
        scene.update(.002)
        self.assertIsNone(level.mode.teleport_link)
        self.assertEqual(actor.hp, hp - 1)

    def test_chain_protects_enemy_contact_until_buffered_teleport(self):
        scene = self.open_scene()
        actor, level = scene.character, scene.level
        actor.hp = 1
        first, second, third = level.charges[:3]
        first.position = (-160, actor.center[1])
        second.position = (0, actor.center[1])
        third.position = (160, actor.center[1])
        enemy = level.enemy
        enemy.x_limits = (-400, 400)
        enemy.state, enemy.state_remaining = 'idle', 1
        self.click(first.position)
        scene.update(0)
        for charge in level.charges[3:]:
            charge.spend()
        for target, elapsed, button in ((second, .002, pico.SDL_BUTTON_LEFT),
                                        (third, .035, pico.SDL_BUTTON_RIGHT)):
            self.click(target.position, button)
            self.assertIs(level.mode.pending_charge, target)
            enemy.x = actor.x
            scene.update(DURATION - .001)
            scene.update(elapsed)
            self.assertEqual(actor.hp, 1)
            self.assertEqual(actor.center, target.position)
            self.assertEqual(actor.teleport_guard_remaining, DURATION)
        enemy.x = actor.x
        scene.update(DURATION + .001)
        self.assertEqual(actor.hp, 0)

    def test_invalid_buffer_does_not_extend_enemy_protection(self):
        scene = self.open_scene()
        actor, level = scene.character, scene.level
        first, second = level.charges[:2]
        first.position = (-160, actor.center[1])
        second.position = (0, actor.center[1])
        self.click(first.position)
        self.click(second.position)
        self.assertIs(level.mode.pending_charge, second)
        second.spend()
        enemy = level.enemy
        enemy.x_limits = (-400, 400)
        enemy.x = actor.x
        enemy.state, enemy.state_remaining = 'idle', 1
        hp = actor.hp
        scene.update(0)
        scene.update(DURATION + .01)
        self.assertEqual(actor.hp, hp - 1)
        self.assertIsNone(level.mode.pending_charge)

    def test_death_discards_skill_charges_and_blocks_casting(self):
        scene = self.open_scene()
        level = scene.level
        self.key(pico.SDLK_r)
        charges = tuple(level.skill_charges)
        self.assertTrue(charges)
        scene.character.hp = 0
        scene.update(0)
        self.assertFalse(level.skill_charges)
        self.assertTrue(all(charge.level is None for charge in charges))
        self.key(pico.SDLK_r, pico.SDL_KEYUP)
        self.key(pico.SDLK_r)
        self.assertFalse(level.skill_charges)
        scene.update(CAST_COOLDOWN)
        self.assertEqual((level.cast_charges, level._cast_cooldown), (2, CAST_COOLDOWN))

    def test_power_room_change_discards_skill_charges_and_keeps_cooldown(self):
        scene = self.open_scene(CharacterScene(power_supply=True))
        level, actor = scene.level, scene.character
        self.key(pico.SDLK_r)
        charges = tuple(level.skill_charges)
        self.assertTrue(charges)
        self.assertEqual(level.layout._visible_room(), level.layout.start_room)
        gate = next(gate for gate in level.layout.exit_views['intake'] if gate.destination == 'rift')
        actor.x, actor.y = gate.edge + gate.side * 16, gate.low
        scene.update(0)
        self.assertEqual(level.layout._visible_room(), 'rift')
        self.assertFalse(level.skill_charges)
        self.assertEqual(level._cast_cooldown, CAST_COOLDOWN)
        self.assertEqual(level.cast_charges, 2)
        self.assertTrue(all(charge.level is None for charge in charges))

    def test_stock_and_recharge_progress_survive_region_round_trip(self):
        power = self.open_scene(CharacterScene(power_supply=True))
        power.level.cast_charge()
        power.update(.125)
        power.level.layout.reached_output = True
        power._service_transfer('S01')
        power.exit()
        region = self.open_scene(self.app.change_scene.call_args.args[0])
        self.assertEqual(region.level.cast_charges, 2)
        self.assertAlmostEqual(region.level._cast_cooldown, CAST_COOLDOWN - .125)
        self.assertFalse(region.level.skill_charges)
        region.level.cast_charge()
        region.update(.25)
        region._use_passage('power-output', interact=False)
        region.exit()
        power = self.open_scene(self.app.change_scene.call_args.args[0])
        self.assertEqual(power.level.cast_charges, 1)
        self.assertAlmostEqual(power.level._cast_cooldown, CAST_COOLDOWN - .375)
        self.assertFalse(power.level.skill_charges)

    def test_environment_replaces_consumed_charge_after_delay_even_after_enemy_defeat(self):
        scene = self.open_scene()
        level = scene.level
        level.enemy.destroy()
        charge = level.charges[2]
        self.click(charge.position)
        scene.update(0)
        scene.update(ENVIRONMENT_RECHARGE - .001)
        self.assertIs(level.charges[2], charge)
        self.assertTrue(charge.spent)
        self.assertEqual(charge.render_items(), ())

        scene.update(.001)
        fresh = level.charges[2]
        self.assertIsNone(charge.level)
        self.assertNotEqual(fresh.position, charge.position)
        self.assertIs(fresh.art, level.charge_art)
        self.assertTrue(fresh.render_items())
        self.assertFalse(fresh.spent)
        self.click(fresh.position)
        self.assertEqual(scene.character.center, fresh.position)
        self.assertTrue(fresh.spent)

    def test_environment_retries_a_blocked_site_without_reusing_spent_object(self):
        scene = self.open_scene()
        actor, level = scene.character, scene.level
        charge = level.charges[2]
        self.click(charge.position)
        self.assertTrue(actor.teleport((-300, GROUND_Y + BODY_HEIGHT / 2)))
        level.enemy.x, level.enemy.state, level.enemy.state_remaining = 146, 'recover', 10
        scene.update(ENVIRONMENT_RECHARGE)
        self.assertIs(level.charges[2], charge)
        self.assertTrue(charge.spent)
        self.assertLess(actor.view_bounds[2], charge.position[0])
        level.enemy.destroy()
        scene.update(.01)
        self.assertIsNot(level.charges[2], charge)
        self.assertFalse(level.charges[2].spent)

    def test_right_click_nearest_ignores_cursor_and_filters_invalid_targets(self):
        scene = self.open_scene()
        actor = scene.character
        x, y = actor.center
        invalid, first, tied, inactive, destroyed = scene.level.charges
        invalid.position = (x, y - 1)
        first.position = (x - 100, y)
        tied.position = (x + 100, y)
        inactive.position = (x + 1000, y)
        destroyed.position = (x, y)
        destroyed.destroy()
        self.assertIs(scene.level.mode.automatic_target, first)
        self.click(tied.position, pico.SDL_BUTTON_RIGHT)
        self.assertEqual(actor.center, first.position)
        self.assertIsNot(scene.level.mode.automatic_target, first)
        self.assertEqual(actor.jump_phase, None)
        self.assertIsNone(actor.buffered_action)
        self.assertEqual(scene.level.mode.teleport_link.end, first.position)

    def test_right_click_without_target_or_valid_output_does_nothing(self):
        scene = self.open_scene()
        actor = scene.character
        before = actor.center, actor.state
        original = [charge.position for charge in scene.level.charges]
        for charge in scene.level.charges:
            charge.position = (1000, 0)
        self.click((0, 0), pico.SDL_BUTTON_RIGHT)
        scene.update(0)
        self.assertEqual((actor.center, actor.state), before)
        self.assertIsNone(actor.buffered_action)
        self.assertIsNone(scene.level.mode.teleport_link)
        for charge, position in zip(scene.level.charges, original):
            charge.position = position
        self.app.output_valid = False
        scene.handle_event(SimpleNamespace(type=pico.SDL_MOUSEBUTTONDOWN,
                                          button=pico.SDL_BUTTON_RIGHT, x=0, y=0))
        self.assertEqual((actor.center, actor.state), before)
        self.assertIsNone(scene.level.mode.pending_charge)

    def test_right_click_shares_last_valid_buffer_and_destination_origin(self):
        scene = self.open_scene()
        scene.level.enemy.destroy()
        actor = scene.character
        first, nearest, last = scene.level.charges[2:5]
        self.click(first.position)
        link = scene.level.mode.teleport_link
        origin = first.position
        nearest.position = (origin[0] + 40, origin[1])
        last.position = (origin[0] + 80, origin[1])
        self.click(last.position)
        actor.x = last.position[0]
        self.click(last.position, pico.SDL_BUTTON_RIGHT)
        self.assertIs(scene.level.mode.pending_charge, nearest)
        self.assertTrue(first.spent)
        self.assertIs(scene.level.mode.teleport_link, link)
        self.click(last.position)
        self.assertIs(scene.level.mode.pending_charge, last)
        self.click((0, 0), pico.SDL_BUTTON_RIGHT)
        scene.update(0)
        scene.update(.1)
        self.assertEqual(actor.center, nearest.position)
        self.assertTrue(nearest.spent)
        self.assertIsNone(scene.level.mode.pending_charge)
        self.assertIsNone(actor.buffered_action)

    def test_spent_charge_stays_excluded_after_landing_and_r_restores_it(self):
        scene = self.open_scene()
        scene.level.enemy.destroy()
        actor = scene.character
        first, second = scene.level.charges[2:4]
        for charge in scene.level.charges:
            charge.position = (1000, 0)
        first.position, second.position = (100, 0), (160, 0)
        self.click(first.position)
        self.click((0, 0), pico.SDL_BUTTON_RIGHT)
        self.assertTrue(first.spent)
        self.assertFalse(first.active)
        self.assertEqual(first.render_items(), ())
        self.assertFalse(second.spent)
        self.assertIs(scene.level.mode.pending_charge, second)
        scene.update(0)
        scene.update(.1)
        self.assertTrue(second.spent)
        self.assertEqual(actor.center, second.position)
        for _ in range(80):
            scene.update(.01)
            if actor.grounded:
                break
        self.assertTrue(actor.grounded)
        before = actor.center
        self.click((0, 0), pico.SDL_BUTTON_RIGHT)
        self.assertEqual(actor.center, before)
        self.assertIsNone(scene.level.mode.teleport_link)
        self.click(first.position)
        self.assertEqual(actor.buffered_action, 'attack')
        self.assertEqual(actor.center, before)

        scene.restart_from_pause()
        self.assertIsNone(first.level)
        self.assertIsNone(second.level)
        fresh = scene.level.charges[2]
        self.assertFalse(fresh.spent)
        self.assertTrue(fresh.render_items())
        self.click(fresh.position)
        self.assertEqual(scene.character.center, fresh.position)
        self.assertTrue(fresh.spent)

    def test_right_click_skips_charge_at_current_position(self):
        scene = self.open_scene()
        actor = scene.character
        x, y = actor.center
        same, next_charge, *other_charges = scene.level.charges
        same.position = (x, y)
        next_charge.position = (x - 100, y)
        for charge in other_charges:
            charge.destroy()
        self.assertTrue(same.can_activate(actor.center))
        self.click(same.position, pico.SDL_BUTTON_RIGHT)
        self.assertFalse(same.spent)
        self.assertTrue(next_charge.spent)
        self.assertEqual(actor.center, next_charge.position)

    def test_right_click_same_position_does_not_create_link(self):
        scene = self.open_scene()
        target = scene.level.charges[2]
        for charge in scene.level.charges:
            if charge is not target:
                charge.destroy()
        scene.character.teleport(target.position)
        velocity = scene.character.velocity_y
        self.click((0, 0), pico.SDL_BUTTON_RIGHT)
        self.assertEqual(scene.character.center, target.position)
        self.assertEqual(scene.character.velocity_y, velocity)
        self.assertFalse(target.spent)
        self.assertIsNone(scene.level.mode.teleport_link)

    def test_selection_priority_overlap_and_inactive_fallback(self):
        scene = self.open_scene()
        scene.level.enemy.destroy()
        actor = scene.character
        target = scene.level.charges[2]
        self.click((target.position[0] + 50, target.position[1]))
        scene.update(0)
        self.assertEqual(actor.state, 'attack')
        self.click((target.position[0] + 44, target.position[1]))
        self.assertEqual(actor.center, target.position)
        self.assertEqual(actor.jump_phase, 'rise')
        scene.update(0)
        scene.update(.1)
        overlap = scene.level.charges[0]
        overlap.position = (target.position[0] + 70, target.position[1])
        scene.update(0)
        scene.update(.1)
        self.click((target.position[0] + 40, target.position[1]))
        self.assertEqual(actor.center, overlap.position)
        scene.update(0)
        scene.update(.1)
        actor.teleport((0, GROUND_Y + 83 / 2))
        scene.update(actor.attack_cooldown_remaining)
        far = scene.level.charges[-1]
        self.assertFalse(far.in_range(actor.center))
        self.click(far.position)
        scene.update(0)
        self.assertEqual(actor.state, 'attack')
        self.assertEqual(actor.x, 0)

    def test_resize_dpi_and_invalid_output_use_current_coordinates(self):
        scene = self.open_scene()
        for viewport, ratio in (((20, 10, 1280, 720), 1), ((0, 0, 1920, 1080), 2),
                                ((0, 0, 1024, 720), 1)):
            scene.restart_from_pause()
            target = scene.level.charges[2]
            self.app.viewport = viewport
            scene.update(0)
            scene.character.teleport((0, GROUND_Y + 83 / 2))
            self.app.event_to_output.side_effect = lambda event: (event.x * ratio, event.y * ratio)
            x, y = scene.transform.point(target.position[0] + 44, target.position[1])
            scene.handle_event(SimpleNamespace(type=pico.SDL_MOUSEBUTTONDOWN,
                                                button=pico.SDL_BUTTON_LEFT, x=x / ratio, y=y / ratio))
            self.assertEqual(scene.character.center, target.position)
        before = scene.character.center
        self.app.output_valid = False
        self.app.event_to_output.side_effect = lambda event: None
        scene.handle_event(SimpleNamespace(type=pico.SDL_MOUSEBUTTONDOWN,
                                          button=pico.SDL_BUTTON_LEFT, x=100, y=100))
        self.assertEqual(scene.character.center, before)

    def test_link_endpoints_same_position_and_rapid_chain_lifetime(self):
        scene = self.open_scene()
        actor = scene.character
        start = actor.center
        first_target, second_target = scene.level.charges[2], scene.level.charges[3]
        self.click(first_target.position)
        first = next(o for o in scene.level.objects if isinstance(o, TeleportLink))
        self.assertEqual((first.start, first.end), (start, first_target.position))
        self.click(second_target.position)
        self.assertEqual(actor.center, first_target.position)
        self.assertIs(scene.level.mode.pending_charge, second_target)
        self.assertEqual(sum(isinstance(o, TeleportLink) for o in scene.level.objects), 1)
        scene.update(.05)
        self.assertNotEqual(actor.center, first.end)
        self.assertEqual(actor.visual_center, first.end)
        with patch('game.character.draw_sprite') as draw:
            actor._draw(scene.transform, 1)
        self.assertIs(draw.call_args.args[0], actor.clips['teleport-front'].frames[0])
        self.assertEqual(draw.call_args.args[2], (first.end[0], first.end[1] - BODY_HEIGHT / 2))
        scene.draw()
        self.assertEqual(first.frame_index, 0)
        scene.update(.099)
        second_start = actor.center
        self.assertIs(scene.level.mode.teleport_link, first)
        scene.update(.001)
        second = [o for o in scene.level.objects if isinstance(o, TeleportLink)][-1]
        self.assertEqual(second.end, second_target.position)
        self.assertGreater(second.start[1], second_start[1])
        self.assertEqual(actor.center, second_target.position)
        self.assertEqual(actor.visual_center, second.end)
        self.assertIsNone(actor.buffered_action)
        self.assertIsNone(scene.level.mode.pending_charge)
        scene.update(0)
        scene.update(.03)
        self.assertIsNone(first.level)
        self.assertIs(second.level, scene.level)
        scene.exit()
        self.assertIsNone(second._frames)

    def test_ground_arrival_uses_unmirrored_front_pose_then_returns_to_idle(self):
        scene = self.open_scene()
        actor = scene.character
        actor.facing = -1
        target = scene.level.charges[2]
        target.position = (120, actor.center[1])
        self.click(target.position)
        self.assertTrue(actor.grounded)
        with patch('game.character.draw_sprite') as draw:
            actor._draw(scene.transform, 1)
            frames = actor.clips['teleport-front'].frames
            self.assertIs(draw.call_args.args[0], frames[0])
            self.assertFalse(draw.call_args.kwargs['flip_x'])
            scene.update(0)
            scene.update(DURATION / 2)
            actor._draw(scene.transform, 1)
            self.assertIs(draw.call_args.args[0], frames[6])
            scene.update(DURATION / 2)
            actor._draw(scene.transform, 1)
            self.assertIs(draw.call_args.args[0], actor.player.frame)

    def test_destination_activation_and_last_valid_buffer(self):
        scene = self.open_scene()
        actor = scene.character
        first, second, last = scene.level.charges[2:5]
        first.position = 140, -50
        self.assertFalse(last.in_range(actor.center))
        self.click(first.position)
        self.assertTrue(last.active)
        self.assertEqual(scene.level.mode.activation_origin, first.position)
        self.click((second.position[0] + 44, second.position[1]))
        self.click((last.position[0] - 44, last.position[1]))
        self.assertEqual(actor.center, first.position)
        scene.update(0)
        # 실제 중심이 범위를 벗어나도 진행 중 활성 기준은 도착점이다.
        actor.y -= 40
        self.assertFalse(last.in_range(actor.center))
        scene.update(.1)
        self.assertEqual(actor.center, last.position)
        self.assertIsNone(scene.level.mode.pending_charge)

    def test_buffered_link_expires_on_time_without_draw(self):
        scene = self.open_scene()
        self.click(scene.level.charges[2].position)
        self.click(scene.level.charges[3].position)
        scene.update(0)
        scene.update(.1)
        second = scene.level.mode.teleport_link
        self.assertIsNotNone(second)
        self.assertEqual(scene.character.teleport_guard_remaining, DURATION)
        scene.update(.099)
        self.assertAlmostEqual(scene.character.teleport_guard_remaining, .001)
        self.assertIs(second.level, scene.level)
        scene.update(.001)
        self.assertIsNone(second.level)
        self.assertAlmostEqual(scene.character.teleport_guard_remaining, 0)
        self.assertIsNone(scene.level.mode.teleport_link)

    def test_buffer_clears_on_focus_invalid_output_or_invalid_destination(self):
        for reason in ('focus', 'output', 'destination', 'blocked', 'destroyed'):
            with self.subTest(reason=reason):
                scene = self.open_scene()
                first, target = scene.level.charges[2:4]
                self.click(first.position)
                self.click(target.position)
                scene.update(0)
                if reason == 'focus':
                    scene.handle_event(SimpleNamespace(type=pico.SDL_WINDOWEVENT,
                                                        event=pico.SDL_WINDOWEVENT_FOCUS_LOST))
                elif reason == 'output':
                    self.app.output_valid = False
                elif reason == 'destination':
                    target.position = (1000, 0)
                elif reason == 'blocked':
                    target.position = (scene.level.enemy.x, GROUND_Y + 83 / 2)
                else:
                    target.destroy()
                scene.update(.1)
                self.assertEqual(scene.character.x, first.position[0])
                self.assertFalse(target.spent)
                self.assertIsNone(scene.level.mode.pending_charge)
                scene.exit()
                self.app.output_valid = True

    def test_real_art_shared_phase_draw_and_cleanup(self):
        scene = self.open_scene()
        charges = scene.level.charges
        art = charges[0].art
        self.assertEqual((len(art.frames), len(art.frames[0])), (33, 72))
        self.assertTrue(all(art is charge.art for charge in charges))
        self.assertIs(art.frame(.7, .5), art.frame(.7, .5))
        self.assertIs(art.frame(.7, 0), art.frames[0][16])
        self.assertIs(art.frame(.7, 1), art.frames[-1][16])
        # 소프트웨어 렌더러의 배경 안개 합성은 별도의 검사가 담당한다.
        with (patch.object(TrainingMap, 'render_items', return_value=()),
              patch.object(pico, 'SDL_UpdateTexture', side_effect=AssertionError('전하 업로드'))):
            for dt in (.08, .06, .1, .2, .6):
                scene.update(dt)
                scene.draw()
        self.assertTrue(any(c.value == 1 for c in charges))
        self.assertTrue(any(c.value == 0 for c in charges))
        images = [row[0].image for row in art.frames]
        scene.exit()
        self.assertTrue(all(c.art is None and c.level is None for c in charges))
        self.assertTrue(all(image.closed for image in images))
        ref = weakref.ref(art)
        del art
        self.assertIsNone(ref())

    def test_baked_stable_frames_preserve_approved_pixels(self):
        from ctypes import string_at

        def rgba(path):
            source = pico.IMG_Load(str(path).encode('utf-8'))
            self.assertTrue(source)
            try:
                converted = pico.SDL_ConvertSurfaceFormat(source, pico.SDL_PIXELFORMAT_RGBA32, 0)
                self.assertTrue(converted)
                try:
                    surface = converted.contents
                    return surface.w, surface.h, b''.join(
                        string_at(surface.pixels + y * surface.pitch, surface.w * 4)
                        for y in range(surface.h))
                finally:
                    pico.SDL_FreeSurface(converted)
            finally:
                pico.SDL_FreeSurface(source)

        meta = json.loads((ASSETS / 'charge.json').read_text(encoding='utf-8'))
        left, top, right, bottom = meta['crop']
        width, height = meta['size']
        for step, name in ((0, 'inactive'), (32, 'active')):
            sw, _, original = rgba(ASSETS.parent / f'{name}.png')
            bw, _, baked = rgba(ASSETS / f'charge-{step:02}.png')
            for index in range(72):
                for row in range(height):
                    src = ((index // 9 * 80 + top + row) * sw + index % 9 * 80 + left) * 4
                    dst = ((index // 9 * height + row) * bw + index % 9 * width) * 4
                    self.assertEqual(baked[dst:dst + width * 4], original[src:src + width * 4])

    def test_initialization_failure_releases_partial_charge_resources(self):
        scene = CharacterScene()
        load = scene.images.load
        loaded = []

        def fail_second(path):
            if Path(path).name == 'charge-01.png':
                raise OSError('전하 PNG 로딩 실패')
            image = load(path)
            loaded.append(image)
            return image

        with patch.object(scene.images, 'load', side_effect=fail_second):
            with self.assertRaisesRegex(OSError, '전하 PNG'):
                scene.enter(self.app)
        self.assertTrue(loaded)
        self.assertTrue(all(image.closed for image in loaded))
        self.assertTrue(scene.images.closed)
        self.assertEqual(scene.level.objects, ())

    def test_link_filter_failure_releases_all_preloaded_images(self):
        scene = CharacterScene()
        load = scene.images.load
        loaded = []

        def record(path):
            image = load(path)
            loaded.append(image)
            return image

        original = pico.SDL_SetTextureScaleMode

        def fail_link(texture, mode):
            if loaded[-1].path.name.startswith('link-'):
                return -1
            return original(texture, mode)

        with (patch.object(scene.images, 'load', side_effect=record),
              patch.object(pico, 'SDL_SetTextureScaleMode', side_effect=fail_link)):
            with self.assertRaises(RuntimeError):
                scene.enter(self.app)
        self.assertTrue(all(image.closed for image in loaded))
        self.assertTrue(scene.images.closed)
        self.assertIsNone(scene.level.link_art)
