"""회로 사운드 원본 악보와 합성기. 표준 라이브러리만 사용한다."""
import math
import random
import wave
from array import array
from functools import cache
from pathlib import Path

RATE = 22050
OUT = Path(__file__).resolve().parents[1] / 'assets/audio'
rng = random.Random(47)


def save(name, samples):
    peak = max(map(abs, samples))
    data = array('h', (round(29000 * x / peak) for x in samples))
    with wave.open(str(OUT / (name + '.wav')), 'wb') as f:
        f.setparams((1, 2, RATE, 0, 'NONE', ''))
        f.writeframes(data.tobytes())


@cache
def voice(hz, end, length, attack, decay, grit, noise):
    result = array('f')
    phase = low = 0.
    for i in range(round(length * RATE)):
        t = i / RATE
        u = t / length
        env = min(1, t / attack, (length-t) / .012) * math.exp(-decay*u)
        phase += math.tau / RATE * (end + (hz-end)*(1-u)**4)
        tone = math.sin(phase + grit * (1-u)**3 * math.sin(2.01*phase))
        low += min(.95, .02 + hz/5000) * (rng.uniform(-1, 1)-low)
        result.append(env * ((1-noise)*tone + noise*low*2))
    return result


def mix(dst, time, gain, *args):
    start = round(time * RATE)
    for i, sample in enumerate(voice(*args), start):
        dst[i % len(dst)] += gain * sample


def freq(note):
    return 440 * 2**((note-69)/12)


