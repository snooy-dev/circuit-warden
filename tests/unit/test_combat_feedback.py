import unittest

from game.combat_feedback import BOSS_DEATH_FREEZE, HURT_FREEZE, KILL_FREEZE, ImpactClock, ImpactShake


class ImpactClockTests(unittest.TestCase):
    def test_boss_impact_decays_and_small_hit_does_not_restart_it(self):
        shake = ImpactShake()
        shake.trigger(boss_event='slam')
        shake.advance(.04, .04)
        self.assertTrue(any(shake.offset))
        before = shake.elapsed
        shake.trigger(hit=True)
        self.assertEqual(shake.elapsed, before)
        shake.advance(.3, .3)
        self.assertEqual(shake.offset, (0., 0.))
        shake.trigger(boss_event='death')
        shake.advance(.61, .61)
        self.assertEqual(shake.offset, (0., 0.))

    def test_hit_shake_is_short_and_cannot_replace_stronger_feedback(self):
        shake = ImpactShake()
        shake.trigger(hit=True)
        shake.advance(.02, .02)
        self.assertTrue(any(shake.offset))
        self.assertLess(max(map(abs, shake.offset)), 3.07)
        shake.advance(.15, .15)
        self.assertEqual(shake.offset, (0., 0.))
        for hurt in (False, True):
            shake.trigger(hurt=hurt)
            shake.advance(.02, .02)
            before = shake.extent, shake.duration, shake.elapsed
            shake.trigger(hit=True)
            self.assertEqual((shake.extent, shake.duration, shake.elapsed), before)

    def test_frame_partition_preserves_simulation_time(self):
        for profile in (KILL_FREEZE, HURT_FREEZE, BOSS_DEATH_FREEZE):
            whole, split = ImpactClock(), ImpactClock()
            whole.trigger(profile)
            split.trigger(profile)
            self.assertAlmostEqual(whole.advance(.5), sum(split.advance(.005) for _ in range(100)))
            self.assertIsNone(split.profile)

    def test_hold_input_window_and_stronger_hit(self):
        clock = ImpactClock()
        clock.trigger(KILL_FREEZE)
        clock.advance(.04)
        self.assertAlmostEqual(clock.advance(.03), 0)
        clock.trigger(HURT_FREEZE, 2)
        clock.trigger(KILL_FREEZE)
        self.assertEqual(clock.profile, HURT_FREEZE)
        clock.clear()
        self.assertEqual(clock.advance(.02), .02)
