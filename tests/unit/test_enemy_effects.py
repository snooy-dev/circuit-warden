from hashlib import sha256
import json
from math import cos, radians, sin
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from game.enemy_effects import ASSETS, _Clip, draw_enemy_death, draw_enemy_effects, enemy_pose


class EnemyEffectTests(unittest.TestCase):
    def setUp(self):
        metadata = json.loads((ASSETS / 'animations.json').read_text(encoding='utf-8'))
        self.clips = {name: _Clip(tuple(f'{name}:{i}' for i in range(data['count'])),
                                  tuple(value * data['scale'] for value in data['frameSize']))
                      for name, data in metadata.items()}
        self.stage = object()

    def test_attack_warnings_follow_locked_target_and_facing(self):
        boss = SimpleNamespace(state='leap', state_elapsed=.35, TIMINGS={'leap': .7},
                               collision_position=(110, 220), floor=75, landing=400, facing=-1)
        with patch('game.enemy_effects.draw_sprite') as draw:
            draw_enemy_effects(boss, self.clips, self.stage, 1., 'back', 'power_assembly')
        self.assertEqual(draw.call_args.args[:3], ('boss-landing-target:8', self.stage, (400, 75)))
        self.assertFalse(draw.call_args.kwargs['flip_x'])

        boss.state, boss.TIMINGS = 'lash_windup', {'lash_windup': .7}
        with patch('game.enemy_effects.draw_sprite') as draw:
            draw_enemy_effects(boss, self.clips, self.stage, 1., 'back', 'power_assembly')
        self.assertEqual(draw.call_args.args[:3], ('boss-cable-guide:6', self.stage, (110, 220)))
        self.assertTrue(draw.call_args.kwargs['flip_x'])

    def test_volley_and_waves_use_real_hazard_positions(self):
        boss = SimpleNamespace(state='shot', state_elapsed=.32, TIMINGS={'shot': 1.48, 'surge': 1.35},
                               collision_position=(100, 150), facing=1, phase=1, shot_count=2,
                               SHOT_INTERVAL=.32, _muzzle=lambda i: (240, 238 if i == 0 else 302),
                               bolts=[(381, 238), (240, 302)], _charge_id=7, last_contact_charge=None,
                               waves=[(0, 150, -1), (240, 150, 1)])
        with patch('game.enemy_effects.draw_sprite') as draw:
            draw_enemy_effects(boss, self.clips, self.stage, 1., 'front', 'power_assembly')
        self.assertEqual([args.args[2] for args in draw.call_args_list], [(240, 302), (381, 238), (240, 302)])
        self.assertEqual(draw.call_args_list[0].args[0], 'boss-shot-flash:0')

        boss.state = 'surge'
        with patch('game.enemy_effects.draw_sprite') as draw:
            draw_enemy_effects(boss, self.clips, self.stage, 1., 'front', 'power_assembly')
        waves = draw.call_args_list[-2:]
        self.assertEqual([args.args[2] for args in waves], [(0, 150), (240, 150)])
        self.assertEqual([args.kwargs['flip_x'] for args in waves], [True, False])

        boss.state, boss.last_contact_charge = 'shot', 7
        with patch('game.enemy_effects.draw_sprite') as draw:
            draw_enemy_effects(boss, self.clips, self.stage, 1., 'front', 'power_assembly')
        draw.assert_not_called()

    def test_diodes_keep_takeoff_and_do_not_replay_early_landing_on_recover(self):
        diode = SimpleNamespace(state='charge', state_elapsed=.18, TIMINGS={'charge': .64, 'recover': .72},
                                collision_position=(56, 30), facing=1, takeoff=(25, 12),
                                _landed=True, _jump_time=.16)
        with patch('game.enemy_effects.draw_sprite') as draw:
            draw_enemy_effects(diode, self.clips, self.stage, 1., 'back', 'diode_hopper')
        self.assertEqual([args.args[2] for args in draw.call_args_list], [(25, 12), (56, 30)])

        diode.state, diode.state_elapsed = 'recover', 0
        with patch('game.enemy_effects.draw_sprite') as draw:
            draw_enemy_effects(diode, self.clips, self.stage, 1., 'back', 'diode_hopper')
        draw.assert_not_called()

    def test_pose_adjusts_rotation_around_feet(self):
        frame = SimpleNamespace(rect=(0, 0, 44, 32), pivot=(.5, 29 / 32))
        diode = SimpleNamespace(state='windup', state_elapsed=.5, TIMINGS={'windup': .52},
                                facing=-1, DRAW_SCALE=3, frame=frame)
        x, y, sx, sy, angle = enemy_pose(diode, 'diode_hopper')
        self.assertGreater(sx, 1.)
        self.assertLess(sy, 1.)
        self.assertLess(abs(x), 8)
        self.assertLess(abs(y), 8)
        center_to_feet = (.5 - frame.pivot[1]) * frame.rect[3] * diode.DRAW_SCALE * sy
        self.assertAlmostEqual(x + center_to_feet * sin(radians(angle)), 0.)
        self.assertAlmostEqual(y + center_to_feet * cos(radians(angle)), center_to_feet)

    def test_boss_death_effects_use_falling_body_and_ground_at_distinct_times(self):
        collapse = SimpleNamespace(elapsed=.20, position=(60, 220), floor=140, facing=-1)
        with patch('game.enemy_effects.draw_sprite') as draw:
            draw_enemy_death(collapse, self.clips, self.stage, 1., 'front')
        self.assertEqual([args.args[2] for args in draw.call_args_list], [(60, 220), (156, 308)])
        collapse.elapsed = .58
        with patch('game.enemy_effects.draw_sprite') as draw:
            draw_enemy_death(collapse, self.clips, self.stage, 1., 'back')
        self.assertEqual(draw.call_args.args[2], (60, 140))

    def test_provenance_matches_all_baked_assets(self):
        data = json.loads((ASSETS / 'provenance.json').read_text(encoding='utf-8'))
        expected = {'animations.json', *(f'{name}.png' for name in self.clips)}
        self.assertEqual(set(data['sha256']), expected)
        for name, checksum in data['sha256'].items():
            self.assertEqual(sha256((ASSETS / name).read_bytes()).hexdigest(), checksum, name)
