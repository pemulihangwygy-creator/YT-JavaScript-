#!/usr/bin/env python3
"""Align the narration script to the rendered VO files.

Produces build/timings.json: per-chapter start/duration, per-sentence windows and
per-word onsets. The renderer only reads this file, so captions, motion beats and
the voice track stay in sync by construction.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import imageio_ffmpeg
import script as SC

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VO_DIR = os.path.join(ROOT, "vo")
OUT = os.path.join(ROOT, "build", "timings.json")

SR = 48000
HOP = 0.01          # 10 ms analysis hop
WIN = 0.03
PAD_HEAD = 0.10     # keep a little breath before the first word
PAD_TAIL = 0.16
LEAD = 0.45         # picture lead-in before the first word of a chapter
TAIL_OUTRO = 2.30   # hold the outro after the last word
GAP_BETWEEN = 0.55  # silence inserted between chapters
MIN_WORD = 0.13


def decode(path):
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    raw = subprocess.run([ff, "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR),
                          "-f", "f32le", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype="<f4").astype(np.float32)


def envelope(x):
    n = int(WIN * SR)
    hop = int(HOP * SR)
    frames = max(1, 1 + (len(x) - n) // hop)
    idx = np.arange(n)[None, :] + hop * np.arange(frames)[:, None]
    fr = x[idx]
    return np.sqrt((fr ** 2).mean(axis=1) + 1e-12)


def speech_mask(env):
    floor = np.percentile(env, 12)
    peak = np.percentile(env, 96)
    thr = floor + 0.10 * max(peak - floor, 1e-6)
    m = env > thr
    # fill short gaps inside words, drop isolated clicks
    out = m.copy()
    run = 0
    for i, v in enumerate(m):
        if v:
            if 0 < run <= 3:
                out[i - run:i] = True
            run = 0
        else:
            run += 1
    run = 0
    for i, v in enumerate(m):
        if not v:
            run += 1
        else:
            if 0 < run <= 3:
                out[i - run:i] = True
            run = 0
    # drop tiny bursts
    i = 0
    while i < len(out):
        if out[i]:
            j = i
            while j < len(out) and out[j]:
                j += 1
            if (j - i) * HOP < 0.06:
                out[i:j] = False
            i = j
        else:
            i += 1
    return out


def syllables(word):
    w = "".join(ch for ch in word.lower() if ch.isalpha())
    if not w:
        return 0.5
    groups = 0
    prev = False
    for ch in w:
        v = ch in "aeiou"
        if v and not prev:
            groups += 1
        prev = v
    if groups == 0:
        groups = 1
    # Indonesian diphthongs are rare; long words speak a little faster
    return groups ** 0.92


def segments(mask):
    segs = []
    i = 0
    n = len(mask)
    while i < n:
        if mask[i]:
            j = i
            while j < n and mask[j]:
                j += 1
            segs.append([i * HOP, j * HOP])
            i = j
        else:
            i += 1
    return segs


def merge_phrases(segs, max_gap=0.26, min_gap=0.62):
    """Group speech segments into phrases (pause >= min_gap starts a new phrase)."""
    if not segs:
        return []
    phrases = [[segs[0][0], segs[0][1]]]
    for a, b in segs[1:]:
        if a - phrases[-1][1] < min_gap:
            phrases[-1][1] = b
        else:
            phrases.append([a, b])
    return phrases


def align_sentences(phrases, sentences):
    """Spread the script words over the detected phrases by syllable weight."""
    words, owners = [], []
    for si, s in enumerate(sentences):
        for w in s.split():
            words.append(w)
            owners.append(si)
    weights = np.array([syllables(w) for w in words], dtype=np.float64)
    total_w = weights.sum()

    speech = sum(p[1] - p[0] for p in phrases)
    if len(phrases) == 1:
        spans = phrases
    spans = phrases
    span_w = np.array([p[1] - p[0] for p in spans], dtype=np.float64)
    span_w = np.maximum(span_w, 1e-3)
    # allocate words to phrases proportionally (speech duration ~ syllables)
    alloc = np.maximum(1, np.round(span_w / span_w.sum() * len(words)).astype(int))
    while alloc.sum() > len(words):
        alloc[np.argmax(alloc - 1)] -= 1
    while alloc.sum() < len(words):
        alloc[np.argmax(alloc)] += 1

    times = []
    wi = 0
    for p, count in zip(spans, alloc):
        chunk = weights[wi:wi + count]
        if len(chunk) == 0:
            continue
        dur = p[1] - p[0]
        cum = np.cumsum(chunk) / chunk.sum()
        prev = 0.0
        for k, c in enumerate(cum):
            start = p[0] + prev * dur
            end = p[0] + c * dur
            times.append((start, max(end, start + MIN_WORD)))
            prev = c
        wi += count
    times = times[:len(words)]
    while len(times) < len(words):
        times.append(times[-1] if times else (0.0, MIN_WORD))

    sent_windows = []
    for si in range(len(sentences)):
        idx = [i for i, o in enumerate(owners) if o == si]
        if not idx:
            continue
        sent_windows.append((times[idx[0]][0], times[idx[-1]][1]))
    return words, times, sent_windows


def process_chapter(sc, path):
    x = decode(path)
    env = envelope(x)
    mask = speech_mask(env)
    segs = segments(mask)
    if not segs:
        raise RuntimeError(f"no speech detected in {path}")
    # trim
    start_trim = max(0.0, segs[0][0] - PAD_HEAD)
    end_trim = min(len(x) / SR, segs[-1][1] + PAD_TAIL)
    x = x[int(start_trim * SR):int(end_trim * SR)]
    env = envelope(x)
    mask = speech_mask(env)
    segs = segments(mask)
    phrases = merge_phrases(segs)
    words, times, sent_windows = align_sentences(phrases, sc["sentences"])
    return {
        "key": sc["key"],
        "audio": os.path.relpath(path, ROOT),
        "len": round(len(x) / SR, 3),
        "words": [{"w": w, "t0": round(t[0], 3), "t1": round(t[1], 3)} for w, t in zip(words, times)],
        "sentences": [{"text": s, "t0": round(w[0], 3), "t1": round(w[1], 3)}
                      for s, w in zip(sc["sentences"], sent_windows)],
        "speech_start": round(segs[0][0], 3),
        "speech_end": round(segs[-1][1], 3),
    }


def main():
    os.makedirs(VO_DIR, exist_ok=True)
    chapters = []
    for i, sc in enumerate(SC.VOICE_SCRIPT, start=1):
        files = sorted(f for f in os.listdir(VO_DIR) if f.endswith(".mp3"))
        match = [f for f in files if f.startswith(f"{i:02d}_")]
        if not match:
            raise SystemExit(f"missing VO for chapter {i} ({sc['key']})")
        chapters.append(process_chapter(sc, os.path.join(VO_DIR, match[0])))

    # build the global timeline
    t = 0.0
    timeline = []
    for i, ch in enumerate(chapters):
        lead = LEAD if i > 0 else 0.25
        start = t
        audio_off = lead
        end = start + audio_off + ch["len"]
        if i == len(chapters) - 1:
            end += TAIL_OUTRO
        timeline.append({"key": ch["key"], "start": round(start, 3),
                         "dur": round(end - start, 3), "audio_off": round(audio_off, 3)})
        t = end + (GAP_BETWEEN if i < len(chapters) - 1 else 0.0)

    # absolute sentence timings for captions
    caps = []
    for ch, tl in zip(chapters, timeline):
        for s in ch["sentences"]:
            caps.append({"text": s["text"],
                         "t0": round(tl["start"] + tl["audio_off"] + s["t0"], 3),
                         "t1": round(tl["start"] + tl["audio_off"] + s["t1"], 3)})

    data = {
        "total": round(t, 3),
        "chapters": [{"key": ch["key"], "len": ch["len"], "audio": ch["audio"],
                      "words": ch["words"], "sentences": ch["sentences"],
                      "speech_start": ch["speech_start"], "speech_end": ch["speech_end"]}
                     for ch in chapters],
        "timeline": timeline,
        "captions": caps,
    }
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1)

    print(f"[align] total {data['total']:.2f}s")
    for tl, ch in zip(timeline, chapters):
        print(f"  {tl['key']:9s} start {tl['start']:7.2f}  dur {tl['dur']:6.2f}  "
              f"vo {ch['len']:6.2f}  words {len(ch['words'])}  sents {len(ch['sentences'])}")


if __name__ == "__main__":
    main()
