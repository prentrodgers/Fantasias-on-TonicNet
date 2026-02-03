#!/usr/bin/env python
# coding: utf-8
# # This function and the pitch_in_scale function were copied from the muspy library source code
def _get_scale(root, mode):
      if mode == "major":
            c_scale = np.array([1, 0, 1, 0, 1, 1, 0, 1, 0, 1, 0, 1], bool)
      elif mode == "minor":
            c_scale = np.array([1, 0, 1, 1, 0, 1, 0, 1, 1, 0, 1, 0], bool)
      else:
            raise ValueError("`mode` must be either 'major' or 'minor'.")
      return np.roll(c_scale, root)

def pitch_in_scale(chord, root, mode):
      scale = _get_scale(root, mode.lower())
      note_count = 0
      in_scale_count = 0
      for note in chord:
            note_count += 1
            if scale[note % 12]:
                  in_scale_count += 1
      if note_count < 1:
            return math.nan
      return in_scale_count / note_count

def get_keysig(root, mode):
            #               ['C♮','C♯','D♮','D♯','E♮','F♮','F♯','G♮','G♯','A♮','A♯','B♮']
      major_keys =  np.array([[0,   0,   2,   0,   4,   0,   6,   1,   0,   3,   0,   5 ],  # sharps
                              [0,   5,   0,   3,   0,   1,   6,   0,   4,   0,   2,   0 ]])  # flats
      minor_keys =  np.array([[0,   4,   0,   6,   1,   0,   3,   0,   5,   0,   0,   2 ],  # sharps
                              [3,   0,   1,   6,   0,   4,   0,   2,   0,   0,   5,   0 ]])  # flats
      if mode == 'major':
            accidentals = np.array([major_keys[0][root],major_keys[1][root]])
      elif mode == 'minor':
            accidentals = np.array([minor_keys[0][root],minor_keys[1][root]])
      return np.max(accidentals), np.argmax(accidentals) # how many sharps or flats, flats set to true if it should be flats instead of sharps


# this transformed this function to just report. I've decided to run a notebook that creates top_notes independently of generating cents
def save_top_note_array_v4(cent_values, version, local_numpy_dir):
      return 

# this was created during a session with edge copilot. Took a number of times, but it was a much better function than I could create.
def save_top_note_array_v3(cent_values, version, local_numpy_dir):
      # Flatten the cent values array
      cent_array = cent_values.T.flatten()
      # Count frequency of each cent value
      cent_counts = Counter(cent_array)
      # Group cent values by their rounded MIDI pitch class
      midi_to_cents = defaultdict(list)
      midi_total_counts = defaultdict(int)
      for cent in cent_array:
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
      
      logging.debug(f'in save_top_note_array_v3.\n{top_notes[0] = }\n{top_notes[1] = }')
      path_to_output = os.path.join(local_numpy_dir, f'{version}top-notes')
      try:
            np.save(path_to_output, top_notes) # saved under the name bwv263top-notes.npy 
      except OSError:
            logging.info(f'Trouble saving  {path_to_output}. Failed to save the {top_notes.shape = } file')
            return False
      logging.info(f'after saving top_notes to {path_to_output}')
      print('note names:', *[keys[note] for note in top_notes[0]], sep='\t')
      print('midi notes: ', *[note for note in top_notes[0]], sep='\t')
      print('cent values: ', *[cent_value for cent_value in top_notes[1]], sep='\t')
      logging.info(f'midi notes: {[note for note in top_notes[0]]}')
      logging.info(f'note names: {[keys[note] for note in top_notes[0]]}')
      logging.info(f'cent values: {[cent_value for cent_value in top_notes[1]]}')
      return top_notes

# save the full top_notes_dictionary value with all 12 notes. Or as many as are needed.
# value and counts come out of the print_interval_cents_report function
# this could be improved. If two midi notes have two different cent values close together, 
# you should combine their counts and move them up based on the combined counts. Sounds complicated. I never did that. 
# this is no obsolete, since I replaced it with save_top_note_array_v3 above. This one is hopelessly screwed up. It worked until around 8/1/25.
def save_top_note_array_v2(chorale_in_cents, version, local_numpy_dir):
      logging.info(f'in save_top_note_array_v2. {chorale_in_cents.shape = }')
      midi_values = np.ones((12), dtype = int) * 13 # initialize with unrealistic values
      cent_values = np.ones((12), dtype = int) * 1300
      
      value, counts = np.unique(chorale_in_cents.T, return_counts = True)
      # return the most referenced values by count in the whole chorale
      for inx, v, c in zip(count(0,1), value[np.argsort(counts,axis=0)[::-1]], counts[np.argsort(counts, axis=0)[::-1]]):
            if round(v / 100, 0) % 12 in midi_values:
                  logging.debug(f'already found midi note number {int(round(v / 100,0) % 12)} with higher frequency')
            else:
                  midi_values[inx] = int(round(v / 100,0)) % 12
                  cent_values[inx] = v
                  logging.debug(f'found notes that round to midi value # {inx = }, {midi_values[inx] = }, {cent_values[inx] = }')
      logging.info(f'in save_top_note_array_v2. Assigned the initial top_notes based on (value, counts) out of chorale_in_cents.')
      logging.info(f'{midi_values = }')
      logging.info(f'{cent_values = }')
      logging.info(f'which ones have yet to be assigned. ')
      for inx in np.arange(12):
            if midi_values[inx] > 12:
                  logging.info(f'before assignment: {inx}: {midi_values[inx] = }, {cent_values[inx] = }')
                  midi_values[inx] = cent_values[inx] # what should this be? It depends on which value has not been already assigned. 
                  cent_values[inx] = inx * 100 # fill it with the 12 TET cent value for now
                  logging.info(f'after assignment: {inx}: {midi_values[inx] = }, {cent_values[inx] = }')
      top_notes = np.array([midi_values, cent_values]) # build the top_notes
      logging.info(f'in save_top_note_array_v2.\n{top_notes[0] = }\n{top_notes[1] = }')
      path_to_output = os.path.join(local_numpy_dir, f'{version}top-notes')
      try:
            np.save(path_to_output, top_notes) # saved under the name bwv263top-notes.npy 
      except OSError:
            logging.info(f'Trouble saving  {path_to_output}. Failed to save the {top_notes.shape = } file')
            return False
      logging.info(f'after saving top_notes to {path_to_output}')
      print('note names:', *[keys[note] for note in top_notes[0]], sep='\t')
      print('midi notes: ', *[note for note in top_notes[0]], sep='\t')
      print('cent values: ', *[cent_value for cent_value in top_notes[1]], sep='\t')
      logging.info(f'midi notes: {[note for note in top_notes[0]]}')
      logging.info(f'note names: {[keys[note] for note in top_notes[0]]}')
      logging.info(f'cent values: {[cent_value for cent_value in top_notes[1]]}')
      return top_notes


def print_cache_report():
      cs_hits = chord_scorer.hits 
      cs_misses = chord_scorer.misses 
      cs_percent = 0
      print(f'{cs_hits = }, {cs_misses = }')
      if cs_hits > 0:
            cs_percent = round(cs_hits / (cs_hits + cs_misses) * 100, 2)
      
      ln_percent = 0
      ln_hits = low_number_ratios.hits 
      ln_misses = low_number_ratios.misses 
      print(f'{ln_hits = }, {ln_misses = }')
      if ln_hits > 0: 
            ln_percent = round(ln_hits / (ln_hits + ln_misses) * 100, 2)
      print(f'chord scoring function stats: {cs_hits = }, {cs_misses = }, {cs_percent}% cache hits')
      print(f'interval scoring function stats: {ln_hits = }, {ln_misses = }, {ln_percent}% cache hits')
      return cs_percent, ln_percent

