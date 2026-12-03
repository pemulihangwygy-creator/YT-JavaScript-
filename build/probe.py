"""Decode audio to mono float32 (ffmpeg) + tiny helpers shared by VO tooling."""
from __future__ import annotations

import subprocess
import numpy as np
import imageio_ffmpeg


def decode(path, sr=48000) -> np.ndarray:
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [ff, "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"]
    raw = subprocess.run(cmd, check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype="<f4").copy(), sr


def duration(path):
    a, sr = decode(path)
    return len(a) / sr
