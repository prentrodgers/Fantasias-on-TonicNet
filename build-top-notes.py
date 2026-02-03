def _choose_probabilities(indices, r=0.3):
      r = np.min([0.99999, r]) # fails with 1 or greater
      r = np.max([0.00001, r]) # fails with 0 or less
      probs = np.logspace(0.01, 10, num=indices, base=r)
      return probs/sum(probs)
      # array_of_choices = np.arange(indices) # numbers from zero to the length of the input array 
      # probabilities = np.full_like(array_of_choices, 1 / (2 ** (np.arange(array_length) * np.log(r))))
      # total_probability = np.sum(probabilities)
      # probabilities = np.flip(probabilities / total_probability)
      # return probabilities
      
def perturb(four_note_chord, spread=7):
      # this function assumes the arrival of a 4-note chord that is tuned to the 12 TET cent values, 100 cents per semi-tone. The adjustment is trimmed to no more than +- 49, 
      # most of the perturbations are near zero with scale=6, but can be close to 49 with scale=15
      temp_result = np.array([int(round(np.clip(rng.normal(loc=0, scale=spread), a_min = -49, a_max = 49) + note, 0)) for note in four_note_chord]) 
      return np.array([note % 1200 for note in temp_result])

def tune_chord_sim_anneal(chord, tonal_diamond, top_notes, chord_num, original_12, tolerance=1,\
      initial_temperature=4.0, cooling_rate=0.999, max_attempts=1000, max_intervals = 15, r_value=0.3,\
      elbow_percent = 0.5, max_same_score = 100, spread=7):
      
      logging.debug(f'Starting tune_chord_sim_anneal.')
      chord = perturb(chord, spread=spread) # randomize the arriving chord to always start at a different value for the 4 notes
      current_solution = np.copy(chord)
      current_score = chord_scorer.score_chord(current_solution, tolerance=tolerance)
      temperature = initial_temperature
      attempts = 0
      switches = 0
      gaps_too_big = 0
      same_score = 0
      while temperature > 1 and attempts < max_attempts and same_score < max_same_score:
            # Generate a new solution by making a random change to the current solution
            new_solution = np.copy(current_solution)
            for inx in combinations(np.arange(4, dtype=int), 2): # (0 1),(0 2),(0 3),(1 2),(1 3),(2 3)
                  interval = np.array([new_solution[inx[0]], new_solution[inx[1]]]) # interval to optimize
                  interval_indices, cent_moves = low_number_ratios.select_ratios(interval, tolerance)
                  choose_from = np.min([len(interval_indices), max_intervals]) # how many indices are there to choose from?
                  logging.debug(f'back from select_ratios. {interval_indices = }, {cent_moves = }, {choose_from = }')
                  if choose_from > 1:
                        if temperature  < initial_temperature * elbow_percent: # if more than x percent through narrow the search
                        # if there are some alternatives, pick one. this one favors the best ones more than the worse ones
                              suggested_inx = rng.choice(np.arange(choose_from), p=_choose_probabilities(choose_from,r=r_value))
                        else: 
                              suggested_inx = rng.choice(np.arange(choose_from)) # don't favor the first ones.
                        # I need to sometimes do this and sometimes do the other, based on the temperature
                  else:
                        suggested_inx = 0
                  logging.debug(f'back from select_ratios: {suggested_inx = }') 
                  # the next line chokes on limit_max < 17. Why? Because interval_indices is empty. Why?
                  suggested_interval = tonal_diamond[interval_indices[suggested_inx], 1] * cent_moves # go up or down. 
                  logging.debug(f'back from select_ratios: {suggested_interval = }')
                  new_solution[inx[1]] = (interval[0] + suggested_interval) % 1200 
            new_score = chord_scorer.score_chord(new_solution, tolerance=tolerance)
            logging.debug(f'About to decide if we should accept{new_solution}, {new_score = }')
            # Calculate the acceptance probability
            if new_score < current_score or np.random.rand()  < np.exp((current_score - new_score) / temperature):
                  if current_score == new_score: # why bother saving a new score if it's the same?
                        same_score += 1 
                  else:
                        same_score = 0
                        previous_solution = current_solution.copy()
                        current_solution = new_solution.copy()
                        previous_score = current_score.copy()
                        current_score = new_score
                        # come back here and see if the final transposition is carried out elsewhere. 
                        _, gap, gap_too_big = atu.transpose_top_notes(current_solution, top_notes, chord_num, original_12)
                        if gap_too_big:
                              gaps_too_big += 1
                              logging.info(f'Found a chord that cannot be transposed without changing the midi note. Keep looking')
                              logging.info(f'cent values: {current_solution}, {gap = }, {current_solution + gap = }, {gaps_too_big = }')
                              current_solution = previous_solution.copy()
                              current_score = previous_score.copy()
                              logging.info(f'restoring the prior solution: {current_solution}, {current_score }')
                        else:
                              switches += 1
                              logging.debug(f'Accepting new cents: {current_solution}, score: {current_score} appended to the lists, {switches = }, {gaps_too_big = }')
            else: logging.debug(f'did not accept. cool and loop. {temperature = }')
            # Cool down the system
            temperature *= cooling_rate # as it cools, choose fewer random values and more optimal ones
            attempts += 1
      if temperature > 1: logging.info(f'reached {attempts = } out of {max_attempts = }') # if temperature never reached less than 1, we need to increase max_attempts
      logging.info(f'End tune_chord_sim_anneal. {same_score = }, {switches = }, {gaps_too_big = }, cents: {current_solution}, score: {current_score}')
      if same_score >= max_same_score: 
            logging.info(f'bailed out of tune_chord_sim_anneal when {same_score = } >= {max_same_score = }')
      return current_solution, current_score

