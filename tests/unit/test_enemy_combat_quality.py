"""연속 공격의 시간 경계와 보스의 전개·파동 수명을 검증한다."""

import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from game.character import _load_clip
from game.enemy import ASSETS, CoilSentry, PowerAssembly
from game.enemy_effects import enemy_pose
from game_framework import ImageRef
from tests.unit import test_field_enemy_behaviors as field


class EnemyCombatQualityTests(unittest.TestCase):
    setUp = field.FieldEnemyBehaviorTests.setUp
    make_enemy = field.FieldEnemyBehaviorTests.make_enemy
    add_terrain = staticmethod(field.FieldEnemyBehaviorTests.add_terrain)

    def boss_arena(self):
        level, boss = self.make_enemy(PowerAssembly)
        level.layout.rooms['room'] = (-1000, -200, 1000, 600)
        level.layout.boss_gate = (990, 0, 1000, 500)
        level.player.x = -240
        return level, boss

    def test_recovery_clip_matches_the_attack_that_just_ended(self):
        _, boss = self.boss_arena()
        for state, expected in (('lash', 'lash_recover'), ('shot', 'shot_recover'), ('slam', 'recover')):
            with self.subTest(state=state):
                boss._set_state(state)
                boss.update(boss.TIMINGS[state])
                self.assertEqual((boss.state, boss.state_remaining), ('recover', boss.TIMINGS['recover']))
                self.assertIs(boss.animation.clip, boss.clips[expected])

    def test_retreat_cannot_skip_pending_overload_warning(self):
        level, boss = self.boss_arena()
        boss.update(boss.TIMINGS['idle'] + boss.TIMINGS['intro'])
        boss.hp = 11
        level.layout.visible = 'other'
        boss.update(.1)
        self.assertEqual(boss.phase, 1)
        level.layout.visible = boss.room
        boss.update(boss.state_remaining)
        self.assertEqual((boss.state, boss.phase, boss.extra_attacks), ('overload', 2, []))

    def test_airborne_death_falls_from_hit_position_before_floor_effects(self):
        from game.impact_effects import AssemblyCollapse
        _, boss = self.boss_arena()
        boss.y = boss.floor + 190
        corpse = AssemblyCollapse(boss, {})
        self.assertEqual(corpse.position, boss.collision_position)
        corpse.update(.20)
        self.assertGreater(corpse.position[1], boss.floor)
        self.assertLess(corpse.position[1], boss.y)
        corpse.update(.25)
        self.assertEqual(corpse.position[1], boss.floor)

    def test_close_and_distant_openers_teach_all_four_without_repeats(self):
        for distance, first in ((200, 'lash_windup'), (450, 'shot_windup')):
            with self.subTest(distance=distance):
                level, boss = self.boss_arena()
                level.player.x = distance
                boss.update(boss.TIMINGS['idle'])
                self.assertEqual((boss.state, boss.state_elapsed), ('intro', 0.))
                attacks = []
                for _ in range(32):
                    boss.update(boss.state_remaining)
                    if boss.state.endswith('_windup'):
                        attacks.append(boss.state)
                    if len(attacks) == 5:
                        break
                self.assertEqual(attacks[0], first)
                self.assertEqual(set(attacks[:4]), {'lash_windup', 'shot_windup', 'jump_windup', 'surge_windup'})
                self.assertTrue(all(a != b for a, b in zip(attacks, attacks[1:])))

    def test_threshold_waits_for_locked_attack_and_opens_once(self):
        _, boss = self.boss_arena()
        boss.hp = boss.MAX_HP // 2 + 1
        boss.update(boss.TIMINGS['idle'] + boss.TIMINGS['intro'])
        boss.take_hit()
        self.assertEqual((boss.phase, boss.state), (1, 'lash_windup'))
        boss.update(boss.state_remaining + boss.TIMINGS['lash'])
        self.assertEqual(boss.state, 'recover')
        boss.update(boss.state_remaining)
        self.assertEqual((boss.phase, boss.state, boss.state_elapsed), (2, 'overload', 0.))
        self.assertEqual(boss.fx_events, [('overload', boss.x, boss.floor)])
        boss.take_hit()
        boss.update(.8)
        self.assertEqual((boss.state, boss.extra_attacks), ('overload', []))
        boss.update(12.)
        self.assertNotIn('overload', [state for state, _, _ in boss.fx_events])

    def test_overloaded_volley_uses_locked_height_order_and_exact_launch_offsets(self):
        _, boss = self.boss_arena()
        boss._charge_id = 3
        boss.phase, boss.facing = 2, 1
        boss._set_state('shot')
        boss.update(1.06)
        self.assertEqual([y for x, y in boss.bolts], [152, 88, 152])
        self.assertEqual([path[0][0] for box, path in boss.extra_attacks], [0., .52, 1.04])
        self.assertEqual({path[3] for box, path in boss.extra_attacks}, {3})
        boss.last_contact_charge = 3
        boss.update(.02)
        self.assertEqual((boss.bolts, boss.extra_attacks), ([], []))

    def test_waves_move_outward_and_sweep_thin_obstacle_before_stagger(self):
        level, boss = self.boss_arena()
        boss._charge_id = 4
        wall = (215, 0, 216, 70)
        self.add_terrain(level, wall)
        boss._set_state('surge')
        boss.update(.5)
        self.assertEqual(boss.waves, [(-277., 0, -1)])
        paths = [path for box, path in boss.extra_attacks if box is boss.wave_box]
        self.assertEqual(len(paths), 2)
        right = paths[1]
        self.assertAlmostEqual(right[1][0] + right[2][0] + boss.wave_box.bounds[2], wall[0])
        boss.update(boss.state_remaining)
        self.assertEqual((boss.state, boss.waves), ('stagger', []))
        boss.update(.9)
        self.assertEqual((boss.state, boss.extra_attacks), ('stagger', []))

    def test_active_hazards_end_on_retreat_or_death(self):
        for state in ('shot', 'surge'):
            for reason in ('retreat', 'death'):
                with self.subTest(state=state, reason=reason):
                    level, boss = self.boss_arena()
                    boss.hp = 1
                    boss._set_state(state)
                    boss.update(.1)
                    self.assertTrue(boss.extra_attacks)
                    if reason == 'death':
                        boss.take_hit()
                    else:
                        level.layout.visible = 'other'
                        boss.update(.5)
                        self.assertEqual((boss.state, boss.phase, boss.hp), ('idle', 1, 1))
                    self.assertEqual((boss.bolts, boss.waves, boss.extra_attacks), ([], [], []))

    def test_coil_emits_two_from_same_muzzle_with_one_damage_id(self):
        _, enemy = self.make_enemy(CoilSentry)
        field.FieldEnemyBehaviorTests.start_attack(enemy)
        enemy.update(.42)
        self.assertEqual(len(enemy.bolts), 2)
        self.assertAlmostEqual(enemy.bolts[0][0], .42 * enemy.BOLT_SPEED)
        self.assertAlmostEqual(enemy.bolts[1][0], .10 * enemy.BOLT_SPEED)
        self.assertEqual({path[3] for _, path in enemy.extra_attacks}, {enemy._charge_id})

    def start_visible_volley(self, kind):
        if kind is PowerAssembly:
            _, enemy = self.boss_arena()
            enemy.phase = 2
        else:
            _, enemy = self.make_enemy(kind)
        state = enemy.VOLLEY_STATE
        manifest = json.loads((ASSETS / 'field-enemies.json').read_text(encoding='utf-8'))
        cfg = manifest[enemy.kind][state]
        width, height = cfg['frameSize']
        image = ImageRef(ASSETS / cfg['file'], SimpleNamespace(w=width * cfg['columns'], h=height))
        enemy.clips[state] = _load_clip(Mock(load=Mock(return_value=image)), cfg)
        if kind is PowerAssembly:
            enemy._set_state(state)
        else:
            field.FieldEnemyBehaviorTests.start_attack(enemy)
        return enemy

    def test_each_fired_round_restarts_body_pose_and_settles_between_shots(self):
        for kind, frames in ((CoilSentry, (2, 3, 0)), (PowerAssembly, (7, 6, 0))):
            for chunks in (1, 7):
                with self.subTest(kind=kind, chunks=chunks):
                    enemy = self.start_visible_volley(kind)
                    time = 0.
                    for shot in range(enemy.shot_count):
                        for age, frame in zip((.02, .11, .23), frames):
                            target = shot * enemy.SHOT_INTERVAL + age
                            for _ in range(chunks):
                                enemy.update((target - time) / chunks)
                            time = target
                            x, _, width, _ = enemy.frame.rect
                            self.assertEqual((enemy._shots_fired, x // width), (shot + 1, frame))
                            lean = enemy_pose(enemy, enemy.kind)[-1]
                            if age == .23:
                                self.assertAlmostEqual(lean, 0.)
                            else:
                                self.assertGreater(abs(lean), 0.)

    def test_cancelled_volley_finishes_last_recoil_without_another_kick(self):
        for kind in (CoilSentry, PowerAssembly):
            with self.subTest(kind=kind):
                enemy = self.start_visible_volley(kind)
                enemy.update(.02)
                enemy.last_contact_charge = enemy._charge_id
                for step in (.21, enemy.SHOT_INTERVAL - .21, .02):
                    enemy.update(step)
                    self.assertEqual(enemy._shots_fired, 1)
                    self.assertEqual(enemy.bolts, [])
                    self.assertEqual(enemy.frame.rect[0], 0)
                    self.assertAlmostEqual(enemy_pose(enemy, enemy.kind)[-1], 0.)
