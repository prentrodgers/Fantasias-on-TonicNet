#!/usr/bin/env python3
"""Check that samples referenced in `all_samples.txt` exist under a given base directory.

Usage:
  python scripts/check_samples.py --base ./csound/McGill

If base is not provided, checks ./csound/McGill and $SAMPLE_DIR/McGill if SAMPLE_DIR is set.
"""
from pathlib import Path
import argparse
import os


def parse_all_samples(path: Path):
    lines = [l.strip() for l in path.read_text().splitlines() if l.strip()]
    return lines


def check(base: Path, samples_file: Path = Path('all_samples.txt')):
    if not samples_file.exists():
        print(f"Missing {samples_file}; nothing to check")
        return 2
    missing = []
    for rel in parse_all_samples(samples_file):
        # sample lines look like '../../csound/McGill/Partition I/FingerP'
        p = (base / Path(rel).name).resolve() if '..' not in rel else (base / Path(rel).as_posix().split('/')[-1]).resolve()
        # The entries are directories; check at least one file exists inside
        if not p.exists() or not any(p.iterdir()):
            missing.append(str(p))
    if missing:
        print("Missing or empty sample dirs:")
        for m in missing:
            print(' -', m)
        return 1
    print("All sample directories exist and contain files under", base)
    return 0


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--base', default=None, help='Base directory where McGill samples live (parent of McGill)')
    args = p.parse_args()
    base = None
    if args.base:
        base = Path(args.base).expanduser().resolve()
    else:
        sd = os.getenv('SAMPLE_DIR')
        if sd:
            base = Path(sd).expanduser().resolve()
        else:
            base = Path('./csound').resolve()
    exit_code = check(base)
    raise SystemExit(exit_code)
