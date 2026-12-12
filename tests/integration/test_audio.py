"""실제 판정과 사운드 수명 연결."""
import unittest
from types import SimpleNamespace
from unittest.mock import call, patch

import pico2d.pico2d as pico

from game.audio import Soundtrack, audio
from game.scene import CharacterScene
from tests.integration import test_character_scene
from tests.unit import test_basic_enemy


class ImpactAudioTests(test_basic_enemy.CombatFixture):
    def strike(self):
        self.enemy.state, self.enemy.state_remaining = 'recover', 10
        self.level.handle_event(SimpleNamespace(type=pico.SDL_KEYDOWN, key=pico.SDLK_j))
        self.level.update(.1)

    @patch.object(audio, 'cue')
    def test_hit_only_once_across_substeps(self, cue):
        self.strike()
        self.assertEqual(cue.call_args_list, [call('slash'), call('hit')])

    @patch.object(audio, 'cue')
    def test_whiff_and_invulnerability(self, cue):
        self.enemy.x = 400
        self.strike()
        self.actor.take_hit()
        self.actor.take_hit()
        self.assertEqual(cue.call_args_list, [call('slash'), call('hurt')])


class SceneAudioTests(unittest.TestCase):
    setUp = test_character_scene.CharacterSceneTests.setUp

    @patch.object(audio, 'cue')
    def test_boss_patterns_and_overloaded_volley(self, cue):
        scene = CharacterScene(power_supply=True, boss_test=True)
        scene.enter(self.app)
        self.addCleanup(scene.exit)
        level, boss = scene.level, scene.level.boss
        level.player.invulnerability_remaining = 30
        boss.phase = 2
        boss._introduced = True
        level.player.x = boss.x - 240
        for sequence in (['lash_windup', 'lash'], ['shot_windup', 'shot', 'shot', 'shot'],
                         ['jump_windup', 'leap', 'slam'], ['surge_windup', 'surge']):
            cue.reset_mock()
            boss._set_state('idle')
            level.update(boss.state_remaining + .001)
            self.assertEqual(cue.call_args_list, [call(sequence[0])])
            if boss.state == 'shot_windup':
                # 발사 방향이 고정된 뒤 건너가야 피격으로 연발이 중단되지 않는다.
                level.player.x = boss.x + 240
            for name in sequence[1:]:
                level.update(boss.SHOT_INTERVAL if boss.state == 'shot' else boss.state_remaining + .001)
                self.assertEqual(cue.call_args.args, (name,))
            self.assertEqual(cue.call_args_list, [call(name) for name in sequence])

    @patch.object(audio, 'cue')
    def test_contact_cancels_followup_shot_sound(self, cue):
        scene = CharacterScene(power_supply=True, boss_test=True)
        scene.enter(self.app)
        self.addCleanup(scene.exit)
        level, boss = scene.level, scene.level.boss
        boss._introduced = True
        level.player.x = boss.x - 345
        level.update(boss.TIMINGS['idle'] + boss.TIMINGS['shot_windup'] + .8)
        self.assertEqual(boss.last_contact_charge, boss._charge_id)
        self.assertEqual(cue.call_args_list.count(call('shot')), 1)

    @patch('game.audio.pico')
    def test_boss_pause_death_and_release(self, mixer):
        mixer.audio_on = True
        scene = CharacterScene(power_supply=True, boss_test=True)
        scene.enter(self.app)
        try:
            for _ in range(30):
                scene.update(.02)
            self.assertEqual(audio.track, 'boss')
            self.assertEqual(mixer.Mix_FadeInMusic.call_count, 2)
            scene.handle_escape()
            quiet = mixer.Mix_VolumeMusic.call_args.args[0]
            scene.handle_escape()
            self.assertGreater(mixer.Mix_VolumeMusic.call_args.args[0], quiet)
            scene.character.hp = 0
            scene.update(.01)
            scene.update(.01)
            self.assertIsNone(audio.track)
            self.assertIn('death', audio.chunks)
        finally:
            scene.exit()
        self.assertEqual(mixer.Mix_FreeMusic.call_count, 2)
        self.assertEqual(mixer.Mix_FreeChunk.call_count, mixer.Mix_LoadWAV.call_count)
        self.assertFalse(audio.chunks)

    @patch('game.audio.pico')
    def test_disabled_device(self, mixer):
        mixer.audio_on = False
        sound = Soundtrack()
        sound.start('title')
        sound.cue('jump')
        sound.close()
        self.assertFalse(mixer.method_calls)
