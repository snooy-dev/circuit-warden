import unittest
from types import SimpleNamespace

import pico2d.pico2d as pico

from game.character import ATTACK_COOLDOWN_SECONDS
from game.scene import CharacterScene
from tests.integration import test_character_scene as fixtures


class MouseCombatTests(unittest.TestCase):
    setUp = fixtures.CharacterSceneTests.setUp

    def open_scene(self):
        self.scene = CharacterScene()
        self.scene.enter(self.app)
        self.addCleanup(self.scene.exit)
        for enemy in self.scene.level.enemies:
            enemy.destroy()
        for charge in self.scene.level.charges:
            charge.spend()
        return self.scene.character

    def click(self, point):
        x, y = self.scene.transform.point(*point)
        self.scene.handle_event(SimpleNamespace(type=pico.SDL_MOUSEBUTTONDOWN,
                                                button=pico.SDL_BUTTON_LEFT, x=x, y=y))

    def key(self, key, kind=pico.SDL_KEYDOWN):
        self.scene.handle_event(SimpleNamespace(type=kind, key=key))

    def test_click_opposes_movement_and_buffer_keeps_clicked_direction(self):
        actor = self.open_scene()
        x, y = actor.center
        self.key(pico.SDLK_d)
        self.click((x - 160, y))
        self.scene.update(.03)
        self.assertEqual(actor.attack_facing, -1)
        self.assertGreater(actor.x, x)
        shake = self.scene.level.impact_shake
        self.assertEqual((shake.extent, shake.duration), (.025, .1))
        self.scene.update(ATTACK_COOLDOWN_SECONDS - .08)
        x, y = actor.center
        self.click((x + 130, y))
        self.key(pico.SDLK_d, pico.SDL_KEYUP)
        self.key(pico.SDLK_a)
        self.scene.update(.06)
        self.assertEqual((actor.attack_id, actor.attack_facing), (2, 1))
        self.assertEqual(actor.move_direction, -1)

    def test_air_click_selects_downstrike_but_ground_click_stays_horizontal(self):
        actor = self.open_scene()
        x, y = actor.center
        self.click((x + 5, y - 150))
        self.scene.update(0)
        self.assertEqual(actor.state, 'attack')
        self.scene.update(.5)
        self.key(pico.SDLK_SPACE)
        self.scene.update(.2)
        self.assertFalse(actor.grounded)
        x, y = actor.center
        self.click((x - 5, y - 130))
        self.scene.update(.01)
        self.assertEqual((actor.state, actor.attack_facing), ('downstrike', -1))

    def test_charge_click_precedes_attack_and_keyboard_keeps_its_direction(self):
        actor = self.open_scene()
        charge = self.scene.level.charges[0]
        charge.spent = False
        charge.position = (actor.x + 90, actor.center[1] + 80)
        self.click(charge.position)
        self.assertTrue(charge.spent)
        self.assertEqual(actor.attack_id, 0)
        self.scene.update(.12)
        self.key(pico.SDLK_a)
        self.key(pico.SDLK_j)
        self.scene.update(0)
        self.assertEqual((actor.state, actor.attack_facing), ('attack', -1))
