"""전원 구역의 조작 인계와 전하 활성 안내."""

from types import SimpleNamespace

import pico2d.pico2d as pico

from game.character import BODY_HEIGHT
from game.effects import SpriteEffect
from game.scene import DEFAULT_SIZE
from game.story_intro import PowerOpening
from .test_power_supply_enemies import PowerSupplyFixture


class PowerSupplyFlowTests(PowerSupplyFixture):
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

    def test_winding_contacts_and_optional_capacitor_reset(self):
        actor, layout = self.scene.character, self.level.layout

        def stand_at(station):
            x, y = layout.stations[station][1]
            actor.x, actor.y = x, y - BODY_HEIGHT / 2

        stand_at('intake-tap')
        initial = actor.center
        layout.interact(actor)
        self.assertEqual(actor.center, initial)
        stand_at('pickup')
        layout.interact(actor)
        self.assertTrue(actor.induction_jump)
        for key, (station, _) in layout.stations.items():
            if station['kind'] == 'conduit':
                with self.subTest(key=key):
                    stand_at(key)
                    layout.interact(actor)
                    self.assertEqual(actor.center, layout.stations[station['to']][1])
        stand_at('buffer')
        charge = self.level.charges[0]
        charge.position = actor.x + 350, actor.center[1]
        self.assertFalse(charge.in_range(actor.center))
        layout.interact(actor)
        self.assertTrue(charge.in_range(actor.center))
        self.scene.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_TAB))
        self.assertTrue(self.scene.map_open)
        self.scene.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_r))
        self.assertFalse(self.scene.map_open)
        self.assertFalse(layout.buffer_cell or layout.induction or self.scene.character.induction_jump)

    def test_busbar_damage_uses_player_spark_once(self):
        actor, layout = self.scene.character, self.level.layout
        left, bottom, right, _ = layout.busbar
        actor.x, actor.y = (left + right) / 2, bottom
        self.level.update(0)
        self.assertEqual(actor.hp, actor.MAX_HP - 1)
        spark, = (obj for obj in self.level.objects if isinstance(obj, SpriteEffect))
        self.assertEqual((spark.position, spark.scale), (actor.center, 1.3))
        self.level.update(0)
        self.assertEqual(actor.hp, actor.MAX_HP - 1)
        self.assertEqual([obj for obj in self.level.objects if isinstance(obj, SpriteEffect)], [spark])

    def test_cutscene_skip_accepts_following_movement_before_update(self):
        for shortcut in ('escape', 'click'):
            with self.subTest(shortcut=shortcut):
                scene = self.scene
                self.level.reset_combat()
                scene.opening = PowerOpening(self.level, DEFAULT_SIZE)
                if shortcut == 'escape':
                    self.assertTrue(scene.handle_escape())
                else:
                    transform = scene.opening.canvas.transform(scene.engine.viewport)
                    scene.engine.event_to_output.return_value = transform.point(
                        transform.bounds[2] - 80, transform.bounds[3] - 26)
                    for kind in (pico.SDL_MOUSEBUTTONDOWN, pico.SDL_MOUSEBUTTONUP):
                        scene.handle_event(SimpleNamespace(type=kind, button=pico.SDL_BUTTON_LEFT))
                self.assertIsNone(scene.opening)
                start = scene.character.x
                scene.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_d))
                scene.update(.1)
                self.assertGreater(scene.character.x, start)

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
