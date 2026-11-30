"""연속 공격의 시간 경계와 보스의 전개·파동 수명을 검증한다."""

import json
from struct import unpack
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from game.character import _load_clip
from game.enemy import ASSETS, CoilSentry, PowerAssembly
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

    def test_lash_release_and_raised_muzzle_hold_their_pose_across_clip_boundaries(self):
        manifest = json.loads((ASSETS / 'field-enemies.json').read_text(encoding='utf-8'))['power_assembly']
        for previous, following in (('lash', 'lash_recover'), ('shot_high_windup', 'shot_high')):
            with self.subTest(previous=previous):
                self.assertEqual(manifest[previous]['file'], manifest[following]['file'])
                self.assertEqual(manifest[previous]['frameIndices'][-1], manifest[following]['frameIndices'][0])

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

    def start_visible_volley(self, kind, phase=1):
        if kind is PowerAssembly:
            _, enemy = self.boss_arena()
            enemy.phase = phase
        else:
            _, enemy = self.make_enemy(kind)
        state = enemy.VOLLEY_STATE
        manifest = json.loads((ASSETS / 'field-enemies.json').read_text(encoding='utf-8'))
        cfg = manifest[enemy.kind]
        sheet = ASSETS / cfg[state]['file']
        with sheet.open('rb') as png:
            png.seek(16)
            width, height = unpack('>II', png.read(8))
        images = Mock(load=Mock(return_value=ImageRef(sheet, SimpleNamespace(w=width, h=height))))
        names = (state, 'shot_high', 'shot_windup', 'shot_high_windup') if kind is PowerAssembly else (state,)
        for name in names:
            enemy.clips[name] = _load_clip(images, cfg[name])
        if kind is PowerAssembly:
            enemy._set_state('shot_windup')
            windup = 'shot_high_windup' if phase == 2 else 'shot_windup'
            self.assertIs(enemy.animation.clip, enemy.clips[windup])
            enemy.update(enemy.state_remaining)
        else:
            field.FieldEnemyBehaviorTests.start_attack(enemy)
        return enemy

    def test_each_fired_round_restarts_body_pose_and_settles_between_shots(self):
        for kind, phase, order in ((CoilSentry, 1, ('charge', 'charge')),
                                   (PowerAssembly, 1, ('shot', 'shot_high')),
                                   (PowerAssembly, 2, ('shot_high', 'shot', 'shot_high'))):
            for chunks in (1, 7):
                with self.subTest(kind=kind, phase=phase, chunks=chunks):
                    enemy = self.start_visible_volley(kind, phase)
                    time = 0.
                    for shot, clip in enumerate(order):
                        frames = enemy.clips[clip].frames
                        self.assertEqual(len(frames), 3)
                        self.assertEqual(len({frame.rect for frame in frames}), 3)
                        for age, frame in zip((.02, .11, .23), frames):
                            target = shot * enemy.SHOT_INTERVAL + age
                            for _ in range(chunks):
                                enemy.update((target - time) / chunks)
                            time = target
                            self.assertEqual(enemy._shots_fired, shot + 1)
                            self.assertIs(enemy.frame, frame)

    def test_cancelled_volley_finishes_last_recoil_without_another_kick(self):
        for kind, phase, fired, clip in ((CoilSentry, 1, 1, 'charge'),
                                        (PowerAssembly, 2, 1, 'shot_high'),
                                        (PowerAssembly, 2, 2, 'shot')):
            with self.subTest(kind=kind, phase=phase, fired=fired):
                enemy = self.start_visible_volley(kind, phase)
                enemy.update((fired - 1) * enemy.SHOT_INTERVAL + .02)
                kick, returning, settle = enemy.clips[clip].frames
                self.assertIs(enemy.frame, kick)
                enemy.last_contact_charge = enemy._charge_id
                for step, frame in ((.09, returning), (.12, settle), (enemy.SHOT_INTERVAL, settle)):
                    enemy.update(step)
                    self.assertEqual(enemy._shots_fired, fired)
                    self.assertEqual(enemy.bolts, [])
                    self.assertIs(enemy.frame, frame)
