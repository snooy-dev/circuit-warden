import unittest

from game.gameplay_hud import HudEffects


class HudEffectsTests(unittest.TestCase):
    def test_changes_trigger_once_and_expire_without_relighting_empty_hp(self):
        fx = HudEffects()
        fx.observe(5, 3)
        self.assertFalse(fx.hurt)
        self.assertEqual(fx.battery_flash, 0)
        fx.observe(3, 1)
        self.assertEqual(set(fx.hurt), {3, 4})
        self.assertEqual(fx.changed_slots, (0, 1))
        fx.advance(.1, 3, 1)
        remaining = fx.battery_flash
        fx.observe(3, 1)
        self.assertEqual(fx.battery_flash, remaining)
        fx.advance(.4, 3, 1)
        self.assertFalse(fx.hurt)
        self.assertEqual(fx.battery_flash, 0)
        fx.observe(3, 2)
        self.assertEqual(fx.changed_slots, (1,))
        self.assertGreater(fx.battery_flash, 0)


if __name__ == '__main__':
    unittest.main()
