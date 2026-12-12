"""배포 음원의 파형과 실제 SDL_mixer 재생·정지를 검사한다."""
import time
import wave
from array import array

import pico2d.pico2d as pico

from game.audio import ROOT, VOLUMES, Soundtrack


def main():
    sound = Soundtrack()
    tracks = ('title', 'power', 'relay', 'boss')
    for path in ROOT.glob('*.wav'):
        with wave.open(str(path), 'rb') as source:
            assert (source.getnchannels(), source.getsampwidth(), source.getframerate()) == (1, 2, 22050)
            samples = array('h', source.readframes(source.getnframes()))
        assert 0 < max(map(abs, samples)) < 32767
        if path.stem in tracks:
            print(path.stem, round(len(samples)/22050, 2), abs(samples[-1]-samples[0]))
            assert abs(samples[-1]-samples[0]) < 3000
    assert pico.SDL_InitSubSystem(pico.SDL_INIT_AUDIO) == 0, pico.SDL_GetError()
    try:
        assert pico.Mix_OpenAudio(44100, pico.MIX_DEFAULT_FORMAT, 2, 1024) == 0, pico.SDL_GetError()
        pico.audio_on = True
        print(pico.SDL_GetCurrentAudioDriver())
        for track in tracks:
            sound.start(track)
            time.sleep(.42)
            assert pico.Mix_PlayingMusic()
            if track == 'boss':
                for cue in VOLUMES:
                    for _ in range(3 if cue in sound.variants else 1):
                        sound.cue(cue)
                        assert all(sound.chunks.values()), pico.SDL_GetError()
                        time.sleep(.12)
                pico.Mix_HaltChannel(-1)
                sound.cue('slash')
                sound.cue('hit')
                sound.cue('kill')
                assert pico.Mix_Playing(-1) == 2 and pico.Mix_PlayingMusic()
                sound.dim(True)
                assert pico.Mix_VolumeMusic(-1) == 13
                sound.dim(False)
                assert pico.Mix_VolumeMusic(-1) == 43
                print(len(sound.chunks), 'effects')
            sound.close()
            assert not pico.Mix_PlayingMusic() and not pico.Mix_Playing(-1)
    finally:
        sound.close()
        pico.audio_on = False
        pico.Mix_CloseAudio()
        pico.SDL_QuitSubSystem(pico.SDL_INIT_AUDIO)


if __name__ == '__main__':
    main()
