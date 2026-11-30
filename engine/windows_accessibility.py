"""활성 Windows 게임 창의 Shift를 SDL 대시 입력으로 전달한다."""

import ctypes as ct
from ctypes import wintypes as win
from sys import platform
from warnings import warn

import pico2d.pico2d as pico

WH_KEYBOARD_LL = 13
WM_KEYDOWN, WM_SYSKEYDOWN = 0x0100, 0x0104
WM_KEYUP, WM_SYSKEYUP = 0x0101, 0x0105
SPI_GETSTICKYKEYS = 0x003A
SKF_STICKYKEYSON, SKF_HOTKEYACTIVE = 0x01, 0x04
SHIFT_KEYS = {
    0xA0: (pico.SDLK_LSHIFT, pico.SDL_SCANCODE_LSHIFT, pico.KMOD_LSHIFT),
    0xA1: (pico.SDLK_RSHIFT, pico.SDL_SCANCODE_RSHIFT, pico.KMOD_RSHIFT),
}


class StickyKeys(ct.Structure):
    _fields_ = [('size', win.UINT), ('flags', win.DWORD)]


class WindowsShiftInput:
    def __init__(self):
        self.hook = None
        self.pressed = set()

    def open(self, window):
        if platform != 'win32' or not isinstance(window, ct.POINTER(pico.SDL_Window)):
            return
        info = pico.SDL_SysWMinfo()
        pico.SDL_VERSION(info.version)
        if not pico.SDL_GetWindowWMInfo(window, ct.byref(info)) or info.subsystem != pico.SDL_SYSWM_WINDOWS:
            return
        self.hwnd = info.info.win.window
        self.window_id = pico.SDL_GetWindowID(window)
        self.user = ct.WinDLL('user32', use_last_error=True)
        kernel = ct.WinDLL('kernel32')
        callback_type = ct.WINFUNCTYPE(ct.c_ssize_t, ct.c_int, ct.c_size_t, ct.c_ssize_t)
        self.callback = callback_type(self._handle)
        kernel.GetModuleHandleW.restype = win.HMODULE
        self.user.GetForegroundWindow.restype = win.HWND
        self.user.SetWindowsHookExW.argtypes = (ct.c_int, callback_type, win.HINSTANCE, win.DWORD)
        self.user.SetWindowsHookExW.restype = win.HHOOK
        self.user.CallNextHookEx.argtypes = (win.HHOOK, ct.c_int, ct.c_size_t, ct.c_ssize_t)
        self.user.CallNextHookEx.restype = ct.c_ssize_t
        self.user.UnhookWindowsHookEx.argtypes = (win.HHOOK,)
        self.user.SystemParametersInfoW.argtypes = (win.UINT, win.UINT, ct.c_void_p, win.UINT)
        self.hook = self.user.SetWindowsHookExW(WH_KEYBOARD_LL, self.callback, kernel.GetModuleHandleW(None), 0)
        if not self.hook:
            warn(f'Windows Shift 입력 훅 설치 실패 (오류 {ct.get_last_error()})', RuntimeWarning, stacklevel=2)

    def close(self):
        if self.hook:
            self.user.UnhookWindowsHookEx(self.hook)
            self.hook = None
        self.pressed.clear()

    def _shortcut_active(self):
        keys = StickyKeys(ct.sizeof(StickyKeys), 0)
        return (self.user.SystemParametersInfoW(SPI_GETSTICKYKEYS, keys.size, ct.byref(keys), 0) and
                keys.flags & (SKF_STICKYKEYSON | SKF_HOTKEYACTIVE) == SKF_HOTKEYACTIVE)

    def _handle(self, code, message, data):
        if code == 0 and self.user.GetForegroundWindow() == self.hwnd:
            # KBDLLHOOKSTRUCT의 첫 필드는 가상 키 코드다.
            key = ct.cast(data, ct.POINTER(win.DWORD))[0]
            if key in SHIFT_KEYS and self._send_shift(key, message):
                return 1
        return self.user.CallNextHookEx(None, code, message, data)

    def _send_shift(self, key, message):
        down = message in (WM_KEYDOWN, WM_SYSKEYDOWN)
        if down and key in self.pressed:
            return True
        if down:
            if not self._shortcut_active():
                return False
            self.pressed.add(key)
        elif message in (WM_KEYUP, WM_SYSKEYUP) and key in self.pressed:
            self.pressed.remove(key)
        else:
            return False

        event = pico.SDL_Event()
        event.key.type = pico.SDL_KEYDOWN if down else pico.SDL_KEYUP
        event.key.windowID = self.window_id
        event.key.state = pico.SDL_PRESSED if down else pico.SDL_RELEASED
        event.key.keysym.sym, event.key.keysym.scancode, _ = SHIFT_KEYS[key]
        event.key.keysym.mod = pico.SDL_GetModState() | sum(SHIFT_KEYS[k][2] for k in self.pressed)
        if pico.SDL_PushEvent(ct.byref(event)) == 1:
            return True
        if down:
            self.pressed.remove(key)
        return False
