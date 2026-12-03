"""Sound design: the VO track, a procedural score that ducks under it, and SFX.

Output is a 48 kHz stereo WAV that ffmpeg encodes to AAC inside the MP4.
No sample libraries: everything is synthesised here so the mix stays licence-free.
"""
from __future__ import annotations

import math
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import imageio_ffmpeg

SR = 48000
ROOT = os.path.dirname(HERE)


# ------------------------------------------------------------------ dsp utils
def env_follow(x, attack=0.01, release=0.12, hop=0.005):
    """Smoothed envelope at hop resolution."""
    n = int(hop * SR)
    frames = max(1, len(x) // n)
    rms = np.sqrt(np.mean(x[:frames * n].reshape(frames, n) ** 2, axis=1) + 1e-12)
    out = np.empty_like(rms)
    prev = 0.0
    a_c = math.exp(-hop / attack)
    r_c = math.exp(-hop / release)
    for i, v in enumerate(rms):
        c = a_c if v > prev else r_c
        prev = c * prev + (1 - c) * v
        out[i] = prev
    return out


def one_pole_lp(x, cutoff):
    a = math.exp(-2 * math.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    return y


def biquad_highpass(x, f0, q=0.707):
    w0 = 2 * math.pi * f0 / SR
    alpha = math.sin(w0) / (2 * q)
    b0 = (1 + math.cos(w0)) / 2
    b1 = -(1 + math.cos(w0))
    b2 = (1 + math.cos(w0)) / 2
    a0 = 1 + alpha
    a1 = -2 * math.cos(w0)
    a2 = 1 - alpha
    b = np.array([b0, b1, b2]) / a0
    a = np.array([1.0, a1 / a0, a2 / a0])
    from numpy.lib.scimath import log10
    # direct form I, vectorised over a short impulse (cheap enough at these lengths)
    zi = np.zeros(2)
    y = np.empty_like(x)
    for i in range(len(x)):
        v = b[0] * x[i] + zi[0]
        zi[0] = b[1] * x[i] - a[1] * v + zi[1]
        zi[1] = b[2] * x[i] - a[2] * v
        y[i] = v
    return y


def bandpass(x, lo, hi):
    """Cheap band emphasis used only on noise textures."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    m = 1 / (1 + np.exp(-(f - lo) / (lo * 0.35 + 1))) * 1 / (1 + np.exp((f - hi) / (hi * 0.3 + 1)))
    return np.fft.irfft(X * m, len(x))


def norm_peak(x, target=0.98):
    m = np.max(np.abs(x)) or 1.0
    return x * (target / m)


# ------------------------------------------------------------------ voices
def tone(freq, dur, kind="sine", harmonics=(1.0,), detune=0.0, vib=0.0, vib_rate=5.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = freq * (1 + detune)
    if vib:
        f = f * (1 + vib * np.sin(2 * np.pi * vib_rate * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    out = np.zeros(n)
    for i, amp in enumerate(harmonics, start=1):
        if kind == "sine":
            out += amp * np.sin(ph * i)
        elif kind == "tri":
            out += amp * (2 / np.pi) * np.arcsin(np.sin(ph * i))
        elif kind == "saw":
            out += amp * (2 * ((ph * i) / (2 * np.pi) % 1.0) - 1)
    return out


def adsr(n, a=0.01, d=0.12, s=0.7, r=0.2):
    a_n, d_n, r_n = int(a * SR), int(d * SR), int(r * SR)
    s_n = max(0, n - a_n - d_n - r_n)
    e = np.concatenate([np.linspace(0, 1, a_n, endpoint=False),
                        np.linspace(1, s, d_n, endpoint=False),
                        np.full(s_n, s),
                        np.linspace(s, 0, r_n, endpoint=False)])
    if len(e) < n:
        e = np.pad(e, (0, n - len(e)))
    return e[:n]


def pluck(freq, dur=0.5, bright=0.35):
    x = tone(freq, dur, "tri", harmonics=(1.0, 0.35 * bright, 0.12 * bright))
    e = np.exp(-np.linspace(0, 7.0, len(x)))
    return x * e


def impact(dur=0.9, f0=78, f1=38, gain=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-t * 12)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) * np.exp(-t * 5.5)
    x += 0.25 * np.sin(2 * ph) * np.exp(-t * 9)
    return x * gain


def whoosh(dur=0.8, up=False):
    n = int(dur * SR)
    rng = np.random.default_rng(int(dur * 1000) + (7 if up else 3))
    x = rng.normal(0, 1, n)
    x = bandpass(x, 320, 6500)
    t = np.linspace(0, 1, n)
    e = (t ** (2.4 if not up else 2.0)) * np.exp(-t * (2.4 if not up else 3.4))
    if up:
        e = e[::-1] * np.linspace(0.4, 1.0, n)
    return x * e


def riser(dur=1.6):
    n = int(dur * SR)
    rng = np.random.default_rng(99)
    x = bandpass(rng.normal(0, 1, n), 600, 9000)
    t = np.linspace(0, 1, n)
    x *= t ** 2.2
    tone_ = tone(180, dur, "saw", harmonics=(1.0, 0.4)) * (t ** 3) * 0.35
    return x + tone_


def tick(freq=1500, dur=0.06, gain=1.0):
    n = int(dur * SR)
    x = tone(freq, dur, "sine", harmonics=(1.0, 0.4))
    x *= np.exp(-np.linspace(0, 18, n))
    return x * gain


def chime(freqs=(880, 1320, 1760), dur=1.1):
    n = int(dur * SR)
    x = np.zeros(n)
    for i, f in enumerate(freqs):
        s = tone(f, dur, "sine", harmonics=(1.0, 0.25))
        s *= np.exp(-np.linspace(0, 5.0 + i * 1.5, n))
        x += s / (i + 1)
    return x


def pop_sfx(freq=520, dur=0.16):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = freq * (1 + 0.7 * np.exp(-t * 40))
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 22)


def crackle(dur=1.4, seed=5):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    x = np.zeros(n)
    for _ in range(int(dur * 26)):
        i = rng.integers(0, n - 400)
        ln = rng.integers(60, 320)
        seg = rng.normal(0, 1, ln) * np.exp(-np.linspace(0, 8, ln))
        x[i:i + ln] += seg * rng.uniform(0.25, 1.0)
    return bandpass(x, 900, 7000)


def beep(freq=880, dur=0.12):
    n = int(dur * SR)
    x = tone(freq, dur, "sine", harmonics=(1.0, 0.3, 0.12))
    return x * adsr(n, 0.004, 0.03, 0.6, 0.05)


# ------------------------------------------------------------------ mix bus
class Bus:
    def __init__(self, seconds):
        self.n = int(seconds * SR) + SR
        self.l = np.zeros(self.n, np.float32)
        self.r = np.zeros(self.n, np.float32)

    def add(self, x, at, gain=1.0, pan=0.0):
        i = int(at * SR)
        if i >= self.n or i < 0:
            return
        x = np.asarray(x, np.float32)[: self.n - i]
        gl = math.sqrt((1 - pan) / 2) * 1.4142
        gr = math.sqrt((1 + pan) / 2) * 1.4142
        self.l[i:i + len(x)] += x * gain * gl
        self.r[i:i + len(x)] += x * gain * gr


# ------------------------------------------------------------------ score
BPM = 88.0
BEAT = 60.0 / BPM
BAR = BEAT * 4
CHORDS = [  # (root, triad)
    (110.00, [220.00, 261.63, 329.63]),   # Am
    (87.31, [174.61, 220.00, 261.63]),    # F
    (130.81, [196.00, 261.63, 329.63]),   # C
    (98.00, [196.00, 246.94, 293.66]),    # G
]


def score(total, energy_fn):
    bus = Bus(total)
    rng = np.random.default_rng(2028)
    nbar = int(total / BAR) + 1
    for b in range(nbar):
        t0 = b * BAR
        root, triad = CHORDS[b % 4]
        e = energy_fn(t0)
        # pad
        for k, f in enumerate(triad):
            p = tone(f, BAR * 1.06, "sine", harmonics=(1.0, 0.26, 0.08, 0.03),
                     detune=(k - 1) * 0.0015, vib=0.0016, vib_rate=4.0 + k * 0.5)
            p *= adsr(len(p), a=0.7, d=0.5, s=0.72, r=0.7)
            bus.add(p, t0, 0.042 * (0.65 + 0.5 * e), pan=(-0.5 + 0.5 * k))
        # sub
        for beat in (0, 2):
            s = tone(root / 2, BEAT * 1.7, "sine", harmonics=(1.0, 0.35, 0.08))
            s *= np.exp(-np.linspace(0, 3.6, len(s)))
            bus.add(s, t0 + beat * BEAT, 0.20 * (0.55 + 0.55 * e))
        # arp plucks (eighths, gentle)
        pat = [0, 2, 1, 3, 2, 1, 0, 2]
        for i in range(8):
            if rng.random() < 0.22:
                continue
            idx = pat[i] % 3
            f = triad[idx] * (2 if pat[i] >= 2 else 1)
            p = pluck(f, BEAT * 0.55, bright=0.5)
            bus.add(p, t0 + i * BEAT * 0.5, 0.035 * (0.5 + 0.9 * e), pan=-0.3 + 0.12 * (i % 3))
            # slap-back echo
            bus.add(p, t0 + i * BEAT * 0.5 + BEAT * 0.75, 0.012 * e, pan=0.35)
        # soft kick + hats when the chapter is busy
        if e > 0.55:
            for beat in range(4):
                k = impact(0.34, 62, 44)
                bus.add(k, t0 + beat * BEAT, 0.085 * (e - 0.45))
        if e > 0.5:
            for i in range(8):
                if i % 2 == 0:
                    continue
                n = int(0.045 * SR)
                h = bandpass(rng.normal(0, 1, n), 7000, 14000) * np.exp(-np.linspace(0, 13, n))
                bus.add(h, t0 + i * BEAT * 0.5, 0.028 * e, pan=0.28)
    return bus


# ------------------------------------------------------------------ main
def decode_vo(path):
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    raw = subprocess.run([ff, "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype="<f4").astype(np.float32)


def chapter_energy(key):
    return {"hook": 0.6, "anatomy": 0.52, "micro": 0.68, "symptoms": 0.86,
            "cause": 0.7, "proof": 0.9, "fix": 0.76, "outro": 0.5}.get(key, 0.6)


def write_mix(path, data):
    total = data["total"]
    caps = data["captions"]
    tl = data["timeline"]

    def energy_at(t):
        for c in tl:
            if c["start"] <= t < c["start"] + c["dur"]:
                return chapter_energy(c["key"])
        return 0.5

    # ---- voice
    voice = Bus(total)
    for ch, c in zip(data["chapters"], tl):
        x = decode_vo(os.path.join(ROOT, ch["audio"]))
        x = biquad_highpass(x, 85)
        x = x + 0.16 * bandpass(x, 2300, 6500)      # presence / air
        x = norm_peak(x, 0.95)
        voice.add(x, c["start"] + c["audio_off"], 1.0)
    vpk = max(np.max(np.abs(voice.l)), 1e-6)
    voice.l *= 0.66 / vpk
    voice.r *= 0.66 / vpk
    # gentle level control so louder sentences do not jump out
    env_v = env_follow(np.abs(voice.l) + np.abs(voice.r), attack=0.02, release=0.30, hop=0.01)
    env_v = np.repeat(env_v, int(0.01 * SR))[: voice.n]
    if len(env_v) < voice.n:
        env_v = np.pad(env_v, (0, voice.n - len(env_v)), mode="edge")
    ref = np.percentile(env_v[env_v > 1e-4], 75) if np.any(env_v > 1e-4) else 1.0
    comp = np.clip(ref / np.maximum(env_v, 1e-4), 0.62, 1.55) ** 0.85
    voice.l *= comp
    voice.r *= comp

    # ---- ducking curve taken from the voice envelope
    duck = 1.0 - 0.66 * np.clip(env_v / (np.percentile(env_v[env_v > 1e-4], 80) + 1e-6), 0, 1)
    duck = np.convolve(duck, np.ones(200) / 200, mode="same")

    # ---- music bed, normalised then set well under the voice
    music = score(total, energy_at)
    mpk = max(np.max(np.abs(music.l)), np.max(np.abs(music.r)), 1e-6)
    music.l *= 0.085 / mpk * duck[: music.n]
    music.r *= 0.085 / mpk * duck[: music.n]

    # ---- sfx
    sfx = Bus(total)
    for i, c in enumerate(tl):
        t0 = c["start"]
        if i > 0:
            sfx.add(whoosh(0.75), t0 - 0.42, 0.16, pan=-0.15)
            sfx.add(impact(0.7, 84, 40), t0 - 0.02, 0.15)
    for ch, c in zip(data["chapters"], tl):
        base = c["start"] + c["audio_off"]
        s = [x["t0"] + c["audio_off"] for x in ch["sentences"]]
        key = c["key"]
        if key == "hook":
            for k in range(3):
                sfx.add(beep(880 if k % 2 == 0 else 660), base + s[2] + 0.9 + k * 0.19, 0.10)
        elif key == "anatomy":
            for k in range(3):
                sfx.add(tick(1200 + 160 * k, 0.08), base + s[1] + 0.25 + k * 0.16, 0.09, pan=-0.2 + 0.2 * k)
        elif key == "micro":
            sfx.add(riser(1.4), base + s[4] - 1.3, 0.11)
            sfx.add(tick(1500, 0.09), base + s[2] + 0.1, 0.10)
            sfx.add(tick(1250, 0.09), base + s[3] + 0.1, 0.10)
            sfx.add(chime((990, 1480), 0.9), base + s[5] + 0.1, 0.07)
        elif key == "symptoms":
            sfx.add(pop_sfx(460), base + s[1] + 0.3, 0.11)
            sfx.add(pop_sfx(520), base + s[3], 0.10)
            sfx.add(pop_sfx(600), base + s[4], 0.10)
            sfx.add(beep(420, 0.2), base + s[1] + 0.15, 0.06)
        elif key == "cause":
            sfx.add(crackle(1.6), base + s[1], 0.10, pan=0.1)
            sfx.add(tick(700, 0.12), base + s[2], 0.10)
        elif key == "proof":
            sfx.add(whoosh(0.6, up=True), base + s[1] - 0.5, 0.10)
            sfx.add(pop_sfx(380, 0.22), base + s[1], 0.12, pan=-0.2)
            sfx.add(pop_sfx(320, 0.26), base + s[2], 0.12, pan=0.2)
            sfx.add(chime((784, 1176, 1568), 1.3), base + s[3], 0.10)
        elif key == "fix":
            for k in range(4):
                sfx.add(tick(1400 + 120 * k, 0.07), base + s[min(k + 1, len(s) - 1)], 0.09, pan=-0.25 + 0.16 * k)
            sfx.add(chime((660, 990, 1320), 1.4), base + s[4], 0.08)
        elif key == "outro":
            for k, f in enumerate((440.0, 659.25, 880.0)):
                p = tone(f, 2.4, "sine", harmonics=(1.0, 0.3, 0.1)) * adsr(int(2.4 * SR), 0.02, 0.5, 0.35, 1.3)
                sfx.add(p, c["start"] + 0.5 + k * 0.05, 0.09, pan=-0.3 + 0.3 * k)
            sfx.add(chime((1046, 1318), 1.0), c["start"] + s[2], 0.07)
    spk = max(np.max(np.abs(sfx.l)), np.max(np.abs(sfx.r)), 1e-6)
    sfx.l *= 0.30 / spk
    sfx.r *= 0.30 / spk

    # ---- stems
    mix_l = voice.l + music.l + sfx.l
    mix_r = voice.r + music.r + sfx.r
    n = int(total * SR)
    mix_l, mix_r = mix_l[:n], mix_r[:n]
    fi = int(0.35 * SR)
    mix_l[:fi] *= np.linspace(0, 1, fi)
    mix_r[:fi] *= np.linspace(0, 1, fi)
    fo = int(1.8 * SR)
    mix_l[-fo:] *= np.linspace(1, 0, fo)
    mix_r[-fo:] *= np.linspace(1, 0, fo)

    peak = max(np.max(np.abs(mix_l)), np.max(np.abs(mix_r)), 1e-6)
    if peak > 0.96:                     # transparent safety trim, no distortion
        mix_l *= 0.96 / peak
        mix_r *= 0.96 / peak
    rms = float(np.sqrt(np.mean(mix_l ** 2 + mix_r ** 2) / 2))
    data_out = np.stack([mix_l, mix_r], axis=1)
    pcm = (np.clip(data_out, -1, 1) * 32767).astype("<i2")
    import wave
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print(f"[audio] {total:.1f}s  vo {0.66:.2f}  music 0.085  sfx 0.30  peak {peak:.3f}  rms {rms:.3f}")