# this is basically a duplicate of tune_chord_sim_anneal function, except it limits the intervals to only those that include the 4th element. 
# I don't think I've limited the changes just to that note. 
def add_one_more_note(chord, tonal_diamond, top_notes, chord_num, original_12, tolerance=1,\
      initial_temperature=2.5, cooling_rate=0.999, max_attempts=1000, max_intervals = 15, r_value=0.3,\
      elbow_percent = 0.5, max_same_score = 100, spread=7):
      
      attempts = 0
      switches = 0
      gaps_too_big = 0
      same_score = 0
      temperature = initial_temperature
      current_solution = np.copy(chord)
      current_score = chord_scorer.score_chord(current_solution, tolerance=tolerance)
      while temperature > 1 and attempts < max_attempts and same_score < max_same_score:
            new_solution = chord.copy()
            for inx in [(0,3),[1,3], [2,3]]: # only allow changes to the 4th note in the chord
                  interval = np.array([new_solution[inx[0]], new_solution[inx[1]]]) # interval to optimize
                  logging.info(f'{inx}: {interval = }')
                  interval_indices, cent_moves = low_number_ratios.select_ratios(interval, tolerance)
                  choose_from = np.min([len(interval_indices), max_intervals]) # how many indices are there to choose from?
                  logging.info(f'back from select_ratios. {interval_indices = }, {cent_moves = }, {choose_from = }')
                  if choose_from > 1:
                        if temperature  < initial_temperature * elbow_percent: # if more than x percent through narrow the search
                        # if there are some alternatives, pick one. this one favors the best ones more than the worse ones
                              suggested_inx = rng.choice(np.arange(choose_from), p=_choose_probabilities(choose_from,r=r_value))
                        else: 
                              suggested_inx = rng.choice(np.arange(choose_from)) # don't favor the first ones.
                        # I need to sometimes do this and sometimes do the other, based on the temperature
                  else:
                        suggested_inx = 0
                  logging.info(f'back from select_ratios: {suggested_inx = }, {attempts = }, {temperature = }') 
                  suggested_interval = tonal_diamond[interval_indices[suggested_inx], 1] * cent_moves # go up or down. 
                  logging.info(f'back from select_ratios: {suggested_interval = }')
                  new_solution[inx[1]] = (interval[0] + suggested_interval) % 1200 
            new_score = chord_scorer.score_chord(new_solution, tolerance=tolerance)
            logging.info(f'{new_solution = }, {new_score = }, {attempts = }, {temperature = }')
            if new_score < current_score or np.random.rand()  < np.exp((current_score - new_score) / temperature):
                  if current_score == new_score: # why bother saving a new score if it's the same?
                        same_score += 1 
                  else:
                        same_score = 0
                        previous_solution = current_solution.copy()
                        current_solution = new_solution.copy()
                        previous_score = current_score.copy()
                        current_score = new_score
                        # come back here and see if the final transposition is carried out elsewhere. 
                        _, gap, gap_too_big = atu.transpose_top_notes(current_solution, top_notes, chord_num, original_12)
                        if gap_too_big:
                              gaps_too_big += 1
                              logging.info(f'Found a chord that cannot be transposed without changing the midi note. Keep looking')
                              logging.info(f'cent values: {current_solution}, {gap = }, {current_solution + gap = }, {gaps_too_big = }')
                              current_solution = previous_solution.copy()
                              current_score = previous_score.copy()
                              logging.info(f'restoring the prior solution: {current_solution}, {current_score }')
                        else:
                              switches += 1
                              logging.debug(f'Accepting new cents: {current_solution}, score: {current_score} appended to the lists, {switches = }, {gaps_too_big = }')
            else: logging.debug(f'did not accept. cool and loop. {temperature = }')
            # Cool down the system
            temperature *= cooling_rate # as it cools, choose fewer random values and more optimal ones
            attempts += 1
      if temperature > 1: logging.info(f'reached {attempts = } out of {max_attempts = }') # if temperature never reached less than 1, we need to increase max_attempts
      logging.info(f'End tune_chord_sim_anneal. {same_score = }, {switches = }, {gaps_too_big = }, cents: {current_solution}, score: {current_score}')
      if same_score >= max_same_score: 
            logging.info(f'bailed out of tune_chord_sim_anneal when {same_score = } >= {max_same_score = }')
      return current_solution, current_score