def find_cent_value_prev_target(pitch_class_target, pitch_class_chord_prev, cent_value_chord_prev, chord_num):
      mask = pitch_class_chord_prev == pitch_class_target
      if np.any(mask):
            cent_value_targets = np.unique(cent_value_chord_prev[mask])
            logging.debug(
                  f'chord#: {chord_num} found previous cents for pitch class {pitch_class_target}: '
                  f'{cent_value_targets.tolist()}'
            )
            return cent_value_targets.tolist()
      logging.debug(
            f'chord#: {chord_num} no previous cents for pitch class {pitch_class_target}, '
            f'{pitch_class_chord_prev = }'
      )
      return []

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
      
# this is a simulated annealing method. Best results so far by a small amount
# provide a list of probabilities that favors the first elements of the array 
# r varies from near zero to 1.0.
# the higher the r value, the more uniform the distribution 
# for low values of r (0.1) the standard deviation is 8.4, meaning a wide distribution
# for high values of r (0.75) the standard deviation is 3.4 
# for value of 1.0, the standard deviation is 1      
def tune_chord_sim_anneal(chord, prev_chord_cents, tonal_diamond, top_notes, chord_num, original_12,\
      tolerance=1, initial_temperature=2.5, cooling_rate=0.999, max_attempts=1000, max_intervals = 15,\
      r_value=0.3, elbow_percent = 0.5, max_same_score = 100, spread=7, perm=False):
      
      logging.info(f'chord#: {chord_num} Starting tune_chord_sim_anneal. looking at: , {chord = }, {original_12 % 12 = }, {prev_chord_cents = }')
      chord, inverse = atu.perturb(chord, spread=spread) # randomize the arriving chord to always start at a different value for the 4 notes
      # we now have, in some cases, a chord that contains only 1,2, 3, or 4 notes, since we have only unique values here.
      chord_size = chord.shape[0]
      current_solution = np.copy(chord)
      current_score = chord_scorer.score_chord(current_solution[inverse], tolerance=tolerance)
      temperature = initial_temperature
      attempts = 0
      switches = 0
      same_score = 0
      while temperature > 0.05 and attempts < max_attempts and same_score < max_same_score:
            # Generate a new solution by making a random change to the current solution
            new_solution = np.copy(current_solution)
            pitch_class_chord = atu.pitch_class_from_cents(current_solution)
            pitch_class_chord_prev = atu.pitch_class_from_cents(prev_chord_cents) 
            iterator_fn = permutations if perm else combinations
            for inx in iterator_fn(np.arange(chord_size, dtype=int), 2):
                  interval = np.array([new_solution[inx[0]], new_solution[inx[1]]]) # interval to optimize
                  logging.debug(f'In tune_chord_sim_anneal.{inx = }, {interval = }')
                  pitch_class_interval = np.array([pitch_class_chord[inx[0]], pitch_class_chord[inx[1]]]) # an integer representing the number of pitch class steps in this interval.
                  pitch_class_target = pitch_class_chord[inx[1]]
                  cent_value_target = find_cent_value_prev_target(pitch_class_target, pitch_class_chord_prev, prev_chord_cents, chord_num)
                  
                  interval_indices, cent_moves = low_number_ratios.select_ratios(interval, cent_value_target, tolerance)
                  choose_from = np.min([len(interval_indices), max_intervals]) # limit the number of intervals to choose from
                  
                  logging.debug(f'back from select_ratios. {interval = }, {interval_indices = }, {cent_moves = }, {choose_from = }')
                  if choose_from > 1:
                        if temperature < initial_temperature * elbow_percent: # if more than x percent completed, then narrow the search
                        # if there are some alternatives, pick one. this one favors the best ones more than the worse ones
                              suggested_inx = rng.choice(np.arange(choose_from), p=_choose_probabilities(choose_from,r=r_value))
                        else: 
                              suggested_inx = rng.choice(np.arange(choose_from)) # don't favor the first ones.
                        # I need to sometimes do this and sometimes do the other, based on the temperature
                  else:
                        suggested_inx = 0
                  logging.debug(f'back from select_ratios. {suggested_inx = }') 
                  if len(interval_indices) > 0:      
                        suggested_interval = tonal_diamond[interval_indices[suggested_inx], 1] * cent_moves # go up or down. 
                        logging.debug(f'back from select_ratios. {suggested_interval = }')
                        new_solution[inx[1]] = (interval[0] + suggested_interval) % 1200 
                  else:
                        logging.info(f'No interval indices found for {interval = }, {cent_value_target = }')
                        
            new_score = chord_scorer.score_chord(new_solution[inverse], tolerance=tolerance) # score the uncompressed chord
            logging.debug(f'About to decide if we should accept {new_solution = }, {new_score = }') 
            # Calculate the acceptance probability
            if new_score < current_score or np.random.rand() < np.exp((current_score - new_score) / temperature):
                  if current_score == new_score: # why bother saving a new score if it's the same?
                        same_score += 1 # if you keep getting the same score many times, bail out.
                  else:
                        same_score = 0
                        current_solution = new_solution.copy()
                        current_score = new_score
                        # 12/9/25 I need to get rid of this check. I already do it earlier in the interval selection process. I know it can be transposed, so don't check again. 
                        logging.info(f'Accepting new cents: {current_solution}, score: {current_score}')
            else: logging.debug(f'did not accept. cool and loop. {temperature = }')
            # Cool down the system
            temperature *= cooling_rate # as it cools, choose fewer random values and more optimal ones
            attempts += 1
            if same_score > max_same_score:
                  logging.info(f'breaking out of simulated anneling loop because {same_score = } > {max_same_score = }')
                  break
      if temperature > 1: logging.info(f'reached {attempts = } out of {max_attempts = }') # if temperature never reached less than 1, we need to increase max_attempts
      if current_solution.shape[0] < 4:
            logging.debug(f'At the bottom of tune_chord_sim_anneal. Not yet decompressed: {current_solution.shape = }, {atu.format_chord(current_solution,4)}')
            current_solution = current_solution[inverse] # decompress the chord here. 
            logging.debug(f'After decompress:  {current_solution.shape = }, {atu.format_chord(current_solution,4)}')
      logging.info(f'End tune_chord_sim_anneal. {same_score = }, {switches = }, cents: {current_solution}, score: {current_score}, {temperature = }, after attempts: {attempts}')
      if same_score >= max_same_score: 
            logging.debug(f'bailed out of tune_chord_sim_anneal when {same_score = } >= {max_same_score = }')
      logging.debug(f'Ending tune_chord_sim_anneal. {atu.format_chord(current_solution,4)}')
      return current_solution, current_score