def score(name, bpm, roots, motif):
    beat = 60 / bpm
    boss = name == 'boss'
    quiet = name == 'title'
    song = array('f', [0]) * round(64*beat*RATE)
    for bar in range(16):
        root = roots[bar % len(roots)]
        minor = root % 12 in (4, 9, 11)
        chord = (root+12, root+19, root+24+(3 if minor else 4), root+26+12)
        start = bar*4*beat
        for note in chord:
            f = freq(note)
            for detune in (.997, 1.003):
                mix(song, start, .074, f*detune, f*detune, beat*5, beat*1.4, 1.5, .42, 0)
        for step in range(16):
            at = start + step*beat/4
            if step in ((0, 10) if quiet else (0, 3, 6, 8, 10, 12, 15) if boss else (0, 6, 10, 14)):
                f = freq(root + (12 if step in (3, 10) else 0))
                mix(song, at, .39, f*1.03, f, beat*(2.3 if quiet else .84), .007, 2.4, 1.2, 0)
            if not quiet:
                if step in ((0, 3, 6, 8, 11, 14) if boss else (0, 6, 10)) and (bar != 7 or step < 8):
                    mix(song, at, .72, 164, 48, .19, .001, 4, .2, .04)
                if step in (4, 12) or bar % 8 == 7 and step in (13, 15):
                    mix(song, at, .28, 256, 153, .16, .001, 5, .9, .33)
                    mix(song, at+.009, .21, 2800, 0, .18, .001, 6, 0, 1)
                if step % 2 == 0 or boss and bar % 2:
                    mix(song, at, .065 if step % 4 == 2 else .032, 4700, 0, .13 if step == 14 else .055, .001, 6, 0, 1)
            if step in ((2, 10) if quiet else (2, 5, 8, 11, 14)):
                f = freq(chord[(step+bar//4) % 4]+12)
                mix(song, at, .086, f, f, .29, .003, 5, .85, 0)
            if step % 2 or bar % 8 in (3, 7):
                continue
            note = motif[step//2]
            if note and (bar % 2 == 0 or step < 5):
                f = freq(note + (7 if bar % 2 else 0) + (12 if bar in (10, 14) else 0))
                for delay, gain in ((0, .18), (.75, .064), (1.5, .028)):
                    mix(song, at+delay*beat, gain, f*1.006, f, beat*1.55, .012, 3.9, 1.2 if boss else .5, 0)
    save(name, song)


def effect(name, *layers):
    # 각 층은 시작 시간, 크기, 시작·끝 주파수, 길이, 어택, 감쇠, FM 깊이, 잡음 비율이다.
    dst = array('f', [0]) * math.ceil(RATE * max(x[0]+x[4] for x in layers))
    for layer in layers:
        mix(dst, *layer)
    save(name, dst)


def warp():
    # 전원 험과 배음이 모이다 끊기고, 연결 반대편에서 접점이 두 번 튄다.
    dst = array('f', [0]) * round(.44 * RATE)
    for i in range(round(.078 * RATE)):
        t = i / RATE
        phase = math.tau * 60 * t
        env = min(1, t/.012, (.078-t)/.009)
        hum = math.sin(phase) + .6*math.sin(2*phase) + .18*math.sin(4*phase)
        dst[i] = (.13 + 3*t) * env * hum
    arc = voice(1150, 0, .135, .001, 4, 0, 1)
    for start, gain in ((.096, .42), (.108, .21)):
        for i in range(round(.018 * RATE)):
            dst[round(start*RATE)+i] += gain * arc[i] * math.exp(-i/(RATE*.004))
    mix(dst, .097, .86, 137, 56, .29, .004, 4.7, .46, .09)
    mix(dst, .1, .42, 270, 0, .34, .012, 7, 0, 1)
    save('warp', dst)


def effects():
    thud = (0, 1, 255, 52, .21, .001, 5, .6, .12)
    snap = (0, .85, 3400, 0, .095, .001, 6, 0, 1)
    rumble = (.02, .9, 320, 52, .8, .006, 4, 2.5, .67)
    for i, f in enumerate((740, 630, 830)):
        effect(f'hit{i}', thud, snap, (.003, .43, f*1.6, f, .155, .001, 5, 2, .1),
               (.016, .24, f*3, f*2.9, .24, .001, 6, .1, 0))
        effect(f'slash{i}', (0, .85, 1450, 0, .19, .035, 3.6, 0, 1),
               (.009, .35, f, 106, .18, .025, 3.5, 1.5, .36))
    effect('kill', thud, snap, rumble, (.06, .41, 1560, 130, .38, .002, 5, 3, .32))
    effect('hurt', snap, (0, 1, 325, 76, .37, .003, 3, 5, .17), (.08, .6, 155, 66, .25, .002, 3, 4, .24))
    effect('land', thud, (.008, .5, 830, 0, .12, .001, 6, 0, 1))
    effect('jump', (0, 1, 96, 440, .16, .008, 4, .65, .25), (0, .45, 980, 0, .14, .004, 4, 0, 1))
    effect('dash', (0, 1, 810, 0, .27, .012, 4, 0, 1), (0, .5, 430, 52, .23, .01, 4, .8, .2))
    warp()
    effect('slam', thud, rumble, (.03, .6, 1400, 0, .5, .002, 5, 0, 1))
    effect('shot', (0, 1, 1080, 84, .33, .002, 5, 3, .25))
    effect('alarm', *((t, 1, 120, 86, .53, .03, 2.8, 3, .08) for t in (0, .25, .5)))
    for name, notes, step in [('charge', (76, 83, 88), .046), ('device', (64, 71, 78, 83), .09),
                              ('menu', (76, 83), .044), ('death', (71, 67, 64, 59, 52, 40), .135),
                              ('victory', (52, 59, 64, 67, 71, 78, 83), .105)]:
        layers = [rumble] if name in ('death', 'victory') else []
        for i, note in enumerate(notes):
            f = freq(note)
            layers.append((i*step, .55, f*1.02, f, step*6, .004, 5, .9, .025))
        effect(name, *layers)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    effects()
    score('title', 84, (40, 36, 33, 35), (76, 0, 71, 0, 0, 78, 79, 0))
    score('power', 112, (40, 40, 36, 38, 33, 36, 40, 35), (71, 0, 76, 79, 0, 78, 0, 74))
    score('relay', 100, (33, 36, 40, 38), (69, 76, 0, 0, 72, 0, 71, 67))
    score('boss', 144, (40, 36, 40, 35, 40, 36, 33, 35), (64, 64, 0, 71, 67, 0, 66, 64))