# this is basically a duplicate of tune_chord_sim_anneal function, except it limits the intervals to only those that include the 4th element. 
# I don't think I've limited the changes just to that note. 
def add_one_more_note(chord, tonal_diamond, top_notes, chord_num, original_12, tolerance=1,\
      initial_temperature=2.5, cooling_rate=0.999, max_attempts=1000, max_intervals = 15, r_value=0.3,\
      elbow_percent = 0.5, max_same_score = 100, spread=7):
      
      attempts = 0
      switches = 0
      gaps_too_big = 0
      same_score = 0
      temperature = initial_temperature
      current_solution = np.copy(chord)
      current_score = chord_scorer.score_chord(current_solution, tolerance=tolerance)
      while temperature > 1 and attempts < max_attempts and same_score < max_same_score:
            new_solution = chord.copy()
            for inx in [(0,3),[1,3], [2,3]]: # only allow changes to the 4th note in the chord
                  interval = np.array([new_solution[inx[0]], new_solution[inx[1]]]) # interval to optimize
                  logging.info(f'{inx}: {interval = }')
                  interval_indices, cent_moves = low_number_ratios.select_ratios(interval, tolerance)
                  choose_from = np.min([len(interval_indices), max_intervals]) # how many indices are there to choose from?
                  logging.info(f'back from select_ratios. {interval_indices = }, {cent_moves = }, {choose_from = }')
                  if choose_from > 1:
                        if temperature  < initial_temperature * elbow_percent: # if more than x percent through narrow the search
                        # if there are some alternatives, pick one. this one favors the best ones more than the worse ones
                              suggested_inx = rng.choice(np.arange(choose_from), p=_choose_probabilities(choose_from,r=r_value))
                        else: 
                              suggested_inx = rng.choice(np.arange(choose_from)) # don't favor the first ones.
                        # I need to sometimes do this and sometimes do the other, based on the temperature
                  else:
                        suggested_inx = 0
                  logging.info(f'back from select_ratios: {suggested_inx = }, {attempts = }, {temperature = }') 
                  suggested_interval = tonal_diamond[interval_indices[suggested_inx], 1] * cent_moves # go up or down. 
                  logging.info(f'back from select_ratios: {suggested_interval = }')
                  new_solution[inx[1]] = (interval[0] + suggested_interval) % 1200 
            new_score = chord_scorer.score_chord(new_solution, tolerance=tolerance)
            logging.info(f'{new_solution = }, {new_score = }, {attempts = }, {temperature = }')
            if new_score < current_score or np.random.rand()  < np.exp((current_score - new_score) / temperature):
                  if current_score == new_score: # why bother saving a new score if it's the same?
                        same_score += 1 
                  else:
                        same_score = 0
                        previous_solution = current_solution.copy()
                        current_solution = new_solution.copy()
                        previous_score = current_score.copy()
                        current_score = new_score
                        # come back here and see if the final transposition is carried out elsewhere. 
                        _, gap, gap_too_big = atu.transpose_top_notes(current_solution, top_notes, chord_num, original_12)
                        if gap_too_big:
                              gaps_too_big += 1
                              logging.info(f'Found a chord that cannot be transposed without changing the midi note. Keep looking')
                              logging.info(f'cent values: {current_solution}, {gap = }, {current_solution + gap = }, {gaps_too_big = }')
                              current_solution = previous_solution.copy()
                              current_score = previous_score.copy()
                              logging.info(f'restoring the prior solution: {current_solution}, {current_score }')
                        else:
                              switches += 1
                              logging.debug(f'Accepting new cents: {current_solution}, score: {current_score} appended to the lists, {switches = }, {gaps_too_big = }')
            else: logging.debug(f'did not accept. cool and loop. {temperature = }')
            # Cool down the system
            temperature *= cooling_rate # as it cools, choose fewer random values and more optimal ones
            attempts += 1
      if temperature > 1: logging.info(f'reached {attempts = } out of {max_attempts = }') # if temperature never reached less than 1, we need to increase max_attempts
      logging.info(f'End tune_chord_sim_anneal. {same_score = }, {switches = }, {gaps_too_big = }, cents: {current_solution}, score: {current_score}')
      if same_score >= max_same_score: 
            logging.info(f'bailed out of tune_chord_sim_anneal when {same_score = } >= {max_same_score = }')
      return current_solution, current_score

