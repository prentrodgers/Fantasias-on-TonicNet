
import numpy as np
from adaptive_tuning_util import (
    build_tonal_diamond,
    pitch_class_from_cents,
    transpose_top_notes_v2,
    mismatch_check,
    load_chorale_in_cents,
    try_permutations,
    note_to_1200_edo,
    ChordScorer,
    LowNumberRatioIntervals,
    rearrange_notes,
    format_chord,
)

if __name__ == '__main__':
    # --- Parameters ---
    CHORALE_VERSION = 'bwv253'  # Example chorale
    NUMPY_DIR = '.'
    LIMIT_VALUE = 17 # As used in the paper
    
    # --- Load Data ---
    tonal_diamond = build_tonal_diamond(LIMIT_VALUE)
    chord_scorer = ChordScorer(tonal_diamond)
    interval_finder = LowNumberRatioIntervals(tonal_diamond)

    chorale_in_cents, top_notes, chorale_midi, root, mode, keys = load_chorale_in_cents(
        CHORALE_VERSION, NUMPY_DIR
    )

    # --- Tuning ---
    tuned_chorale = np.zeros_like(chorale_in_cents.T, dtype=float)
    print(f'{tuned_chorale.shape = }')
    for i, chord in enumerate(chorale_midi.T):
        print(f"Tuning chord {i+1}/{len(chorale_midi.T)} {format_chord(chord, 2)}",end="\t")
        
        # Get initial 12-TET cent values for the chord
        chord_in_1200 = note_to_1200_edo(chord)

        # Tune the chord using the provided helper function
        tuned_chord, _, _ = try_permutations(
            chord, 
            chord_in_1200, 
            chord_scorer, 
            interval_finder,
            sim_anneal=True, # Use simulated annealing
            improvement_attempts=10 # Limit the number of attempts
        )
        print(f'After permutations {format_chord(tuned_chord,2)}', end="\t")
        tuned_chord, _  = np.array(rearrange_notes(tuned_chord, chord))
        print(f'After rearrange {format_chord(tuned_chord,4)}')
        tuned_chorale[i] = tuned_chord
        # --- Inter-chord Consistency (Transposition) ---
      #   prev_chord_cents = tuned_chorale[:, i - 1] if i > 0 else None
        
      #   if tuned_chord.size > 0:
      #       transposed_chord, _, _, _, _ = transpose_top_notes_v2(
      #           tuned_chord,
      #           chord,
      #           top_notes,
      #           prev_chord_cents=prev_chord_cents
      #       )
      #       if transposed_chord is not None:
      #           tuned_chorale[:, i] = transposed_chord
      #       else:
      #           tuned_chorale[:, i] = tuned_chord
      #   else:
      #       tuned_chorale[:, i] = np.zeros(4)
      #   print(f'After transposition {transposed_chord = }')

    # --- Verification ---
    mismatches = mismatch_check(tuned_chorale, chorale_midi)
    if not mismatches:
        print("Tuning complete. No pitch class mismatches found.")
    else:
        print("Tuning complete, but pitch class mismatches were found.")
    np.save(f'tuned_{CHORALE_VERSION}-cents.npy', tuned_chorale)  
    # You can now save or further process the 'tuned_chorale'