def roll_and_tune(chord, prev_chord, tonal_diamond, top_notes, chord_num, original_12, cooling_rate,\
      initial_temperature, max_attempts, max_intervals, r_value, rolls, tolerance, elbow_percent,\
      min_repeats, max_same_score, spread, perm=False):
      #                                                  ^--- new   ^--- new       ^--- new     ^--- n          ^--- new
      # I have introduced two new variables: min_repeats and max_same_score. They both permit early stopping.
      # max_same_score is used in tune_chord_sim_anneal and min_repeats is used in roll_and_tune.
      # useful values for these are max_same_score=10; min_repeats=7; 
      # You will need to update upstream functions to include these variables
      logging.debug(f'In roll_and_tune. chord #: {chord_num}, chord: {chord}, prev_chord: {prev_chord}, {tolerance = }, {rolls = }, {min_repeats = }, {max_same_score = }')
      temp_cent = np.zeros([rolls, 4], dtype=int)
      temp_score = np.zeros(rolls, dtype=int)
      found_min_repeats = False
      seen_score = {} 
      for roll_num in np.arange(rolls):
            # here is where you need to decompress the chords coming out of tune_chord_sim_anneal. 1,2,3 sized chords need to be expanded
            temp_cent[roll_num], temp_score[roll_num] = tune_chord_sim_anneal(chord, prev_chord, tonal_diamond,\
                  top_notes, chord_num, original_12, tolerance=tolerance,\
                  initial_temperature=initial_temperature, cooling_rate=cooling_rate,\
                  max_attempts=max_attempts, max_intervals=max_intervals, r_value=r_value,\
                  elbow_percent=elbow_percent, max_same_score=max_same_score, spread=spread, perm=perm)   
            best_temp_score_inx = np.argmin(temp_score[:roll_num + 1]) # keep track of the best so far. 
            # It's initialized with zeros, so you need to exclude the zero array elements from the argmin calc.
            # check to make sure this will actually work after it is transposed
            
            if best_temp_score_inx == roll_num: # send the first sighting to the log file
                  logging.debug(f'{chord_num}, {roll_num}: cent value: {temp_cent[roll_num]}, score: {temp_score[roll_num]}, best roll_num: {best_temp_score_inx}')
            else: # only print the best so far, otherwise send them to debug stream
                  logging.debug(f'{chord_num} - {roll_num}: cent value: {temp_cent[roll_num]}, score: {temp_score[roll_num]}, best roll_num: {best_temp_score_inx}')
            if temp_score[roll_num] in seen_score:
                  seen_score[temp_score[roll_num]] += 1
            else:
                  seen_score[temp_score[roll_num]] = 1

            if seen_score[temp_score[roll_num]] > min_repeats and temp_score[roll_num] == temp_score[best_temp_score_inx]:
                  logging.debug(f'Found {min_repeats} chords with the same best scores after {roll_num + 1} rolls. Bail.')
                  # check to see if this chord will cause a change of midi value
                  
                  found_min_repeats = True
                  break
            elif seen_score[temp_score[roll_num]] > 1 and temp_score[roll_num] == temp_score[best_temp_score_inx]:
                  logging.debug(f'Found 2 chords with the same best scores after {roll_num} rolls. Keep going.')
            chord = np.roll(chord, 1)
            
      if found_min_repeats: logging.debug(f'found best chord after {min_repeats = }')
      else:
            logging.info(f'did not find the same score with {min_repeats = }')
            
      chord = temp_cent[best_temp_score_inx]
      score = temp_score[best_temp_score_inx]
      logging.debug(f'{best_temp_score_inx = }, cents: {chord}, score: {score}, after rolls: {roll_num + 1}')
      logging.debug(f'End roll_and_tune. {chord_num}, chord: {chord}, score: {score}')
      ln_hits, ln_misses = low_number_ratios.return_cache_results()
      cs_hits, cs_misses = chord_scorer.return_cache_results()
      if ln_hits > 0: logging.debug(f'cache stats for interval lookup: {round(100 * (ln_hits / (ln_hits + ln_misses)),2)}% hits')
      if cs_hits > 0: logging.debug(f'cache stats for chord lookup: {round(100 * (cs_hits / (cs_hits + cs_misses)),2)}% hits')
      # I need to just do the rearrangement process here. 
      chord_in_cents, chord_12 = atu.rearrange_notes(chord, original_12) 
      enforced_cents = atu.force_pitch_class_match(chord_in_cents, original_12)
      if not np.array_equal(chord_in_cents, enforced_cents):
            logging.info(f'Adjusted chord {chord_num} cents to preserve pitch classes: before {atu.format_chord(chord_in_cents,4)} after {atu.format_chord(enforced_cents,4)}')
      chord_in_cents = enforced_cents
      chord_12 = np.array([int(round(note / 100,0)) % 12 for note in chord_in_cents])
      logging.info(f'End of roll_and_tune. {chord_num = }, rearanged cents: {atu.format_chord(chord_in_cents,4)} original_12: {atu.format_chord(original_12 % 12,2)}, rearranged chord_12: {atu.format_chord(chord_12,2)}')
      return chord_in_cents, chord_12
      

# # this one needs work before I can use it. 
# def perm_and_tune(chord, tonal_diamond, top_notes, chord_num, original_12,\
#       cooling_rate, initial_temperature, max_attempts, max_intervals, r_value, tolerance, elbow_percent):
      
#       temp_cent = np.zeros([24, 4], dtype=int)
#       temp_score = np.zeros(24, dtype=int)

#       for perm_num, perm in zip(count(0,1), permutations(np.arange(4))):
#             temp_cent[perm_num], temp_score[perm_num] = tune_chord_sim_anneal(chord[[perm]][0], tonal_diamond, top_notes, chord_num, original_12, initial_temperature=initial_temperature, cooling_rate=cooling_rate,\
#             max_attempts=max_attempts, max_intervals=max_intervals, r_value=r_value, tolerance=tolerance, elbow_percent=elbow_percent, perm=perm)
            
#       best_temp_score_inx = np.argmin(temp_score)
#       return temp_cent[best_temp_score_inx], temp_score[best_temp_score_inx]

# parallel using mp.Pool and pool.starmap. This function is called with only the unique chords
def tune_chords_parallel_pool(chord_sequence, chorale, tonal_diamond, top_notes, cooling_rate=0.99,\
      initial_temperature=5.0, max_attempts=10000, max_intervals=15, r_value=0.5, num_cores=4, perm=False,\
      rolls=2, tolerance=1, elbow_percent=0.5, max_same_score=10, min_repeats=7, spread=7):
      logging.debug(f'In tune_chords_parallel_pool. {chord_sequence.shape = }, {chorale.shape = }')
      pool = mp.Pool(processes=num_cores)
      logging.debug(f'Finished call to mp.Pool. {num_cores = }')
      # We create a list of tuples, where each tuple contains the arguments for the roll_and_tune function for a specific chord.
      chord_arguments = [(chord.copy(), tonal_diamond, top_notes, chord_num, original_12, cooling_rate,\
            initial_temperature, max_attempts, max_intervals, r_value, rolls, tolerance, elbow_percent, min_repeats,\
            max_same_score, spread)\
            for chord_num, chord, original_12 in zip(count(0,1), chord_sequence, chorale)]
      if perm:    
            results = pool.starmap(perm_and_tune, chord_arguments)
      else:       
            results = pool.starmap(roll_and_tune, chord_arguments) 
      logging.debug(f'{len(results) = }')
      # At this point the caches have been reset to zero. No idea why. 
      ln_hits, ln_misses = low_number_ratios.return_cache_results()
      cs_hits, cs_misses = chord_scorer.return_cache_results()
      if ln_hits > 0: logging.debug(f'End tune_chords_parallel_pool. cache stats for interval lookup: {round(100 * (ln_hits / (ln_hits + ln_misses)),2)}% hits')
      if cs_hits > 0: logging.debug(f'cache stats for chord lookup: {round(100 * (cs_hits / (cs_hits + cs_misses)),2)}% hits')
      # Close the pool     
      pool.close()
      pool.join()
      return results