def show_score_of_top_notes(version, numpy_dir, tolerance):
      # create a top_notes based on the cent values read in from numpy array stored on disk. This is the way I was previously building the top_notes array.
      # I wasn't happy with the result. 
      numpy_dir = os.path.join('Archive',f'tolerance-{tolerance}')
      chorale_in_cents, top_notes, chorale, root, mode, keys = atu.load_chorale_in_cents(version, numpy_dir)
      
      total_scores = 0
      print(f'\n{version = }, {keys[root]} {mode}, {tolerance = }, {numpy_dir = }')
      if top_notes[1][0] == top_notes[0][0] * 100 and top_notes[1][1] == top_notes[0][1] * 100:
            fabricated_top_notes = True 
      else:
            fabricated_top_notes = False
      raw_weights = np.array([1 / np.log2(2 + i) for i in range(top_notes.shape[1] )])
      normalized_weights = (raw_weights - raw_weights[-1]) / (raw_weights[0] - raw_weights[-1]) * (1.0 - 0.1) + 0.1
            
      chorale_in_cents = chorale_in_cents.T.flatten()
      # Count frequency of each cent value
      cent_counts = Counter(chorale_in_cents)
      # Group cent values by their rounded MIDI pitch class
      midi_to_cents = defaultdict(list)
      midi_total_counts = defaultdict(int)
      for cent in chorale_in_cents:
            midi = int(round(cent / 100)) % 12
            midi_to_cents[midi].append(cent)
            midi_total_counts[midi] += cent_counts[cent]
      # Sort MIDI pitch classes by total frequency
      sorted_midi = sorted(midi_total_counts.items(), key=lambda x: -x[1])
      sorted_midi_classes = [midi for midi, _ in sorted_midi]
      # Fill in missing MIDI classes to ensure all 12 are present
      for midi in range(12):
            if midi not in sorted_midi_classes:
                  sorted_midi_classes.append(midi)
      # For each MIDI class, pick the most frequent cent value or default
      top_midi = []
      top_cent = []
      for midi in sorted_midi_classes[:12]:
            top_midi.append(midi)
            if midi_to_cents[midi]:
                  most_common_cent = Counter(midi_to_cents[midi]).most_common(1)[0][0]
                  top_cent.append(most_common_cent)
            else:
                  top_cent.append(midi * 100)  # Default cent value
      top_notes = np.vstack([np.array(top_midi), np.array(top_cent)])
      if fabricated_top_notes:
            print(f'created top_notes from common midi values')
      else:
            print(f'Created top_notes from {numpy_dir}/{version}-cents.npy')
      print('midi values: ', *top_notes[0],sep='\t')
      print('cent values: ', *top_notes[1],sep='\t')
      for i in range(len(top_notes[0]) - 3):
            chord = np.array([top_notes[1][j] for j in range(i, i + 4)])
            score = chord_scorer.score_chord(chord, tolerance=tolerance) 
            weighted_score = score * normalized_weights[i]
            print(f'{i}: {chord = }, {round(weighted_score,1) = }')
            total_scores += weighted_score # make the scores of the high priority notes count more
      if fabricated_top_notes:
            print(f'score from top_notes created from fabricated array: {round(total_scores,2)}')      
      else:
            print(f'score from top_notes created from cent array on disk: {round(total_scores,2)}')
      return chorale_in_cents, top_notes, chorale

