"""실제 자산을 사용해 방·장면 왕복의 적 체력과 공격 정리를 확인한다."""
import unittest

from game.enemy import CoilSentry, DiodeHopper
from game.region_scene import RegionScene
from game.scene import CharacterScene
from game.service_passage import ServiceRun
from tests.integration import test_character_scene


class RegionEncounterTests(unittest.TestCase):
    def setUp(self):
        fixture = test_character_scene.CharacterSceneTests()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        self.app = fixture.app

    def open(self, **kwargs):
        scene = RegionScene('storage', **kwargs)
        scene.enter(self.app)
        self.addCleanup(scene.exit)
        return scene

    def test_dead_and_wounded_enemies_survive_room_round_trip_and_reset(self):
        scene = self.open()
        level = scene.level
        level.enter_room('S02')
        self.assertGreaterEqual(len(level.enemies), 2)
        dead, wounded = level.enemies[:2]
        for _ in range(dead.MAX_HP):
            dead.take_hit()
        wounded.take_hit()
        expected = tuple(enemy.hp for enemy in level.enemies)
        level.enter_room('S03', 'S02')
        self.assertIsNone(wounded.level)
        level.enter_room('S02', 'S03')
        self.assertEqual(tuple(enemy.hp for enemy in level.enemies), expected)
        self.assertIsNone(level.enemies[0].level)
        scene.restart_from_pause()
        self.assertEqual(scene.service_run.region_enemy_hp, {})
        level.enter_room('S02')
        self.assertTrue(all(enemy.hp == enemy.MAX_HP for enemy in level.enemies))

    def test_standby_restart_clears_saved_enemy_health(self):
        run = ServiceRun(standby_enemy_hp=(0, 1, 0, 1))
        scene = CharacterScene(run=run, entry='power-intake')
        scene.enter(self.app)
        self.addCleanup(scene.exit)
        self.assertEqual(scene.level.enemies[0].hp, 0)
        scene.restart_from_pause()
        self.assertEqual(run.standby_enemy_hp, ())
        self.assertTrue(all(enemy.hp == enemy.MAX_HP for enemy in scene.level.enemies))

    def test_scene_return_restores_encounters_without_overwriting_entry_room(self):
        scene = self.open()
        level = scene.level
        level.enter_room('S02')
        level.enemies[0].take_hit()
        level.save_enemies()
        run = ServiceRun(region_enemy_hp=dict(level.enemy_health), hp=5)
        second = self.open(run=run)
        second.level.enter_room('S02')
        self.assertEqual(second.level.enemies[0].hp, level.enemies[0].hp)

    def test_new_enemies_load_and_attack_in_actual_region_geometry(self):
        scene = self.open()
        seen = set()
        for room in ('S02', 'S03', 'S04', 'S06', 'S07'):
            scene.level.enter_room(room)
            for enemy in tuple(scene.level.enemies):
                if not isinstance(enemy, (CoilSentry, DiodeHopper)):
                    continue
                seen.add(type(enemy))
                scene.character.x, scene.character.y = enemy.x+100, enemy.y
                for _ in range(110):
                    enemy.update(1/60)
                enemy._draw(scene.transform, 1)
        self.assertEqual(seen, {CoilSentry, DiodeHopper})


if __name__ == '__main__':
    unittest.main()
