"""실제 워든의 걷기·기본 점프로 각 방의 모든 출구 사이를 왕복한다."""

import unittest
from itertools import groupby

import pico2d.pico2d as pico

from game.character import BODY_HEIGHT, Character
from game.region_rooms import REGIONS
from game_framework import Collider, GameObject, Level
from tests.unit import test_character


def standing_strips(character, room):
    strips = []
    for y in sorted({rect[3] for rect in room.terrain}):
        positions = []
        for x in range(24, room.size[0] - 23, 3):
            character.x, character.y = x, y
            if character.grounded and character.can_place_center((x, y + BODY_HEIGHT / 2)):
                positions.append(x)
        for _, group in groupby(enumerate(positions), lambda pair: pair[1] // 3 - pair[0]):
            run = [x for _, x in group]
            strips.append((run[0], run[-1], y))
    return strips


def strip_at(strips, x, y):
    return next((i for i, (left, right, height) in enumerate(strips)
                 if abs(y - height) < .01 and left - 3 <= x <= right + 3), None)


def reachable_strips(level, clips, room):
    bounds = (0, 0, *room.size)
    actor = level.spawn(Character(clips))
    actor.world_bounds = actor.view_bounds = bounds
    strips = standing_strips(actor, room)
    actor.destroy()
    edges = [set() for _ in strips]
    for i, (left, right, y) in enumerate(strips):
        for direction, edge, key in ((-1, left, pico.SDLK_a), (1, right, pico.SDLK_d)):
            for setback in (0, 16, 36, 64, 95, 130):
                for jump in ((True,) if setback else (True, False)):
                    actor = level.spawn(Character(clips))
                    actor.world_bounds = actor.view_bounds = bounds
                    actor.x = min(right, max(left, edge - direction * setback))
                    actor.y = y
                    actor.control(test_character.key(key))
                    if jump:
                        actor.control(test_character.key(pico.SDLK_SPACE))
                    for _ in range(44):
                        actor.update(1 / 30)
                        if actor.grounded:
                            landed = strip_at(strips, actor.x, actor.y)
                            if landed is not None and landed != i:
                                edges[i].add(landed)
                                break
                    actor.destroy()
    return strips, edges


class RegionTraversalTests(unittest.TestCase):
    def test_all_exits_allow_walking_return(self):
        fixture = test_character.CharacterTests()
        fixture.setUp()
        for rooms in REGIONS.values():
            for room_id, room in rooms.items():
                with self.subTest(room=room_id):
                    level = Level()
                    level.open()
                    self.addCleanup(level.close)
                    terrain = level.spawn(GameObject())
                    terrain.colliders = tuple(Collider(rect, 'terrain', blocks={'player'}) for rect in room.terrain)
                    strips, edges = reachable_strips(level, fixture.clips, room)
                    ports = {dest: strip_at(strips, *point) for dest, point in room.exits.items()}
                    self.assertNotIn(None, ports.values(), ports)
                    for dest, start in ports.items():
                        visited, pending = {start}, [start]
                        while pending:
                            for landing in edges[pending.pop()] - visited:
                                visited.add(landing)
                                pending.append(landing)
                        self.assertTrue(set(ports.values()) <= visited, (dest, ports, strips, edges))
