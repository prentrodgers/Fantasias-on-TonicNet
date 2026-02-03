import logging, os, sys, time
from importlib import reload
import numpy as np
from importlib import reload
from collections import Counter, defaultdict
user = 'prent'
base_dir = os.path.join('/home', user, 'Dropbox') 
WAVE_DIR = os.path.join('/home', user, 'Music', 'sflib')
numpy_dir = os.path.join(base_dir, 'Tutorials', 'TonicNet')
diamond_dir = os.path.join(base_dir, 'Tutorials', 'Diamond_Music')
np.set_printoptions(legacy='1.25')

sys.path.insert(0, numpy_dir )
sys.path.insert(0, diamond_dir) 
import diamond_music_utils as dmu
import adaptive_tuning_util as atu 
from itertools import count, combinations, permutations
dmu.start_logger('test.log',log_level = 'info') # how to modify this so that it only prints to the log and not in the notebook.
logging.info(f'{numpy_dir = }, {diamond_dir = }')
rng = np.random.default_rng()

# I need to alter this to not use the find_best_interval function. It gets screwed up somehow. I never noticed this before.
def print_chord(chord_in_cents, tolerance = 1, limit_max = 31, header = ''):
      
      tonal_diamond = atu.build_tonal_diamond(limit_max)
      print(f'{tonal_diamond.shape = }')
      chord_scorer = atu.ChordScorer(tonal_diamond)
      keys = atu.set_accidentals(True) # use flats
      chord_pitch_class = atu.pitch_class_from_cents(chord_in_cents)
      
      # print chord summary without Python punctuation, aligned columns
      chord_name = atu.format_chord(chord_in_cents,4)
      pcs_list = [keys[int(pc)] for pc in chord_pitch_class]
      pcs_str = ' '.join(pcs_list)
      score = chord_scorer.score_chord(chord_in_cents, tolerance=tolerance)
      print(f"{'Cent values':^20} {'Pitch Classes':<20} {'Score':>6}")
      print(f"{chord_name:<20} {pcs_str:<20} {score:6.2f}")
      
      # build a list of intervals as tuples: (note1, note2, cents, ratio)
      intervals = []
      for inx1, inx2 in combinations(np.arange(4),2):
            cent_value_interval_pair = np.array([chord_in_cents[inx1], chord_in_cents[inx2]])
            cent_value_delta, cent_value_moves, cent_value_target = atu.cent_value_interval(cent_value_interval_pair)
            best_idx = chord_scorer.find_best_interval(cent_value_delta, tolerance)[0]
            ratio = str(atu.limit_format(tonal_diamond[best_idx])[0]).strip()
            n1 = keys[chord_pitch_class[inx1]]
            n2 = keys[chord_pitch_class[inx2]]
            intervals.append((n1, n2, cent_value_delta, ratio))

      def fmt(iv, idx):
            n1, n2, cents, ratio = iv
            return f"{idx:>2} {n1:>2} {n2:>2} {cents:>5} {ratio:^6}"

      # print first and last three intervals on separate lines, nicely aligned and without Python punctuation
      print(f'{header}')
      print("   ".join(fmt(iv, i+1) for i, iv in enumerate(intervals[:3])))
      print("   ".join(fmt(iv, i+1+3) for i, iv in enumerate(intervals[3:])))
      
      
      
if __name__ == "__main__":
      chord_in_cents = np.array([0, 386, 702, 969])
      header1 = f" # Fr/To Cents Ratio\t # Fr/To Cents Ratio\t # Fr/To Cents Ratio"
      print_chord(chord_in_cents, limit_max = 47, header = header1)
      