# Start with a top_notes array based on the how many times the midi value (0-11) in used the midi array
# The goal is to assign ideal values to the cents for those top_notes. 
# Amy routine that uses those top_notes will be able to transpose chords so that the highest priority notes
# end up on the values in top_notes. 
# Choose values that uses small number ratios for the first four, 0,1,2,3.
# For the next four (1,2,3,4) choose one that has small number ratios with the previous three. 
# Don't change any of the first four. 
# Just pick the next cent value based on the smallest number ratios that have the lowest score
# scores are determined by converting the cent values into ratios, and summing the numerator and denominator of all six intervals in a four-note chord. 
# Proceed in this manner until you reach the last note in top_notes. Then stop. Use these as the permanent top_notes. 
# If you change tolerances, then new values will be saved in the corresponding directory in Archive
def make_top_notes(tolerances, versions, tonal_diamond):
      tonal_diamond = atu.build_tonal_diamond(limit_max)
      # a class in atu. It returns lists of valid ratios.
      dmu.start_logger('test.log',log_level = 'info')
      print(f'{tolerances = }, {versions = }, {limit_max = }')
      for tolerance in tolerances:
            for version in versions:
                  print(f'{tolerance, version = }')
                  numpy_dir = os.path.join('Archive', f'tolerance-{tolerance}')
                  
                  _, top_notes, chorale = show_score_of_top_notes(version, numpy_dir, tolerance)

                  # now create a top_notes array based on starting from the midi values read in from the raw midi file, 
                  # convert the midi values to cent values using midi_value * 100. 
                  # take the notes in the 12 midi and cent values 4 at a time, in order (0,1,2,3) then (1,2,3,4) then (2,3,4,5) and so on.
                  # Use simulated_annealing to choose the optimum cent values for those 4-note chords assembled from the top_note midi values
                  # for all combinations other than the first, (0,1,2,3), lock down the first three notes and only allow changes to (0,3), (1,3), or (2,3)
                  # build a top_notes array from those optimized chords, after 10 runs through the simulated annealing, taking the best of the 10. 
                  
                  values, counts = np.unique(chorale % 12, return_counts=True)
                  total_scores = 0
                  raw_weights = np.array([1 / np.log2(2 + i) for i in range(top_notes.shape[1] )])
                  normalized_weights = (raw_weights - raw_weights[-1]) / (raw_weights[0] - raw_weights[-1]) * (1.0 - 0.1) + 0.1
                  print(f'normalized_weights: {[round(weight,2) for weight in normalized_weights]}')
                  # Initialize full count array with zeros
                  full_counts = np.zeros(12, dtype=int)
                  # Populate known counts
                  full_counts[values] = counts
                  # Now sort by descending frequency
                  sorted_indices = np.argsort(full_counts)[::-1]
                  sorted_values = np.arange(12)[sorted_indices]
                  sorted_counts = full_counts[sorted_indices]
                  # Optional: zip them together
                  sorted_value_counts = list(zip(sorted_values, sorted_counts))
                  # print(f'{values.shape = }, {values = }\n{counts.shape = }, {counts = }\n{sorted_indices.shape = }, {sorted_indices = }')
                  # print(f'{sorted_values = }\n{sorted_counts = }')
                  top_notes = np.array(list(zip(sorted_values, np.zeros_like(sorted_counts)))).T
                  top_notes[1] = top_notes[0] * 100
                  repeats = 0
                  best_score_repeats = 0
                  prev_notes = np.zeros_like(top_notes)
                  prev_scores = 9999
                  saved_best_score = 9999
                  raw_weights = np.array([1 / np.log2(2 + i) for i in range(top_notes.shape[1] )])
                  total_scores = 0
                  while True:
                        total_scores = 0
                        repeats += 1
                        for i in range(top_notes.shape[1] - 3):
                              chord = np.array([top_notes[1][j] for j in range(i, i + 4)])
                              if i == 0:
                                    # print(f'About to call tune_chord_sim_anneal with {i, chord = }')
                                    cent_values, score = tune_chord_sim_anneal(chord, tonal_diamond, top_notes, i, chord, spread=5)
                              else:
                                    # print(f'about to call add_one_more_note with {i, chord = }')
                                    cent_values, score = add_one_more_note(chord, tonal_diamond, top_notes, i, chord, spread=5)
                              # print(f'{i}: {chord = }, {cent_values, score = }')
                              top_notes[1][i: i+4] = cent_values
                              weighted_score = score * normalized_weights[i]
                              total_scores += weighted_score # make the scores of the high priority notes count more
                        # print(f'current score: {round(total_scores,2)}, best so far: {round(prev_scores,2)}')
                        if total_scores < prev_scores:
                              print(f'new lowest score: {round(total_scores,2)}, {repeats = }')
                              prev_scores = total_scores
                              saved_best_score = total_scores
                              best_score_repeats = i
                              saved_top_notes = top_notes.copy()
                        prev_notes = top_notes.copy()
                        if repeats > 10: break
                        
                  print(f'{repeats = }, Saved best: {round(saved_best_score,2)}, found after {best_score_repeats} repeats')
                  print(f'final results:')
                  
                  print('midi values: ', *saved_top_notes[0],sep='\t')
                  print('cent values: ', *saved_top_notes[1],sep='\t')

                  output_file_name = os.path.join(numpy_dir, f'{version}top-notes.npy')
                  print(f'{output_file_name = }')
                  np.save(output_file_name, saved_top_notes)
            


