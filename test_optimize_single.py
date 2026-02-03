#!/usr/bin/env python3
"""
Quick test of optimization script on single chorale
Useful for verifying the script works before full 12-chorale run
"""

import subprocess
import sys
import os

# Modify the script temporarily to test single chorale
test_script = """
import sys
sys.path.insert(0, '/home/prent/Dropbox/Tutorials/Diamond_Music')
sys.path.insert(0, '/home/prent/Dropbox/Tutorials/TonicNet')

from optimize_chords_sa import *

paths = setup_paths()
setup_logger(os.path.join(paths['tonicnet_dir'], 'optimize_chords_sa_test.log'))

result = process_chorale('bwv262', paths['numpy_dir'], dry_run=False)
if result:
    print(f"\\nbwv262 test result: mean={result['mean']:.1f}, max={result['max']:.1f}")
    print(f"File saved: {result['path']}")
"""

if __name__ == '__main__':
    # Run test
    exec(test_script)
