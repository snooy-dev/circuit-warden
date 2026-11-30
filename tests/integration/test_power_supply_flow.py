"""전원 구역의 조작 인계와 전하 활성 안내."""

from types import SimpleNamespace

import pico2d.pico2d as pico

from game.character import BODY_HEIGHT
from game.effects import SpriteEffect
from game.scene import DEFAULT_SIZE
from game.story_intro import COMPUTER_END, HANDOFF_AT, STRIKE_AT, PowerOpening
from .test_power_supply_enemies import PowerSupplyFixture


class PowerSupplyFlowTests(PowerSupplyFixture):
    def test_map_toggles_on_tab_press_and_closes_on_focus_loss(self):
        def tab(kind):
            self.scene.handle_event(SimpleNamespace(type=kind, key=pico.SDLK_TAB))

        self.assertFalse(self.scene.map_open)
        tab(pico.SDL_KEYDOWN)
        tab(pico.SDL_KEYUP)
        self.scene.update(.1)
        self.assertTrue(self.scene.map_open)
        tab(pico.SDL_KEYDOWN)
        tab(pico.SDL_KEYUP)
        self.assertFalse(self.scene.map_open)
        tab(pico.SDL_KEYDOWN)
        self.scene.handle_event(SimpleNamespace(type=pico.SDL_WINDOWEVENT,
                                               event=pico.SDL_WINDOWEVENT_FOCUS_LOST))
        self.assertFalse(self.scene.map_open)

    def test_passage_ownership_waits_for_the_visible_exit_edge(self):
        layout = self.level.layout
        for source, gates in layout.exit_views.items():
            for gate in gates:
                with self.subTest(source=source, destination=gate.destination):
                    back = next(g for g in layout.exit_views[gate.destination] if g.destination == source)
                    transverse = gate.low+BODY_HEIGHT/2 if gate.axis == 0 else (gate.low+gate.high)/2
                    for distance in (10, 1, 0):
                        point = [0., 0.]
                        point[gate.axis] = gate.edge-gate.side*distance
                        point[1-gate.axis] = transverse
                        self.assertEqual(layout.room_at(point, source), source)
                    point[gate.axis] = gate.edge+gate.side
                    self.assertEqual(layout.room_at(point, source), gate.destination)
                    point[gate.axis] += back.edge-gate.edge
                    self.assertEqual(layout.room_at(point, gate.destination), gate.destination)

    def test_room_outlines_doors_and_charge_clearance(self):
        layout = self.level.layout
        for source, target, _, map_x, map_y, axis in layout.passages:
            with self.subTest(source=source, target=target):
                dx, dy = (36, 0) if axis == 'v' else (0, 52)
                before = layout._point(map_x-dx, map_y-dy)
                after = layout._point(map_x+dx, map_y+dy)
                self.assertEqual((layout.room_at(before), layout.room_at(after)), (source, target))
        # 코어의 가운데 팔은 플레이 공간이고 바로 위 권선 몸체는 단면이다.
        self.assertEqual(layout.room_at(self.author_point(4750, 1400)), 'core')
        self.assertIsNone(layout.room_at(self.author_point(4750, 1180)))
        self.assertIsNone(layout.room_at(self.author_point(3280, 1880)))
        found = set()
        for site in layout.charge_sites:
            for x,y in site:
                found.add(layout.room_at((x,y)))
                self.assertFalse(any(x+24 > a and x-24 < c and y+41.5 > b and y-41.5 < d
                                     for a,b,c,d in layout.teleport_barriers), (x,y))
        self.assertEqual(found, {'intake', 'rift', 'core', 'ring', 'sump', 'kiln', 'load-test-chamber'})

    def test_former_winding_contact_locations_have_no_interaction(self):
        scene, layout = self.scene, self.level.layout
        actor = scene.character
        former_contacts = ((2000, 1758.5), (5560, 1038.5), (470, 3062.5),
                           (1910, 2446.5), (8380, 1912.5), (8510, 922.5))
        self.assertFalse(any(info['kind'] == 'conduit' for info, _ in layout.stations.values()))
        for induction in (False, True):
            layout.induction = actor.induction_jump = induction
            for x, y in former_contacts:
                with self.subTest(induction=induction, x=x, y=y):
                    center = layout._point(x, y)
                    actor.x, actor.y = center[0], center[1] - BODY_HEIGHT / 2
                    self.assertIsNone(layout.interaction_hint(actor))
                    for event_type in (pico.SDL_KEYDOWN, pico.SDL_KEYUP):
                        scene.handle_event(SimpleNamespace(type=event_type, key=pico.SDLK_w))
                    self.assertEqual(actor.center, center)

    def test_induction_jump_and_optional_capacitor_reset(self):
        actor, layout = self.scene.character, self.level.layout

        def stand_at(station):
            x, y = layout.stations[station][1]
            actor.x, actor.y = x, y - BODY_HEIGHT / 2

        stand_at('pickup')
        layout.interact(actor)
        self.assertTrue(actor.induction_jump)
        self.assertEqual(layout.notice, 'WINDING CORE  /  SPACE IN AIR')
        stand_at('buffer')
        charge = self.level.charges[0]
        charge.position = actor.x + 350, actor.center[1]
        self.assertFalse(charge.in_range(actor.center))
        layout.interact(actor)
        self.assertTrue(charge.in_range(actor.center))
        self.scene.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_TAB))
        self.assertTrue(self.scene.map_open)
        self.scene.restart_from_pause()
        self.assertFalse(self.scene.map_open)
        self.assertFalse(layout.buffer_cell or layout.induction or self.scene.character.induction_jump)

    def test_contacts_warn_then_damage_once_and_grounding_disables_arc(self):
        actor, layout = self.scene.character, self.level.layout
        left, bottom, right, _ = layout.contact_bounds
        actor.x, actor.y = (left + right) / 2, bottom
        layout.contact_elapsed = 1.5
        self.level.update(0)
        self.assertEqual((layout.contact_phase, actor.hp), ('warning', actor.MAX_HP))
        layout.contact_elapsed = 2.1
        actor.teleport_guard_remaining = .1
        self.level.update(0)
        self.assertEqual(actor.hp, actor.MAX_HP)
        actor.teleport_guard_remaining = 0
        self.level.update(0)
        self.assertEqual(actor.hp, actor.MAX_HP - 1)
        spark, = (obj for obj in self.level.objects if isinstance(obj, SpriteEffect))
        self.assertEqual((spark.position, spark.scale), (actor.center, 1.3))
        self.level.update(0)
        self.assertEqual(actor.hp, actor.MAX_HP - 1)
        self.assertEqual([obj for obj in self.level.objects if isinstance(obj, SpriteEffect)], [spark])
        actor.invulnerability_remaining = 0
        layout.power_restored = True
        self.level.update(0)
        self.assertEqual((layout.contact_phase, actor.hp), ('grounded', actor.MAX_HP - 1))

    def test_residual_charge_is_clickable_once_per_recovery_and_cleared_on_exit(self):
        actor, layout = self.scene.character, self.level.layout
        actor.x, actor.y = 1800, -1400
        actor.view_bounds = layout.rooms['sump']
        layout.contact_elapsed = 2.8
        self.level.update(0)
        charge = self.level.residual_charge
        self.assertTrue(charge.can_activate(actor.center))
        layout.contact_elapsed = 4.18
        self.level.cast_charge()
        skill_charges = tuple(self.level.skill_charges)
        self.assertTrue(skill_charges)
        sites = tuple(self.level.charges[:len(layout.charge_sites)])
        self.level.mode._teleport(charge, actor.center)
        self.assertEqual(actor.center, layout.residual_position)
        self.assertTrue(charge.spent)
        self.level.update(.01)
        self.assertIs(self.level.residual_charge, charge)
        self.level.update(.03)
        self.assertIsNone(self.level.residual_charge)
        self.assertNotIn(charge, self.level.charges)
        self.assertIsNotNone(self.level.mode.teleport_link.level)
        self.level.update(.12)
        self.level.mode.after_update()
        self.assertIsNone(self.level.mode.teleport_link)
        self.assertEqual(tuple(self.level.charges), sites + skill_charges)
        layout.contact_elapsed = 2.8
        self.level.update(0)
        self.assertIsNotNone(self.level.residual_charge)
        self.level.mode.pending_charge = self.level.residual_charge
        layout.power_restored = True
        self.level.update(0)
        self.assertIsNone(self.level.residual_charge)
        self.assertIsNone(self.level.mode.pending_charge)
        layout.power_restored = False
        layout.contact_elapsed = 2.8
        self.level.update(0)
        actor.x, actor.y = layout.player_start
        self.level.update(0)
        self.assertIsNone(self.level.residual_charge)
        self.assertEqual(tuple(self.level.charges), sites)

    def test_contacts_clear_the_air_above_both_outside_leads(self):
        actor, layout = self.scene.character, self.level.layout
        left, floor, right, _ = layout.contact_bounds
        layout.contact_elapsed = 2.2
        actor.y = floor + 16
        for x in (left - actor.body.bounds[2] + 4, right - actor.body.bounds[0] - 4):
            actor.x = x
            self.level.update(0)
            self.assertEqual(actor.hp, actor.MAX_HP)
        actor.x = (left + right) / 2
        self.level.update(0)
        self.assertEqual(actor.hp, actor.MAX_HP - 1)

    def cross_to_landing(self, x, feet):
        actor = self.scene.character
        actor.clear_input()
        key = pico.SDLK_d if x > actor.x else pico.SDLK_a
        step = 1 if key == pico.SDLK_d else -1
        actor.control(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_SPACE))
        actor.pressed.add(key)
        for _ in range(130):
            self.level.update(.01)
            if step * (actor.x - x) >= 0:
                actor.pressed.discard(key)
            if actor.grounded and key not in actor.pressed:
                break
        self.assertAlmostEqual(actor.x, x, delta=3)
        self.assertTrue(actor.grounded)
        self.assertAlmostEqual(actor.y, feet)

    def test_wide_contact_bed_has_a_short_landing_between_both_banks(self):
        actor, layout = self.scene.character, self.level.layout
        actor.view_bounds = layout.rooms['sump']
        left, floor, right, _ = layout.contact_bounds
        self.assertEqual((right-left, floor), (320, -1400))
        self.assertIn((1798, -1238, 1842, -1220), layout.raw_terrain)
        for start, end in ((1636, 2004), (2004, 1636)):
            with self.subTest(start=start):
                actor.arrive_at_charge((start, -1260 + BODY_HEIGHT/2))
                layout.contact_elapsed = 1.83
                self.cross_to_landing(1820, -1220)
                self.cross_to_landing(end, -1260)
                self.assertEqual(actor.hp, actor.MAX_HP)

    def test_contact_bed_catches_a_missed_landing_and_allows_return_to_either_bank(self):
        actor, layout = self.scene.character, self.level.layout
        actor.view_bounds = layout.rooms['sump']
        for key, bank in ((pico.SDLK_a, 1636), (pico.SDLK_d, 2004)):
            with self.subTest(bank=bank):
                actor.arrive_at_charge((1820, -1220 + BODY_HEIGHT/2))
                actor.clear_input()
                actor.invulnerability_remaining = 0.
                hp = actor.hp
                layout.contact_elapsed = 1.6
                actor.pressed.add(key)
                for _ in range(44):
                    self.level.update(.01)
                actor.pressed.discard(key)
                for _ in range(150):
                    self.level.update(.01)
                    if actor.grounded and actor.y == -1400 and actor.state == 'idle':
                        break
                self.assertEqual((actor.y, actor.hp), (-1400, hp - 1))
                self.cross_to_landing(bank, -1260)
                self.assertEqual(actor.hp, hp - 1)

    def start_opening(self):
        self.level.reset_combat()
        self.scene.opening = PowerOpening(self.level, DEFAULT_SIZE)
        return self.scene.opening

    def assert_opening_handoff(self, camera):
        scene, level = self.scene, self.level
        self.assertIsNone(scene.opening)
        self.assertIsNone(level.power_entry_effect)
        self.assertEqual(scene.character.spawn_opacity, 1.0)
        self.assertTrue(level.charges)
        self.assertTrue(all(charge.spawn_opacity == 1.0 for charge in level.charges))
        self.assertEqual((scene.camera_center, scene.view_height), camera)
        self.assertEqual((scene.character.x, scene.character.y), level.layout.player_start)
        self.assertTrue(scene.character.grounded)
        self.assertEqual(scene.character.state, 'idle')
        self.assertIs(scene.character.player.clip, scene.character.clips['idle'])

    def test_cutscene_skip_accepts_following_movement_before_update(self):
        scene = self.scene
        camera = scene.camera_center, scene.view_height
        for elapsed in (.4, COMPUTER_END + .3, STRIKE_AT + .15, HANDOFF_AT - .05):
            with self.subTest(elapsed=elapsed):
                opening = self.start_opening()
                scene.update(elapsed)
                self.assertIs(scene.opening, opening)
                transform = opening.canvas.transform(scene.engine.viewport)
                scene.engine.event_to_output.return_value = transform.point(
                    transform.bounds[2] - 80, transform.bounds[3] - 26)
                for kind in (pico.SDL_MOUSEBUTTONDOWN, pico.SDL_MOUSEBUTTONUP):
                    scene.handle_event(SimpleNamespace(type=kind, button=pico.SDL_BUTTON_LEFT))
                self.assert_opening_handoff(camera)
                start = scene.character.x
                scene.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_d))
                scene.update(.1)
                self.assertGreater(scene.character.x, start)
                scene.handle_event(SimpleNamespace(type=pico.SDL_KEYUP, key=pico.SDLK_d))
                scene.character.x, scene.character.y = self.level.layout.player_start
                scene.camera_center, scene.view_height = camera

    def test_cutscene_hands_off_naturally_and_restart_only_plays_short_entry(self):
        scene, level = self.scene, self.level
        camera = scene.camera_center, scene.view_height
        opening = self.start_opening()
        scene.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_d))
        self.assertEqual(scene.character.spawn_opacity, 0.0)
        scene.update(STRIKE_AT - .01)
        self.assertEqual(scene.character.spawn_opacity, 0.0)
        self.assertIs(scene.opening, opening)
        scene.update(HANDOFF_AT - STRIKE_AT)
        self.assertIs(scene.opening, opening)
        scene.update(.02)
        self.assert_opening_handoff(camera)

        scene.restart_from_pause()
        self.assertIsNone(scene.opening)
        self.assertIsNotNone(level.power_entry_effect)
        self.assertEqual(scene.character.spawn_opacity, 0.0)
        duration = sum(level.power_entry_clip.durations)
        self.assertLess(duration, STRIKE_AT)
        for _ in range(int(duration * 60) + 2):
            scene.update(1 / 60)
        self.assert_opening_handoff(camera)

    def test_charge_activation_requires_open_path_and_visible_destination(self):
        scene = self.scene
        actor, layout = scene.character, self.level.layout
        charge = self.level.charges[0]
        actor.x, actor.y = self.author_point(3180, 632)
        actor.view_bounds = layout.rooms['breaker']
        charge.position = self.author_point(3020, 596)
        self.assertTrue(charge.in_range(actor.center))
        self.assertTrue(layout.blocks_teleport(actor, *charge.position))
        charge.update(0)
        self.assertFalse(charge.active)

        actor.x, actor.y = layout.player_start
        charge.position = actor.x + 60, actor.center[1] + 12
        x, y = charge.position
        actor.view_bounds = x - 300, y + 1, x + 300, y + 481
        self.assertTrue(charge.in_range(actor.center))
        self.assertFalse(layout.blocks_teleport(actor, *charge.position))
        self.assertTrue(actor.can_place_center(charge.position))
        charge.update(0)
        self.assertFalse(charge.active)
        left, _, right, top = actor.view_bounds
        actor.view_bounds = left, y - 60, right, top
        charge.update(0)
        self.assertTrue(charge.active)

    def test_charge_above_intake_platform_activates_from_floor(self):
        actor, layout = self.scene.character, self.level.layout
        charge = self.level.charges[0]
        charge.position = layout._point(814, 1638.5)
        actor.view_bounds = layout.rooms['intake']
        for x in (540, 620, 814):
            with self.subTest(x=x):
                actor.x, actor.y = layout._point(x, 1800)
                self.assertTrue(charge.in_range(actor.center))
                self.assertTrue(actor.can_place_center(charge.position))
                charge.update(0)
                self.assertTrue(charge.active)
        self.level.mode._teleport(charge, actor.center)
        self.assertEqual(actor.center, charge.position)
        self.assertTrue(charge.spent)
