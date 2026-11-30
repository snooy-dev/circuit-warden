import unittest

from game.combat_feedback import HURT_FREEZE, KILL_FREEZE, ImpactClock


class ImpactClockTests(unittest.TestCase):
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