# Mainline
#############################
#############################
#### Simulated Annealing ####
#############################
#############################
if __name__ == '__main__':
      import logging, os, sys, time, argparse
      import numpy as np

      from importlib import reload
      from collections import Counter, defaultdict

      user = 'prent'
      base_dir = os.path.join('/home', user, 'Dropbox') 
      numpy_dir = os.path.join(base_dir, 'Tutorials', 'TonicNet')
      diamond_dir = os.path.join(base_dir, 'Tutorials', 'Diamond_Music')
      np.set_printoptions(legacy='1.25')
      sys.path.insert(0, numpy_dir )
      sys.path.insert(0, diamond_dir) 
      
      import diamond_music_utils as dmu
      import adaptive_tuning_util as atu 
      from itertools import count, combinations, permutations
      dmu.start_logger('build-top-notes.log',log_level = 'info') # how to modify this so that it only prints to the log and not in the notebook.
      logging.info(f'{numpy_dir = }, {diamond_dir = }')
      import adaptive_tuning_util as atu 
      rng = np.random.default_rng()
      
      parser = argparse.ArgumentParser(description="Process some named arguments.")
      
      parser.add_argument("--limit_max", type=int, required=False, help="tonality diamond limit. Default is 31", default=31)
      parser.add_argument("--tolerances", nargs="+", type=int, required=False, help="How many cents are close enough. Default is 3", default=[1])
      parser.add_argument("versions", nargs="+", type=str, help="Names of chorales to process (e.g., bwv256 bwv257)")
      
      args = parser.parse_args()
      versions = args.versions
      # Access the arguments
      limit_max = args.limit_max 
      tolerances = args.tolerances
      print(f'{tolerances = }, {versions = }, {limit_max = }')
      tonal_diamond = atu.build_tonal_diamond(limit_max)
      chord_scorer = atu.ChordScorer(tonal_diamond)
      low_number_ratios = atu.LowNumberRatioIntervals(tonal_diamond) 
      make_top_notes(tolerances, versions, tonal_diamond) # tolerances, versions, limit_max=17