import numpy as np
import sys
sys.path.insert(0, '/home/prent/Dropbox/Tutorials/Diamond_Music')
sys.path.insert(0, '/home/prent/Dropbox/Tutorials/TonicNet')
import adaptive_tuning_util as atu

numpy_dir = 'Archive/opt'
for version in ['bwv257']: # ['bwv253', 'bwv254', 'bwv255', 'bwv256', 'bwv257', 'bwv258', 'bwv259', 'bwv260', 'bwv261', 'bwv262', 'bwv263', 'bwv264']:
    print(f'Checking {version}...')

    cent_value_chorale, top_notes, chorale, root, mode, keys = atu.load_chorale_in_cents(
        version, numpy_dir, werck_top_notes=False, twelve_tet=True)

    opt_cents = np.load(f'{numpy_dir}/{version}-trans-sa-opt-best.npy').T # -trans-sa-opt-best.npy

    # Count mismatches
    mismatches = 0
    for i in range(opt_cents.shape[0]):
        midi_pc = chorale[:, i] % 12
        cent_pc = atu.pitch_class_from_cents(opt_cents[i])  # Use consistent half-up rounding
        if not np.array_equal(midi_pc, cent_pc):
            int_cents = np.array([int(round(c)) for c in opt_cents[i]])
            print(f'Mismatch in chord {i}: MIDI PCs {midi_pc}, Cent PCs {cent_pc}, cents: {int_cents}')
            mismatches += 1

    print(f"Pitch class mismatches: {mismatches} out of {opt_cents.shape[0]} chords")
    print("✓ Fix verified!" if mismatches == 0 else "✗ Still has mismatches")