def tune_chords_single_thread(chord_sequence, chorale, tonal_diamond, top_notes, cooling_rate=0.99,\
      initial_temperature=5.0, max_attempts=10000, max_intervals=15, r_value=0.5, num_cores=4, perm=False,\
      rolls=2, tolerance=1, elbow_percent=0.5, max_same_score=10, min_repeats=7, spread=7):
      
      tuned_chord_in_cents = np.zeros_like(chord_sequence)
      scores = np.zeros(chord_sequence.shape[0], dtype=float)
      for inx, chord_in_cents, chord_12 in zip(count(0,1), chord_sequence, chorale):
            if inx == 0: prev_chord = np.zeros(4, dtype=int) 
            else: prev_chord = tuned_chord_in_cents[inx - 1] 
            tuned_chord_in_cents[inx], original_12 = roll_and_tune(chord_in_cents, prev_chord,\
                  tonal_diamond, top_notes, inx, chord_12, cooling_rate, initial_temperature, max_attempts,\
                  max_intervals, r_value, rolls, tolerance, elbow_percent, min_repeats, max_same_score, spread, perm=perm)
            scores[inx] = chord_scorer.score_chord(tuned_chord_in_cents[inx], tolerance=tolerance) 
            logging.info(f'In tune_chords_single_thread. chord_num = {inx}: {atu.format_chord(chord_12,2)} -> {atu.format_chord(tuned_chord_in_cents[inx],4)} | score: {scores[inx]}')
      return tuned_chord_in_cents, original_12, scores

# Test if all notes in the cent values round to the same value as the original chorale.
def mismatch_v2(final_chorale_in_cents, final_scores, chorale, tolerance=1):
      logging.debug(f'chord#\tchord_12\tcents/100\tequal?\tcent values\t\tscore')
      prev_chord = np.zeros(4)
      score_average = np.round(np.average([chord_scorer.score_chord(chord, tolerance=tolerance) for chord in final_chorale_in_cents]),1)
      mismatched = 0
      # how can I be printing note values of 12, when the note is % 12?
      logging.info(f'In mismatch_v2. {score_average = }, compared to {round(np.average(final_scores),1) = }, {final_chorale_in_cents.shape = }')
      logging.debug(f'#  original midi round cents values match? cent tuning final result')
      # score doesn't contain the score, it contains the pitch class of the chord_in_cents value. Why?
      for chord_num, chord_in_cents, score, chord_12 in zip(count(0,1), final_chorale_in_cents, final_scores, chorale):
            if np.array_equal(prev_chord, chord_12):
                  pass
            else:
                  if not np.array_equal(np.array([note % 12 for note in chord_12]), np.array([int(round(note / 100, 0)) % 12 for note in chord_in_cents])):
                        mismatched += 1
                        if mismatched == 1:
                              print(f'chord#\tchord_12\tcents/100\tequal?\tcent values\t\tscore')
                        print(f'{chord_num}:\t{atu.format_chord(np.array([note % 12 for note in chord_12]),2)}|\t{atu.format_chord(np.array([int(round(note / 100,0)) % 12 for note in chord_in_cents]),2)}|\t{np.array_equal(np.array([note % 12 for note in chord_12]), np.array([int(round(note / 100,0)) for note in chord_in_cents]))}\t{atu.format_chord(chord_in_cents,4)}\t{score}')
            prev_chord = chord_12.copy()
      if not mismatched:
            logging.debug(f'No chords are mismatched. All good')
      else:
            print(f'found a mismatch between the original midi values and the result of tuning in cents. ')
            logging.info(f'Total {mismatched = }')
      return mismatched


# look for gaps between adjacent chords that share the same pitch classes. They should not be larger than max_gap. 
def check_big_gaps(chorale_in_cents, max_gap=40):
      def build_pc_map(chord_cents):
            pcs = atu.pitch_class_from_cents(chord_cents)
            mapping = defaultdict(list)
            for pc, cents in zip(pcs, chord_cents):
                  mapping[int(pc)].append(float(cents))
            return mapping

      issues = []
      prev_pc_map = None
      prev_chord_idx = None
      header_printed = False

      for chord_idx, chord_in_cents in enumerate(chorale_in_cents):
            chord_in_cents = np.asarray(chord_in_cents, dtype=float)
            if prev_pc_map is not None:
                  curr_pcs = atu.pitch_class_from_cents(chord_in_cents)
                  for pc, curr_cent in zip(curr_pcs, chord_in_cents):
                        prev_cent_list = prev_pc_map.get(int(pc))
                        if not prev_cent_list:
                              continue
                        deltas = [atu.cent_distance_mod_1200(curr_cent, prev_cent) for prev_cent in prev_cent_list]
                        closest_inx = int(np.argmin(deltas))
                        smallest_delta = deltas[closest_inx]
                        if smallest_delta > max_gap:
                              prev_cent = prev_cent_list[closest_inx]
                              issues.append((chord_idx, prev_chord_idx, int(pc), curr_cent, prev_cent, smallest_delta))
                              gap = round(smallest_delta, 2)
                              if not header_printed:
                                    print(f'Chord# | pitch class | cents | chord# | cents | cent gap > {max_gap}')
                                    header_printed = True
                              print(
                                    f'{chord_idx:6d} | {int(pc):11d} | {int(round(curr_cent)):5d} | '
                                    f'{prev_chord_idx:6d} | {int(round(prev_cent)):5d} | {gap:>8}'
                              )
                              logging.warning(
                                    f'Chord {chord_idx} pitch class {int(pc)} exceeded max_gap: '
                                    f'{curr_cent}¢ vs {prev_cent}¢ from chord {prev_chord_idx} (gap {gap}¢)'
                              )

            prev_pc_map = build_pc_map(chord_in_cents)
            prev_chord_idx = chord_idx

      if issues:
            logging.info(f'check_big_gaps found {len(issues)} pitch-class gaps greater than {max_gap} cents.')
            return False

      logging.info('check_big_gaps: no pitch-class gaps exceeded the configured threshold')
      return True


def _max_pitch_class_gap(prev_chord_cents, curr_chord_cents):
      if prev_chord_cents is None:
            return 0.0, None, None, None, None

      prev_map = defaultdict(list)
      for pc, cents in zip(atu.pitch_class_from_cents(prev_chord_cents), prev_chord_cents):
            prev_map[int(pc)].append(float(cents))

      worst_gap = 0.0
      worst_pc = None
      worst_curr = None
      worst_prev = None
      worst_idx = None

      for idx, (pc, cents) in enumerate(zip(atu.pitch_class_from_cents(curr_chord_cents), curr_chord_cents)):
            pc = int(pc)
            prev_list = prev_map.get(pc)
            if not prev_list:
                  continue
            deltas = [atu.cent_distance_mod_1200(cents, prev_cent) for prev_cent in prev_list]
            min_gap = float(np.min(deltas))
            if min_gap > worst_gap:
                  worst_gap = min_gap
                  worst_pc = pc
                  worst_curr = float(cents)
                  worst_prev = float(prev_list[int(np.argmin(deltas))])
                  worst_idx = idx

      return worst_gap, worst_pc, worst_curr, worst_prev, worst_idx


