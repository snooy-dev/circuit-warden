import ctypes as ct
import unittest
from ctypes import wintypes as win
from unittest.mock import Mock, patch

from engine import windows_accessibility as shift


class WindowsShiftInputTests(unittest.TestCase):
    def setUp(self):
        self.guard = shift.WindowsShiftInput()
        self.guard.user = Mock()
        self.guard.hwnd = 42
        self.guard.window_id = 7
        self.guard.user.GetForegroundWindow.return_value = 42
        self.guard.user.CallNextHookEx.return_value = 9
        self.flags = shift.SKF_HOTKEYACTIVE
        self.guard.user.SystemParametersInfoW.side_effect = self.read_flags

    def read_flags(self, action, size, pointer, options):
        self.assertEqual((action, size, options), (shift.SPI_GETSTICKYKEYS, ct.sizeof(shift.StickyKeys), 0))
        ct.cast(pointer, ct.POINTER(shift.StickyKeys)).contents.flags = self.flags
        return 1

    def call(self, key, message, code=0):
        vk = win.DWORD(key)
        return self.guard._handle(code, message, ct.addressof(vk))

    def test_focused_shift_forwards_once_for_each_edge(self):
        output = []

        def push(pointer):
            event = ct.cast(pointer, ct.POINTER(shift.pico.SDL_Event)).contents.key
            output.append((event.type, event.keysym.sym, event.keysym.scancode, event.keysym.mod, event.windowID))
            return 1

        p = shift.pico
        with patch.object(p, 'SDL_PushEvent', side_effect=push), patch.object(p, 'SDL_GetModState', return_value=0):
            for key, symbol, scancode, mod in (
                    (0xA0, p.SDLK_LSHIFT, p.SDL_SCANCODE_LSHIFT, p.KMOD_LSHIFT),
                    (0xA1, p.SDLK_RSHIFT, p.SDL_SCANCODE_RSHIFT, p.KMOD_RSHIFT)):
                self.assertEqual(self.call(key, shift.WM_KEYDOWN), 1)
                self.assertEqual(self.call(key, shift.WM_KEYDOWN), 1)
                self.assertEqual(self.call(key, shift.WM_KEYUP), 1)
                self.assertEqual(output, [(p.SDL_KEYDOWN, symbol, scancode, mod, 7),
                                          (p.SDL_KEYUP, symbol, scancode, 0, 7)])
                output.clear()

    def test_ignores_unfocused_non_shift_and_accessibility_input(self):
        with patch.object(shift.pico, 'SDL_PushEvent') as push:
            self.assertEqual(self.call(0xA0, shift.WM_KEYDOWN, code=-1), 9)
            self.assertEqual(self.call(0x41, shift.WM_KEYDOWN), 9)
            self.guard.user.GetForegroundWindow.return_value = 43
            self.assertEqual(self.call(0xA0, shift.WM_KEYDOWN), 9)
            self.guard.user.GetForegroundWindow.return_value = 42
            for self.flags in (0, shift.SKF_STICKYKEYSON | shift.SKF_HOTKEYACTIVE):
                self.assertEqual(self.call(0xA0, shift.WM_KEYDOWN), 9)
            push.assert_not_called()

    def test_close_unhooks_and_clears_pressed(self):
        self.guard.hook = 12
        self.guard.pressed.add(0xA0)
        self.guard.close()
        self.guard.close()
        self.guard.user.UnhookWindowsHookEx.assert_called_once_with(12)
        self.assertFalse(self.guard.pressed)
