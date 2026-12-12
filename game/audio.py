"""한 번에 한 장면이 소유하는 Pico2D 믹서 자원."""
from pathlib import Path

import pico2d.pico2d as pico


ROOT = Path(__file__).resolve().parents[1] / 'assets/audio'
VOLUMES = {
    'jump': 33, 'land': 28, 'dash': 52, 'charge': 44, 'warp': 62,
    'slash': 49, 'hit': 89, 'kill': 91, 'hurt': 71, 'death': 78,
    'alarm': 49, 'victory': 81, 'device': 46, 'menu': 29,
    'lash_windup': 39, 'shot_windup': 32, 'jump_windup': 36, 'surge_windup': 40,
    'lash': 80, 'shot': 72, 'leap': 55, 'slam': 75, 'surge': 77,
}
BOSS_CUES = {'intro': 'alarm', 'overload': 'alarm', 'stagger': 'kill'}


class Soundtrack:
    def __init__(self):
        self.chunks = {}
        self.variants = {'hit': 0, 'slash': 0}
        self.music = self.track = None
        self.enabled = False

    def start(self, track):
        self.enabled = pico.audio_on
        if self.enabled:
            # 동시에 여러 적을 베어도 타격음이 겹쳐 찌그러지지 않게 한 채널을 전용으로 둔다.
            pico.Mix_ReserveChannels(1)
            self.dim(False)
            self.play(track)

    def play(self, track):
        if not self.enabled or self.track == track:
            return
        if self.music:
            pico.Mix_HaltMusic()
            pico.Mix_FreeMusic(self.music)
            self.music = None
        self.track = track
        if track:
            self.music = pico.Mix_LoadMUS(str(ROOT / (track + '.wav')).encode())
            if self.music:
                pico.Mix_FadeInMusic(self.music, -1, 360)

    def dim(self, quiet):
        if self.enabled:
            pico.Mix_VolumeMusic(13 if quiet else 43)

    def cue(self, name):
        if not self.enabled:
            return
        key = name
        if name in self.variants:
            key += str(self.variants[name])
            self.variants[name] = (self.variants[name] + 1) % 3
        if key not in self.chunks:
            chunk = pico.Mix_LoadWAV(str(ROOT / (key + '.wav')).encode())
            if chunk:
                pico.Mix_VolumeChunk(chunk, VOLUMES[name])
            self.chunks[key] = chunk
        if self.chunks[key]:
            channel = 0 if name in ('hit', 'kill', 'victory') else -1
            pico.Mix_PlayChannel(channel, self.chunks[key], 0)

    def close(self):
        if self.enabled:
            self.play(None)
            pico.Mix_HaltChannel(-1)
            for chunk in self.chunks.values():
                if chunk:
                    pico.Mix_FreeChunk(chunk)
            pico.Mix_ReserveChannels(0)
            self.chunks.clear()
            self.enabled = False


audio = Soundtrack()