def enforce_pitch_class_continuity(
      tuned_cents,
      chorale_in_cents,
      chorale,
      tonal_diamond,
      top_notes,
      cooling_rate,
      initial_temperature,
      max_attempts,
      max_intervals,
      r_value,
      rolls,
      tolerance,
      elbow_percent,
      min_repeats,
      max_same_score,
      spread,
      perm,
      max_gap,
      retry_limit=2,
      chord_seed_source=None,
):
      adjusted = np.array(tuned_cents, dtype=float, copy=True)
      if chord_seed_source is None:
            chord_inputs = np.array(chorale_in_cents.T, dtype=float, copy=True)
      else:
            chord_inputs = np.array(chord_seed_source, dtype=float, copy=True)
      chord_midis = chorale.T
      fixes = 0

      for chord_idx in range(1, adjusted.shape[0]):
            prev_chord = adjusted[chord_idx - 1]
            curr_chord = adjusted[chord_idx]
            gap_value, pc, curr_cent, prev_cent, voice_idx = _max_pitch_class_gap(prev_chord, curr_chord)
            if gap_value <= max_gap:
                  continue

            logging.info(
                  f'chord {chord_idx}: pitch class {pc} gap {round(gap_value,1)} exceeds max_gap {max_gap}. Retuning with context.'
            )
            retries = 0
            while gap_value > max_gap and retries < retry_limit:
                  retries += 1
                  fixes += 1
                  chord_seed = chord_inputs[chord_idx].copy()
                  original_12 = chord_midis[chord_idx].copy()
                  retuned, _ = roll_and_tune(
                        chord_seed,
                        prev_chord,
                        tonal_diamond,
                        top_notes,
                        chord_idx,
                        original_12,
                        cooling_rate,
                        initial_temperature,
                        max_attempts,
                        max_intervals,
                        r_value,
                        rolls,
                        tolerance,
                        elbow_percent,
                        min_repeats,
                        max_same_score,
                        spread,
                        perm=perm,
                  )
                  adjusted[chord_idx] = retuned
                  curr_chord = retuned
                  gap_value, pc, curr_cent, prev_cent, voice_idx = _max_pitch_class_gap(prev_chord, curr_chord)

            if gap_value > max_gap:
                  uniform_shift_applied = False
                  if voice_idx is not None and prev_cent is not None:
                        delta = curr_cent - prev_cent
                        direction = 1 if delta >= 0 else -1
                        target_cent = prev_cent + direction * max_gap
                        shift_value = target_cent - curr_cent
                        if abs(shift_value) > 0.1:
                              logging.info(
                                    f'Applying uniform shift of {round(shift_value,1)} cents to chord {chord_idx} '
                                    f'to reduce pitch-class gap for PC {pc}.'
                              )
                              adjusted[chord_idx] = (curr_chord + shift_value + 1200) % 1200
                              curr_chord = adjusted[chord_idx]
                              gap_value, pc, curr_cent, prev_cent, voice_idx = _max_pitch_class_gap(prev_chord, curr_chord)
                              uniform_shift_applied = True

                  if gap_value > max_gap:
                        logging.warning(
                              f'chord {chord_idx}: Unable to reduce pitch class gap below {max_gap} cents '
                              f'(remaining gap {round(gap_value,1)}).'
                        )
                        if voice_idx is not None and prev_cent is not None:
                              logging.info(
                                    f'Forcing continuity by snapping voice {voice_idx} (PC {pc}) '
                                    f'to previous cent value {round(prev_cent,1)}.'
                              )
                              adjusted[chord_idx, voice_idx] = prev_cent
                              curr_chord = adjusted[chord_idx]
                              gap_value, pc, curr_cent, prev_cent, voice_idx = _max_pitch_class_gap(prev_chord, curr_chord)
      if fixes:
            logging.info(f'Continuity enforcement retuned {fixes} chord(s) to honor max_gap = {max_gap}.')
      else:
            logging.info('Continuity enforcement found no violations after initial tuning.')
      return adjusted


