"""Procedural soundtrack + sound design (no external assets, 48 kHz stereo)."""
from __future__ import annotations

import math
import wave

import numpy as np

import timeline

SR = 48000


def env_adsr(n, a=0.01, d=0.1, s=0.7, r=0.2):
    a_n, d_n, r_n = int(a * SR), int(d * SR), int(r * SR)
    s_n = max(0, n - a_n - d_n - r_n)
    parts = [
        np.linspace(0, 1, a_n, endpoint=False),
        np.linspace(1, s, d_n, endpoint=False),
        np.full(s_n, s),
        np.linspace(s, 0, r_n, endpoint=False),
    ]
    e = np.concatenate(parts)
    if len(e) < n:
        e = np.pad(e, (0, n - len(e)))
    return e[:n]


def fft_band(x, lo=None, hi=None, soft=0.15):
    n = len(x)
    X = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, 1 / SR)
    mask = np.ones_like(freqs)
    if lo:
        mask *= 1 / (1 + np.exp(-(freqs - lo) / (lo * soft + 1e-6)))
    if hi:
        mask *= 1 / (1 + np.exp((freqs - hi) / (hi * soft + 1e-6)))
    return np.fft.irfft(X * mask, n)


def note(freq, dur, wave_type="sine", detune=0.0, harmonics=(1.0,), vib=0.0, vib_rate=5.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = freq * (1 + detune)
    if vib:
        f = f * (1 + vib * np.sin(2 * np.pi * vib_rate * t))
    phase = 2 * np.pi * np.cumsum(f) / SR
    out = np.zeros(n)
    for i, amp in enumerate(harmonics, start=1):
        if wave_type == "sine":
            out += amp * np.sin(phase * i)
        elif wave_type == "tri":
            out += amp * (2 / np.pi) * np.arcsin(np.sin(phase * i))
        elif wave_type == "saw":
            out += amp * (2 * ((phase * i) / (2 * np.pi) % 1.0) - 1)
    return out


class Mix:
    def __init__(self, total):
        self.n = int(total * SR) + SR // 2
        self.left = np.zeros(self.n, dtype=np.float32)
        self.right = np.zeros(self.n, dtype=np.float32)

    def add(self, sig, at, gain=1.0, pan=0.0):
        i = int(at * SR)
        if i >= self.n:
            return
        s = sig[: self.n - i].astype(np.float32) * gain
        l = math.sqrt((1 - pan) / 2) * 1.414
        r = math.sqrt((1 + pan) / 2) * 1.414
        self.left[i:i + len(s)] += s * l
        self.right[i:i + len(s)] += s * r

    def write(self, path):
        lim = float(np.max(np.abs(np.concatenate([self.left, self.right])))) or 1.0
        g = 0.96 / max(lim, 1e-6)
        L = np.tanh(self.left * g * 0.92)
        R = np.tanh(self.right * g * 0.92)
        data = np.stack([L, R], axis=1)
        pcm = (np.clip(data, -1, 1) * 32767).astype("<i2")
        with wave.open(path, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(pcm.tobytes())


# ---------------------------------------------------------------- harmony
BPM = 92.0
BEAT = 60.0 / BPM
BAR = BEAT * 4

CHORDS = [
    ("Am", 110.00, [220.00, 261.63, 329.63]),
    ("F", 87.31, [174.61, 220.00, 261.63]),
    ("C", 130.81, [196.00, 261.63, 329.63]),
    ("G", 98.00, [196.00, 246.94, 293.66]),
]

SCALE = [440.00, 523.25, 587.33, 659.25, 783.99, 880.00, 1046.50]


def energy_at(t):
    keys = {k: i for i, (k, _, _) in enumerate(timeline.SCENES)}
    levels = {"hook": 0.62, "anatomy": 0.55, "micro": 0.66, "symptoms": 0.86,
              "cause": 0.74, "proof": 0.9, "fix": 0.78, "outro": 0.5}
    for key, start, dur in timeline.SCENES:
        if start <= t < start + dur:
            return levels[key]
    return 0.5


def build(total):
    m = Mix(total)
    rng = np.random.default_rng(2028)

    # ---------------- pad + bass + pluck groove
    nb = int(total / BAR) + 1
    for b in range(nb):
        t0 = b * BAR
        name, root, triad = CHORDS[b % 4]
        e = energy_at(t0)
        # deep pad
        for k, f in enumerate(triad):
            p = note(f, BAR * 1.05, "sine", detune=(k - 1) * 0.0016,
                     harmonics=(1.0, 0.28, 0.10), vib=0.0018, vib_rate=4.2 + k * 0.4)
            pad = env_adsr(len(p), a=0.55, d=0.4, s=0.75, r=0.55)
            m.add(p * pad, t0, 0.048 * (0.7 + 0.4 * e), pan=(-0.45 + 0.45 * k))
        # sub bass on beats 1 and 3
        for beat in (0, 2):
            d = BEAT * 1.6
            bs = note(root / 2, d, "sine", harmonics=(1.0, 0.42, 0.12))
            be = np.exp(-np.linspace(0, 4.2, len(bs)))
            m.add(bs * be, t0 + beat * BEAT, 0.26 * (0.6 + 0.5 * e))
        # pluck arpeggio (eighth notes)
        pat = [0, 2, 1, 3, 2, 1, 0, 2]
        for i in range(8):
            if rng.random() < 0.18:
                continue
            idx = (pat[i] + (b % 2)) % 4
            f = triad[idx % 3] * 2
            if idx == 3:
                f *= 2
            dur = BEAT * 0.5
            p = note(f, dur, "tri", harmonics=(1.0, 0.25, 0.08))
            pe = np.exp(-np.linspace(0, 6.5, len(p)))
            m.add(p * pe, t0 + i * BEAT * 0.5, 0.055 * (0.5 + 0.8 * e), pan=-0.25 + 0.1 * (i % 3))
        # soft kick
        if e > 0.6:
            for beat in range(4):
                kd = 0.20
                n = int(kd * SR)
                tt = np.arange(n) / SR
                fr = 52 + 60 * np.exp(-tt * 26)
                ph = 2 * np.pi * np.cumsum(fr) / SR
                kick = np.sin(ph) * np.exp(-tt * 16)
                m.add(kick, t0 + beat * BEAT, 0.16 * (e - 0.45))
        # hat ticks
        if e > 0.55:
            for i in range(8):
                if i % 2 == 0:
                    continue
                n = int(0.05 * SR)
                hat = fft_band(rng.normal(0, 1, n), lo=6500, hi=13000)
                hat *= np.exp(-np.linspace(0, 12, n))
                m.add(hat * 0.5, t0 + i * BEAT * 0.5, 0.05 * e, pan=0.3)

    # ---------------- transitions: whoosh + sub thump
    for key, start, dur in timeline.SCENES[1:]:
        n = int(0.85 * SR)
        w = fft_band(rng.normal(0, 1, n), lo=260, hi=5200, soft=0.5)
        ramp = np.linspace(0, 1, n) ** 2.2
        dec = np.exp(-np.linspace(0, 4.0, n))
        whoosh = w * ramp * dec
        m.add(whoosh, start - 0.5, 0.13, pan=0.0 if int(start) % 2 else -0.2)
        # thump
        n2 = int(0.6 * SR)
        tt = np.arange(n2) / SR
        fr = 48 + 70 * np.exp(-tt * 12)
        ph = 2 * np.pi * np.cumsum(fr) / SR
        th = np.sin(ph) * np.exp(-tt * 7)
        m.add(th, start - 0.06, 0.22)

    # ---------------- accents
    def tick(t, gain=0.1, freq=1400, pan=0.0):
        n = int(0.10 * SR)
        s = note(freq, 0.10, "sine", harmonics=(1.0, 0.4)) * np.exp(-np.linspace(0, 16, n))
        m.add(s, t, gain, pan=pan)

    base = {k: s for k, s, _ in timeline.SCENES}
    # hook: GPU-throttle alarm on the 100C badge (scene-local 7.2s)
    alarm_t = base["hook"] + 7.3
    for i in range(3):
        n = int(0.16 * SR)
        s = note(880 if i % 2 == 0 else 660, 0.16, "sine", harmonics=(1.0, 0.3, 0.15))
        s *= env_adsr(n, 0.005, 0.05, 0.6, 0.05)
        m.add(s, alarm_t + i * 0.17, 0.075)
    # micro: 15.000x reveal
    for i in range(4):
        tick(base["micro"] + 8.6 + i * 0.16, 0.07, 1180 + 180 * i, pan=-0.3 + 0.2 * i)
    # proof bars
    tick(base["proof"] + 1.9, 0.09, 720, pan=-0.2)
    tick(base["proof"] + 2.4, 0.09, 620, pan=0.2)
    tick(base["proof"] + 3.2, 0.1, 1500, pan=0.0)
    # outro sting
    outro = base["outro"]
    for i, f in enumerate([440.0, 659.25, 880.0]):
        p = note(f, 2.6, "sine", harmonics=(1.0, 0.3, 0.12)) * env_adsr(int(2.6 * SR), 0.02, 0.5, 0.35, 1.4)
        m.add(p, outro + 0.35 + i * 0.06, 0.10, pan=-0.25 + 0.25 * i)

    # ---------------- gentle room tone swell down at the very end
    end = int(total * SR)
    fade = np.ones(m.n, dtype=np.float32)
    fi = int(0.45 * SR)
    fade[:fi] = np.linspace(0, 1, fi)
    fo = int(2.2 * SR)
    fade[end - fo:end] = np.linspace(1, 0, fo)
    fade[end:] = 0
    m.left *= fade
    m.right *= fade
    return m


def write_audio(path, total):
    m = build(total)
    m.write(path)
    return path
