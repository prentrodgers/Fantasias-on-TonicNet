#!/usr/bin/env python3
"""Generate a small, freely redistributable set of sample WAV files for testing Csound templates.

Creates a directory tree under `samples/public/` with simple sine-tone WAVs named to match a tiny subset
of the McGill sample filenames (so `ball0.csd` can point to them).

Usage:
    python scripts/generate_public_samples.py --out samples/public --sr 44100 --dur 1.0

This is intentionally tiny and includes only a few instruments/notes used for demos. These are placeholders
and not intended to be realistic samples. They are CC0.
"""
from pathlib import Path
import argparse
import math
import wave
import struct

try:
    import numpy as np
except Exception:
    np = None


def write_sine_wav(path: Path, freq: float, duration: float = 1.0, sr: int = 44100, amp: float = 0.5):
    path.parent.mkdir(parents=True, exist_ok=True)
    n_samples = int(duration * sr)
    with wave.open(str(path), 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)  # 16-bit
        wf.setframerate(sr)
        max_amp = 32767
        for i in range(n_samples):
            t = i / sr
            sample = amp * math.sin(2 * math.pi * freq * t)
            packed = struct.pack('<h', int(max_amp * sample))
            wf.writeframes(packed)


def midi_to_freq(midi: int) -> float:
    # midi 69 = A4 = 440 Hz
    return 440.0 * (2 ** ((midi - 69) / 12.0))


INSTRUMENTS = {
    'FingerP': [('c1', 48), ('e1', 52), ('g1', 55), ('a1', 57), ('c2', 60), ('d2', 62), ('f2', 65), ('g2', 67)],
    'MARIMBA': [('c2', 60), ('d2', 62), ('e2', 64), ('g2', 67)],
    'XYLOPHONE': [('c3', 72), ('d3', 74), ('e3', 76)],
    'VIOLIN-PIZZ': [('g3', 67), ('d4', 74)],
    'FLUTE_NO_VIB': [('c5', 84), ('d5', 86)],
}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', default='samples/public', help='Output directory for samples (repo-relative)')
    p.add_argument('--sr', default=44100, type=int)
    p.add_argument('--dur', default=1.0, type=float)
    p.add_argument('--amp', default=0.5, type=float)
    args = p.parse_args()

    outdir = Path(args.out)
    created = []
    for inst, notes in INSTRUMENTS.items():
        for name, midi in notes:
            freq = midi_to_freq(midi)
            filename = f"{name}.wav"
            path = outdir / inst / filename
            write_sine_wav(path, freq=freq, duration=args.dur, sr=args.sr, amp=args.amp)
            created.append(path)
    print(f"Wrote {len(created)} sample files under {outdir}")


if __name__ == '__main__':
    main()