def chorale_to_wave_v4(version, tonal_diamond, include_list=None, save_chorale_in_cents=True, num_cores=4,\
            tolerance=1, initial_temperature=1000.0, cooling_rate=0.995, max_attempts=1_500,\
            max_intervals = 15, r_value=0.3, perm=False, print_intervals=False, initial_chords_tempered=True,\
            print_simple_report=True, rolls=2, elbow_percent=0.5, max_same_score=10, min_repeats=7,\
            spread=6, use_werck_top_notes=False, use_12TET_top_notes=False, max_gap=40):
      
      # Load the chorale, the chorale_in_cents, top_notes, and some metadata about the chorale
      if not include_list: include_list = []
      local_numpy_dir = os.path.join(numpy_dir, 'Archive', f'tolerance-{tolerance}')
      # '/home/prent/Dropbox/Tutorials/TonicNet/tolerance-2/bwv259top-notes.npy'
      chorale_in_cents, top_notes, chorale, root, mode, keys = atu.load_chorale_in_cents(version, local_numpy_dir)
      print(f'key: {keys[root]} {mode}, number of chords: {chorale_in_cents.shape[1]}')
      if use_werck_top_notes: # bwv253-w-top_notes.npy
            input_file_name = os.path.join(local_numpy_dir, f'{version}-w-top_notes.npy')
      elif use_12TET_top_notes: # bwv253-12tet-top_notes.npy
            input_file_name = os.path.join(local_numpy_dir, f'{version}-12tet-top_notes.npy')      
      else: # bwv253top-notes.npy
            input_file_name = os.path.join(local_numpy_dir, f'{version}top-notes.npy')
      
      top_notes = np.load(input_file_name)
      print(f'loaded data from {input_file_name}')
      logging.info(f'after reading in top_notes from {input_file_name}')
                        
      logging.info(f'After reading in the cent values from {local_numpy_dir}/{version}-cents.npy)')
      print('      index: ', *np.arange(12),sep='\t')
      print('midi values: ', *top_notes[0],sep='\t')
      print('cent values: ', *top_notes[1],sep='\t')
      logging.info(f'midi notes: {[note for note in top_notes[0]]}')
      logging.info(f'note names: {[keys[note] for note in top_notes[0]]}')
      logging.info(f'cent values: {[cent_value for cent_value in top_notes[1]]}')
      # chorale_in_cents.shape = (4, 160),  chorale.shape = (4, 160)
      logging.info(f'After loading chorale_in_cents. calling mismatch_v2. {chorale_in_cents.shape = },  {chorale.shape = }')
      
      total_mismatched = mismatch_v2(chorale_in_cents.T, np.zeros(chorale_in_cents.shape[1]), chorale.T, tolerance=tolerance)
      if total_mismatched: 
            print(f'mismatch {total_mismatched = } found at the first test. After loading the midi values from music21 corpus and the cent values from the numpy array. ')
            print(f'Elapsed time: {round(time.perf_counter() - start_time, 2)} seconds')
            logging.info(f'mismatch {total_mismatched = } found at the first test. After loading the midi values from music21 corpus and the cent values from the numpy array. ')
            logging.info(f'Elapsed time: {round(time.perf_counter() - start_time, 2)} seconds')
            sys.exit(total_mismatched)
      if not initial_chords_tempered: # not False is True. then tune the cents to 12 TET initially instead of using top_notes
            chorale_in_cents = np.array([[(note % 12) * 100 for note in chord] for chord in chorale.T]).reshape(chorale.shape[1],4).T
      logging.info(f'After tempering chorale_in_cents. calling mismatch_v2. {chorale_in_cents.shape = },  {chorale.shape = }')
      total_mismatched = mismatch_v2(chorale_in_cents.T, np.zeros(chorale_in_cents.shape[1]), chorale.T, tolerance=tolerance)
      if total_mismatched: 
            print(f'mismatch {total_mismatched = } found at the second test. After assigning cent values based on midi values * 100')
            print(f'Elapsed time: {round(time.perf_counter() - start_time, 2)} seconds')
            logging.info(f'mismatch {total_mismatched = } found at the second test. After assigning cent values based on midi values * 100')
            logging.info(f'Elapsed time: {round(time.perf_counter() - start_time, 2)} seconds')
            sys.exit(total_mismatched)
            
      if len(include_list) > 0:
            chorale_in_cents = chorale_in_cents[:,include_list]
            chorale = chorale[:,include_list]
      if len(include_list) < chorale.shape[1]: 
            logging.info(f'{include_list = }')
      logging.info(f'{chorale.shape = }, {chorale_in_cents.shape = }, {top_notes.shape = }')
      
      # prepare for the parallel operations
      logging.info(f'{num_cores = }') # how many can I spread this out over?

      # compress out the duplicates, but keep track of the order of the chords
      unique_chorale_rows, unique_chorale_in_cents_rows, inverse = atu.compress_chorale(chorale.T, chorale_in_cents.T)
      unique_scores = np.zeros(unique_chorale_rows.shape[0], dtype=float)
      logging.info(f'After compress_chorale. {unique_chorale_rows.shape = }, {unique_chorale_rows.shape = }, {inverse.shape = }, {unique_scores.shape = }')
      
      for inx, chord, cents, score in zip(count(0,1), unique_chorale_rows, unique_chorale_in_cents_rows, unique_scores):
            logging.info(f'chord_num: {inx}, chorale: {atu.format_chord(chord,2)}, pitch class: {atu.format_chord(chord % 12, 2)} cent values: {atu.format_chord(cents,4)}, score: {score}')
      logging.info(f'About to call the tune_chords_single_thread function.')
      # original_12 is never referenced again. We keep the chorale intact, and also in a compressed form in unique_chorale_rows
      unique_cents, original_12, unique_scores = tune_chords_single_thread(unique_chorale_in_cents_rows, unique_chorale_rows, \
            tonal_diamond, top_notes, cooling_rate=cooling_rate,\
            initial_temperature=initial_temperature, max_attempts=max_attempts, max_intervals=max_intervals,\
            r_value=r_value, num_cores=num_cores, perm=perm, rolls=rolls, tolerance=tolerance,\
            elbow_percent=elbow_percent, max_same_score=max_same_score, min_repeats=min_repeats, spread=spread)
      
      logging.info(f'Finished the tune_chords_single_thread on unique chords. {unique_cents.shape = }, {unique_scores.shape = }')
      for inx, chord, cents, score in zip(count(0,1), unique_chorale_rows, unique_cents, unique_scores):
            logging.info(f'chord_num: {inx}, chorale: {atu.format_chord(chord,2)}, pitch class: {atu.format_chord(chord % 12, 2)} cent values: {atu.format_chord(cents,4)}, score: {score}')
      
      # convert from a sequence to a numpy array.
      # unique_cents, unique_scores = zip(*return_values)
      unique_cents = np.array(unique_cents)
      unique_scores = np.array(unique_scores)
      # unique_cents.shape = (43, 4), unique_cents.shape = (43, 4)
      logging.info(f'after tune_chords_single_thread. {unique_cents.shape = }, {unique_scores.shape = }, {unique_cents[:4,]}') 
      total_mismatched = mismatch_v2(unique_cents, unique_scores, unique_chorale_rows, tolerance=tolerance)
      if total_mismatched: 
            print(f'mismatch {total_mismatched = } found at the third test. After the tune_chord_sim_anneal process is complete. Only looking at the unique chords and finding a mismatch between cent values and original midi values.')
            print(f'Elapsed time: {round(time.perf_counter() - start_time, 2)} seconds')
            logging.info(f'mismatch {total_mismatched = } found at the third test. After the tune_chord_sim_anneal process is complete.  just the unique chords and finding a mismatch between cent values and original midi values.')
            logging.info(f'Elapsed time: {round(time.perf_counter() - start_time, 2)} seconds')
            sys.exit(total_mismatched)
      
      logging.info(f'{round(np.average(unique_scores),1) = }')
      # decompress the chorale, chorale_in_cents, and scores
      logging.info(f'{unique_chorale_rows = }') # now they have become pitch classes: unique_chorale_rows = array([[ 9,  9,  4,  6],
      # restored_cents = decompress(unique_cents, inverse)
      new_cents = atu.decompress_chorale(unique_cents, inverse, tolerance)
      enforcement_count = 0
      for idx, (chord_cent, midi_notes) in enumerate(zip(new_cents, chorale.T)):
            enforced = atu.force_pitch_class_match(chord_cent, midi_notes)
            if not np.array_equal(chord_cent, enforced):
                  new_cents[idx] = enforced
                  enforcement_count += 1
      if enforcement_count:
            logging.info(f'Adjusted {enforcement_count} decompressed chord(s) to preserve pitch classes before continuity enforcement.')

      if max_gap is not None:
            new_cents = enforce_pitch_class_continuity(
                  new_cents,
                  chorale_in_cents,
                  chorale,
                  tonal_diamond,
                  top_notes,
                  cooling_rate,
                  initial_temperature,
                  max_attempts,
                  max_intervals,
                  r_value,
                  rolls,
                  tolerance,
                  elbow_percent,
                  min_repeats,
                  max_same_score,
                  spread,
                  perm,
                  max_gap,
            )

      new_scores = np.array([chord_scorer.score_chord(chord, tolerance=tolerance) for chord in new_cents])
      logging.info(f'Finished decompressing chords. {chorale.shape = }, {new_cents.shape = }, {new_scores.shape = }')
      for inx, chord, cents, score in zip(count(0,1), chorale.T, new_cents, new_scores):
            logging.info(f'chord_num: {inx}, chorale: {atu.format_chord(chord,2)}, pitch class: {atu.format_chord(chord % 12, 2)} cent values: {atu.format_chord(cents,4)}, score: {score}')
      # run the score again and see if they match the previous score. 
      
      total_mismatched = mismatch_v2(new_cents, new_scores, chorale.T, tolerance=tolerance)
      if total_mismatched: 
            print(f'mismatch {total_mismatched = } found at the fourth test. After decompressing the chords. The midi values from music21 corpus and the cent values from the decompressed cent vlues.')
            print(f'Elapsed time: {round(time.perf_counter() - start_time, 2)} seconds')
            logging.info(f'mismatch {total_mismatched = } found at the fourth test. After decompressing the chords. The midi values from music21 corpus and the cent values from the decompressed cent vlues.')
            logging.info(f'Elapsed time: {round(time.perf_counter() - start_time, 2)} seconds')
            sys.exit(total_mismatched)
      logging.debug(f'{cooling_rate = }, {initial_temperature = }, {r_value = }, {perm = }, {total_mismatched  = }') 
      logging.debug(f'{max_attempts = }, {max_intervals= }, {tolerance = }')
      logging.debug(f'{version = }, {rolls = }, Max score: {np.max(new_scores)}, Max chord: {np.argmax(new_scores)}, temp: {initial_temperature}, r_val: {r_value}')
      logging.debug(f'max chord #: {np.argmax(new_scores)}, cent values: {new_cents[np.argmax(new_scores)]}, midi values: {chorale.T[np.argmax(new_scores)]}, note names: {[keys[note % 12] for note in chorale.T[np.argmax(new_scores)]]}')
      
      # This needs to move to after the next section. 
      if print_simple_report:
            logging.info(f'About to print_simple_report with: {new_cents.shape = }, {new_scores.shape = },{tonal_diamond.shape = } ')
            result = atu.print_simple_report(new_cents, new_scores, keys, chord_scorer, tonal_diamond, print_intervals=print_intervals, print_to_output=250, worse_count=45, tolerance=tolerance)
      
      # logging.info(f'About to save new_cents into numpy file {new_cents.T.shape = } 1st 16 chords: {new_cents[:16] = }') 
      
      logging.info(f'About to re-transpose all the chords. Here are the original top_notes values:\n{top_notes[0]}\n{top_notes[1]}')
      save_top_note_array_v4(new_cents, version, local_numpy_dir=local_numpy_dir) # a no-op function
      
      # make sure the transpositions are correct according to the new version of top_notes
      logging.debug(f'Time to re-transpose all the chords based on harmony with adjacent chords')
      # it must operate on a cent array of shape = (n, 4),
      if new_cents.shape[1] != 4: 
            print(f'Wrong shape for new_cents. new_cents.shape = ')
            print(f'Elapsed time: {round(time.perf_counter() - start_time, 2)} seconds')
            logging.info(f'Wrong shape for new_cents. new_cents.shape = ')
            logging.info(f'Elapsed time: {round(time.perf_counter() - start_time, 2)} seconds')
            sys.exit("Wrong shape for new_cents")

      # rearrange but don't transpose the chords - it should not be needed. if it is, it needs to be rewritten. see tune_chord_sim_anneal_gpt5.ipynb
      largest_delta = 0
      transposed_cents = np.zeros_like(new_cents)
      for inx, cent_value, midi_notes in zip(count(0,1), new_cents, chorale.T):
            logging.info(f'old value: {inx}: {cent_value}, {midi_notes % 12}')
            # definition: current_chord, top_notes, prev_chord, chord_num, max_gap=40
            # return values:  proposed_cent_values % 1200, top_note_gap, max_deltas, success
           
            transposed_cents[inx], chord = atu.rearrange_notes(cent_value, midi_notes) 
            
      logging.info(f'about to save to {local_numpy_dir = }')
      path_to_input = os.path.join(local_numpy_dir, version + '-cents.npy')
      # read the existing chorale_in_cents to compare with the one that you just tuned. If there is no improvement, don't replace it.
      logging.info(f'about to load {path_to_input = }')
      not_found = False
      try:
            existing_chorale_in_cents = np.load(f'{path_to_input}')
      except OSError:
            logging.info(f'file {path_to_input} does not exist. Cannot read the previous file.')
            not_found = True
      if not_found:
            existing_average_score = 999
      else: 
            existing_average_score = np.average([chord_scorer.score_chord(chord, tolerance=tolerance) for chord in existing_chorale_in_cents.T])
            logging.info(f'Read existing chorale_in_cents from {path_to_input}, average score: {round(existing_average_score,1)}')
      logging.info(f'About to check for big gaps in the adjacent chords. {transposed_cents.shape = }\n{top_notes[0]}\n{top_notes[1]}')
      if max_gap is not None:
            no_big_gaps = check_big_gaps(transposed_cents, max_gap=max_gap)
            if not no_big_gaps:
                  print(f'found adjacent chord that share the same pitch class but cent values that differ by more than {max_gap = }. Retuning and rechecking...')
                  logging.info('Post-transposition pitch-class gaps detected; running continuity enforcement on final voicing.')
                  elapsed_minutes = str(dmu.format_seconds_to_minutes(time.perf_counter() - start_time))[3:8]
                  elapsed_seconds = round(time.perf_counter() - start_time, 2)
                  print(f'Elapsed time: {elapsed_minutes} which is {elapsed_seconds} seconds ')
                  logging.info(f'Elapsed time: {elapsed_seconds} seconds {elapsed_minutes}')
                  transposed_cents = enforce_pitch_class_continuity(
                        transposed_cents,
                        chorale_in_cents,
                        chorale,
                        tonal_diamond,
                        top_notes,
                        cooling_rate,
                        initial_temperature,
                        max_attempts,
                        max_intervals,
                        r_value,
                        rolls,
                        tolerance,
                        elbow_percent,
                        min_repeats,
                        max_same_score,
                        spread,
                        perm,
                        max_gap,
                        chord_seed_source=transposed_cents.copy(),
                  )
                  no_big_gaps = check_big_gaps(transposed_cents, max_gap=max_gap)
                  if not no_big_gaps:
                        logging.warning('Continuity enforcement after transposition still found pitch-class gaps exceeding the threshold.')
      else:
            no_big_gaps = True

      final_scores = np.array([chord_scorer.score_chord(chord, tolerance=tolerance) for chord in transposed_cents])
      final_average_score = np.average(final_scores)

      print(f'New average score: {np.round(final_average_score,3)}, Previous average score: {round(existing_average_score,3)}, {no_big_gaps = }, {largest_delta = }')
      
      if ((final_average_score < existing_average_score) and save_chorale_in_cents) or really_save_it:
            print(f'saving {transposed_cents.shape = } with score: {np.round(final_average_score,3)} in {path_to_input}')
            try:
                  np.save(path_to_input, transposed_cents.T)
            except OSError:
                  logging.info(f'file {path_to_input} could not write successfully.')
            logging.info(f'saved chorale_in_cents to {path_to_input}')
            logging.info(f'Saved {transposed_cents[:16]} to {path_to_input = }')
            
      else: print(f'keeping the existing score. {round(existing_average_score,1)}, and {no_big_gaps = }')
      return transposed_cents.T

