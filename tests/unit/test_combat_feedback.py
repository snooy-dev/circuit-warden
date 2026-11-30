import unittest

from game.combat_feedback import HURT_FREEZE, KILL_FREEZE, ImpactClock, ImpactShake


class ImpactClockTests(unittest.TestCase):
    def test_attack_shake_is_short_and_cannot_replace_stronger_feedback(self):
        shake = ImpactShake()
        shake.trigger(attack=True)
        shake.advance(.02, .02)
        self.assertTrue(any(shake.offset))
        self.assertLess(max(map(abs, shake.offset)), 1.03)
        shake.advance(.08, .08)
        self.assertEqual(shake.offset, (0., 0.))
        for hurt in (False, True):
            shake.trigger(hurt=hurt)
            shake.advance(.02, .02)
            before = shake.extent, shake.duration, shake.elapsed
            shake.trigger(attack=True)
            self.assertEqual((shake.extent, shake.duration, shake.elapsed), before)

    def test_frame_partition_preserves_simulation_time(self):
        for profile in (KILL_FREEZE, HURT_FREEZE):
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
