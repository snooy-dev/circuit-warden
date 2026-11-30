"""실제 Win32 Shift 훅과 SDL 이벤트 전달을 확인한다."""

import ctypes as ct
from ctypes import wintypes as win
from sys import platform
from threading import Thread
from time import monotonic, sleep
from unittest.mock import patch

import pico2d.pico2d as pico

from engine.events import poll_events
from engine.windows_accessibility import SKF_HOTKEYACTIVE, SPI_GETSTICKYKEYS, StickyKeys, WindowsShiftInput


class KeyboardInput(ct.Structure):
    _fields_ = [('vk', win.WORD), ('scan', win.WORD), ('flags', win.DWORD),
                ('time', win.DWORD), ('extra', ct.c_size_t)]


class MouseInput(ct.Structure):
    _fields_ = [('x', win.LONG), ('y', win.LONG), ('data', win.DWORD), ('flags', win.DWORD),
                ('time', win.DWORD), ('extra', ct.c_size_t)]


class InputData(ct.Union):
    _fields_ = [('keyboard', KeyboardInput), ('mouse', MouseInput)]


class Input(ct.Structure):
    _fields_ = [('type', win.DWORD), ('data', InputData)]


def sticky_flags(user):
    keys = StickyKeys(ct.sizeof(StickyKeys), 0)
    assert user.SystemParametersInfoW(SPI_GETSTICKYKEYS, keys.size, ct.byref(keys), 0)
    return keys.flags


def main():
    if platform != 'win32':
        raise SystemExit('Windows 데스크톱에서 실행해야 합니다.')
    pico.open_canvas(640, 480)
    shift = WindowsShiftInput()
    try:
        shift.open(pico.window)
        assert shift.hook, 'Win32 키보드 훅을 설치하지 못했습니다.'
        user = shift.user
        before = sticky_flags(user)
        # 훅이 실패하더라도 실제 고정 키 단축키를 실행하지 않는 환경에서 검사한다.
        if before & SKF_HOTKEYACTIVE:
            raise SystemExit('고정 키 단축키가 현재 꺼져 있는 Windows 환경에서 실행해야 합니다.')
        pico.SDL_SetWindowTitle(pico.window, b'Circuit Warden Shift smoke test')
        pico.SDL_RaiseWindow(pico.window)
        user.SetForegroundWindow.argtypes = (win.HWND,)
        user.SetForegroundWindow(shift.hwnd)
        deadline = monotonic() + 5
        while user.GetForegroundWindow() != shift.hwnd and monotonic() < deadline:
            poll_events()
            sleep(0.01)
        assert user.GetForegroundWindow() == shift.hwnd, '테스트 창에 포커스가 필요합니다.'

        user.SendInput.argtypes = (win.UINT, ct.POINTER(Input), ct.c_int)
        taps = (Input * 2)(Input(1, InputData(keyboard=KeyboardInput(0xA0, 0, 0, 0, 0))),
                           Input(1, InputData(keyboard=KeyboardInput(0xA0, 0, 2, 0, 0))))
        sent, forwarded, events = [], [], []
        send_shift = shift._send_shift

        def send_taps():
            for _ in range(6):
                if user.GetForegroundWindow() != shift.hwnd:
                    return
                sent.append(user.SendInput(len(taps), taps, ct.sizeof(Input)))
                sleep(0.12)

        def track_shift(key, message):
            consumed = send_shift(key, message)
            forwarded.append(consumed)
            return consumed

        with patch.object(shift, '_shortcut_active', return_value=True), patch.object(shift, '_send_shift', track_shift):
            worker = Thread(target=send_taps)
            worker.start()
            deadline = monotonic() + 3
            while monotonic() < deadline and (worker.is_alive() or len(events) < 12):
                events.extend(event.type for event in poll_events() if event.type in (pico.SDL_KEYDOWN, pico.SDL_KEYUP)
                              and event.key == pico.SDLK_LSHIFT)
                sleep(0.01)
            worker.join(1)
        assert sent == [2] * 6, sent
        assert forwarded == [True] * 12, forwarded
        assert events == [pico.SDL_KEYDOWN, pico.SDL_KEYUP] * 6, events
    finally:
        shift.close()
        pico.close_canvas()
    after = sticky_flags(user)
    assert before == after, (before, after)
    print(f'SendInput 6회, Win32 훅 12개, SDL Shift 이벤트 12개, 고정 키 플래그 {before:#x} → {after:#x}')


if __name__ == '__main__':
    main()