def print_scores(chorale_in_cents, tolerance):
      new_scores = np.array([chord_scorer.score_chord(chord, tolerance=tolerance) for chord in chorale_in_cents.T])
      logging.info(f'{version = }, Average score: {round(np.average(new_scores),1)}, Max score: {np.max(new_scores)}, Max chord: {np.argmax(new_scores)}')
      return round(np.average(new_scores),1), np.max(new_scores), np.argmax(new_scores) 


# Mainline
#############################
#############################
#### Simulated Annealing ####
#############################
#############################
if __name__ == '__main__':
      import logging, os, sys, argparse, os, time, platform
      user = 'prent'
      base_dir = os.path.join('/home', user, 'Dropbox') 
      WAVE_DIR = os.path.join('/home', user, 'Music', 'sflib')
      numpy_dir = os.path.join(base_dir, 'Tutorials', 'TonicNet')
      module_dir = os.path.join(base_dir, 'Tutorials', 'TonicNet')
      diamond_dir = os.path.join(base_dir, 'Tutorials', 'Diamond_Music')
      JUPYTER_LOG = os.path.join('/home', user, 'tune-midi.log')
      sys.path.insert(0, module_dir)
      sys.path.insert(0, diamond_dir) # on the host
      import adaptive_tuning_util as atu 
      import diamond_music_utils as dmu 
      
      import numpy as np
      rng = np.random.default_rng()
      from importlib import reload
      from collections import Counter, defaultdict
      import music21 as m21
      from itertools import count, combinations, permutations
      import pprint as pp
      from fractions import Fraction
      import multiprocessing as mp
      stringify = lambda x: '1/1' if x == 1 else str(Fraction(x).limit_denominator(65))
      np.set_printoptions(legacy='1.21', precision=3) # don't print the datatypes (np.str_, np.float64() etc, and only 3 decimal places)
      # np.set_printoptions(legacy=False) # don't print the datatypes (np.str_, np.float64() etc, and only 3 decimal places)
      flats = True # set this to False if the key uses sharps. It will later get set based on reading the key signature from the corpus.
      keys = atu.set_accidentals(flats)

      MIDI_DIR = '.' 
      reload(atu)

      # dmu.start_logger(JUPYTER_LOG, log_level = 'info')

      
      parser = argparse.ArgumentParser(description="Process some named arguments.")
      parser.add_argument("version", type=str, help="The name of the chorale to process.")
      
      parser.add_argument('--include_list', type=int, nargs='+', required=False, help="list of chord numbers to process 2 5 25 100 ...", default=None)
      # booleans: store_true - if flag is present it's True. Default if no flag it's False
      parser.add_argument("--initial_chords_tempered", action="store_true", help="argument present to temper the initial notes to the top_notes values")
      parser.add_argument("--save_midi_file", action='store_true', help="argument present save the midi file")
      parser.add_argument("--save_chorale_in_cents", action='store_true', help="argument present save the chorale_in_cents file")
      parser.add_argument("--really_save_it", action='store_true', help="Even if the score is worse, save the new cent file over the old one.")
      parser.add_argument("--perm", action='store_true', help="argument present then use permutation of chords instead of rolling")
      parser.add_argument("--use_werck_top_notes", action='store_true', help="argument present to use Werckmeister III tuning for top_notes")
      parser.add_argument("--use_12TET_top_notes", action='store_true', help="argument present to use 12 TET tuning for top_notes")
      parser.add_argument("--cooling_rate", type=float, required=False, help="cooling rate for simulated annealing. Default is 0.999", default=0.999)
      parser.add_argument("--initial_temperature", type=float, required=False, help="starting temperature of simulated annealing. Default is 2.5", default=2.5)
      parser.add_argument("--r_value", type=float, required=False, help="How deep to go in choosing intervals. Default is 0.3. Higher goes farther. 1.0 is max", default=0.3)
      parser.add_argument("--max_attempts", type=int, required=False, help="How many tries to find optimum. Default is 10,000 attempts", default=10_000)
      parser.add_argument("--rolls", type=int, required=False, help="How many rolls to try. Default is 20", default=20)
      parser.add_argument("--num_cores", type=float, required=False, help="How many cores to run on. Default is 100% of available cores", default=1.0)
      parser.add_argument("--tolerance", type=int, required=False, help="How many cents are close enough. Default is 1", default=1)
      parser.add_argument("--limit_max", type=int, required=False, help="tonality diamond limit. Default is 31", default=17)
      parser.add_argument("--elbow_percent", type=float, required=False, help="When to begin limiting the ratio choices to just the few optimal ones. Default is 0.5", default=0.5)
      parser.add_argument("--max_intervals", type=int, required=False, help="How many intervals to choose from. Default is 15", default=15)
      parser.add_argument("--max_same_score", type=int, required=False, help="Cause sim_anneal to stop after this many chords have the same score. Default is 15", default=15)
      parser.add_argument("--min_repeats", type=int, required=False, help="Cause roll_and_tune to stop after this many chords have the same score. Default is 3", default=3)
      parser.add_argument("--spread", type=int, required=False, help="Initial perturbation of the chord cents from 12TET. values from 5 to 15 to increase randomness. Default is 7", default=7)
      parser.add_argument("--max_gap", type=int, required=False, help="Largest gap between the same midi value in two adjacent notes", default=40)

      # Parse the arguments
      args = parser.parse_args()
      version = args.version
      JUPYTER_LOG = os.path.join('/home', user, f'{version}-tune-midi.log')
      dmu.start_logger(JUPYTER_LOG, log_level = 'info')
      logging.info(f'{numpy_dir = }\t{diamond_dir = }')
      # Access the arguments
      limit_max = args.limit_max # tonal diamond limit value. Partch liked the 15 limit, but there's a whole other world with higher limits. 
      max_intervals = args.max_intervals # how deep to go into the potential intervals for each interval choice.
      tonal_diamond = atu.build_tonal_diamond(limit_max)
      logging.info(f'At the start of tune-midi.py. {tonal_diamond.shape = }, {limit_max = }')
      low_number_ratios = atu.LowNumberRatioIntervals(tonal_diamond) # a class in atu. It returns lists of valid ratios.
      low_number_ratios.reset_cache()
      chord_scorer = atu.ChordScorer(tonal_diamond) 
      chord_scorer.reset_cache()
      
      save_midi_file = args.save_midi_file # if you want to write a midi file out to disk 
      save_chorale_in_cents = args.save_chorale_in_cents
      really_save_it = args.really_save_it
      include_list = args.include_list #  set it to an empty numpy array if you want all the chords
      initial_chords_tempered = args.initial_chords_tempered # If True then it uses the top_notes to pick initial cents values. False is uses 12 TET. Marginally better with False. 
      max_cents_slide = 50 # keep this under 50 or you get some very annoying glides
      reset_ = True # must set this to true the first time through the cell. 
      logging.info(f'{JUPYTER_LOG = }') # where will the log print
      print_report = True
      print_intervals = True
      print_simple_report = True
      cooling_rate = args.cooling_rate # controls how fast we cool the simulated annealing
      initial_temperature = args.initial_temperature # starting temperature for simulated annealing 
      r_value = args.r_value # Middle of the range of useful values. Controls how far into the tonal diamond array to pull a ratio.
      max_attempts = args.max_attempts # stop when you get this far. In practice, it is reaching a temperature below 1.0 that ends the search. 
      perm = args.perm # Set to true to use Permutations of chord arrangement, false if rolls are used instead
      rolls = args.rolls # it doesn't look like there is any benefit from rolling 4 times to get all the notes at the top of the chord. Test it on all chorales.
      elbow_percent = args.elbow_percent # when to stop exploring and start exploiting. 0.2 means start exploiting when the temperature is only 20% of the initial_temperature. 0.8 means start exploiting much sooner.
      max_same_score = args.max_same_score
      spread = args.spread
      use_werck_top_notes = args.use_werck_top_notes
      use_12TET_top_notes = args.use_12TET_top_notes
      min_repeats = args.min_repeats
      num_cores = int(mp.cpu_count() * args.num_cores)
      tolerance = args.tolerance
      max_gap = args.max_gap
      print()
      print(f'{version = }, {save_midi_file = }, {include_list = }, {save_chorale_in_cents = }, {really_save_it = }, {min_repeats = }, {use_werck_top_notes = }')
      print(f'{cooling_rate = }, {initial_temperature = }, {r_value = }, {elbow_percent = }, {perm = }, {rolls = }, {spread = }, {use_12TET_top_notes = }') 
      print(f'{max_attempts = }, {max_intervals = } {limit_max = }, {num_cores = }, {tolerance = }, {max_same_score = }, {max_gap = }, {initial_chords_tempered = }')
      start_time = time.perf_counter()
      
      # chorale_in_cents = chorale_to_wave_v4(version, chord_scorer, low_number_ratios, tonal_diamond, include_list=include_list, \
      chorale_in_cents = chorale_to_wave_v4(version, tonal_diamond, include_list=include_list, \
            save_chorale_in_cents=save_chorale_in_cents,\
            num_cores=num_cores, initial_temperature=initial_temperature, cooling_rate=cooling_rate,\
            max_attempts=max_attempts, max_intervals=max_intervals, r_value=r_value, perm=perm,\
            print_intervals=print_intervals, tolerance=tolerance, initial_chords_tempered=initial_chords_tempered,\
            print_simple_report=print_simple_report, rolls=rolls, elbow_percent=elbow_percent,\
            max_same_score=max_same_score, min_repeats=min_repeats, spread=spread, use_werck_top_notes=use_werck_top_notes, use_12TET_top_notes=use_12TET_top_notes, max_gap=max_gap)

      avg_score, max_score, arg_max_score = print_scores(chorale_in_cents, tolerance)
      print(f'{version = } Average score: {avg_score} Max score: {max_score}, Max chord: {arg_max_score}, Elapsed time: {str(dmu.format_seconds_to_minutes(time.perf_counter() - start_time))[3:8]} which is {round(time.perf_counter() - start_time, 2)} seconds ')
      print()