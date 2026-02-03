# a set of helper functions used by brute force tuning.
# this was written with the assistance of mistral-nemo
# I use this to generate an array, which is sorted by the sum of the values in each row, so we get the lowest numbers first before moving to the higher numbers

def generate_combinations(max_check:np.int8):
    combo_num = np.zeros(6, dtype=np.int8)
    while True:
        yield combo_num.copy()
        for i in range(5, -1, -1):
            if combo_num[i] < max_check:
                combo_num[i] += 1
                break
            else:
                combo_num[i] = 0
        else:
            return

# Define a function to calculate the sum and variance of an array - This is only used to sort the generated list 
# sorted_combinations = sorted(combinations_gen, key=calculate_score)
def calculate_score(combo):
      sum_val = np.sum(combo)
      var_val = np.var(combo) if len(combo) > 1 else 0
      return (sum_val, var_val)

# do the heavy lifting of the brute force approach. 
def refine_and_score_chord(chord_in_cents, tonal_diamond, limit_max, ratio_factor, \
            same_repeats=100, max_check=3, max_values=1000, chord_num=0):
      current_cent = chord_in_cents.copy()
      combo_count = np.zeros(6, dtype=int)
      total_combos = np.zeros(6, dtype=int)
      proposed_cent = chord_in_cents.copy()
      iters = 0
      iterations = same_repeats
      best_score = 99_999
      best_result = np.copy(current_cent)
      same_score = 0
      sorted_combo_inx = 0
      found_solution = False
      # logging.debug(f'{max_values = }')
       # the array gets exponentially larger with every increase in max_check. 3 is probably enough. 5 is a disaster.  
      combinations_gen = generate_combinations(max_check) # up to 3 at first
      # Sort combinations based on both their sums and variances
      sorted_combinations = sorted(combinations_gen, key=calculate_score)
      while not found_solution:
            # logging.debug(f'{iters = }')
            for combo_num, inx in zip(count(0,1), combinations(np.arange(4, dtype=int), 2)): 
                  # inx = (0, 1), (0,2), (0,3), (1,2), (1,3), (2, 3)
                  # logging.info(f'{combo_num = }, {inx = }, current cent values: {best_result}')
                  interval = np.array([best_result[inx[0]], best_result[inx[1]]]) # turn (0,1) tuple into (0,400) (0,2) into (0, 700)
                  # logging.debug(f'Interval: {interval[0]} to {interval[1]}, delta = {interval[1] - interval[0]}')
                  interval_indices, cent_moves = atu.select_ratios(interval, ratio_factor, tonal_diamond, limit_max = limit_max)
                  # logging.info(f'Potential Replacement indices: {interval_indices[:5]}')
                  # logging.debug(f'Replacement ratios: {[atu.limit_format(value) for value in tonal_diamond[interval_indices[:5]]]}') 
                  if combo_count[combo_num] >= interval_indices.shape[0]:
                        combo_count[combo_num] = interval_indices.shape[0] - 1
                  # logging.debug(f'combo_count[{combo_num}] = {combo_count[combo_num]}') 
                  # logging.info(f'Proposed Replacement: {interval_indices[combo_count[combo_num]]}') # what is the next ratio to try
                  # logging.debug(f'Replacement ratio : {atu.limit_format(tonal_diamond[interval_indices[combo_count[combo_num]]])}')
                  suggested_interval = cent_moves * tonal_diamond[interval_indices[combo_count[combo_num]]][1] 
                  # logging.debug(f'adding {suggested_interval = } to {interval[0]} = {(interval[0] + suggested_interval) % 1200}')

                  proposed_cent = np.copy(best_result)
                  proposed_cent[inx[1]] = (interval[0] + suggested_interval) % 1200 # replace the inx[1] note of the interval.
                  # logging.debug(f'New proposed_cent values: {proposed_cent}')
                  proposed_score = atu.score_chord_cents_v2(proposed_cent,tonal_diamond)
                  # logging.info(f'New score: {proposed_score}, is it better than the current best: {best_score}')
                  
                  if proposed_score >= best_score: # if you haven't improved it, increment the index to suggested ratios
                        same_score += 1
                        logging.debug(f'worse-or-same. {same_score = }, {iters = }, {combo_count[combo_num] = }, sorted_combinations[{sorted_combo_inx}] = {sorted_combinations[sorted_combo_inx]}, var: {round(np.var(sorted_combinations[sorted_combo_inx]),2)}, sum: {sum(sorted_combinations[sorted_combo_inx])}')
                        sorted_combo_inx += 1
                        if sorted_combo_inx > max_values - 1: 
                             same_score = same_repeats + 1 
                             logging.warn(f'{sorted_combo_inx = }. tried all the first {max_values} elements of sorted_combinations. Increase max_values')
                             found_solution = True
                        combo_count = sorted_combinations[sorted_combo_inx]
                        total_combos += combo_count
                        # logging.debug(f'change-combo_count. {combo_count}, var: {round(np.var(combo_count),2)}, sum: {np.sum(combo_count)}, sci: {sorted_combo_inx}')
                  else: # this score is better than the best so far, save the cent values and the score
                        same_score = 0
                        best_score = proposed_score
                        best_result = np.copy(proposed_cent)
                        logging.debug(f'change-chord. {iters},  {chord_num = }, {best_score = }, {best_result}, sort_comb [{sorted_combo_inx}]: {sorted_combinations[sorted_combo_inx]}, var: {round(np.var(sorted_combinations[sorted_combo_inx]),2)}, sum: {sum(sorted_combinations[sorted_combo_inx])}')
                        # reset the combo_count because the interval changed
                        sorted_combo_inx = 0
                        combo_count = np.zeros(6, dtype=int)
                  
                  found_solution = same_score > same_repeats
                  logging.debug(f'end-of-loop. combo_count[{combo_num}] = {combo_count[combo_num]}, {iters = }, sort_comb [{sorted_combo_inx}]: {sorted_combinations[sorted_combo_inx]} var: {round(np.var(sorted_combinations[sorted_combo_inx]),2)}, {best_result = }, {best_score = }')
                  iters += 1
                  found_solution = iters > iterations
                  logging.debug(f'{iters = }, {iterations = }, {(iters > iterations) = }')
                  if found_solution: return best_score, best_result
            # logging.debug(f'end of while true loop. {found_solution = }\n')
            if found_solution: return best_score, best_result
      # logging.indebugfo(f'{same_score = }, {iters = }, {total_combos = }')
      return best_score, best_result

def brute_force_tuning(chord_in_cents, tonal_diamond, limit_max, ratio_factor, bypass_permutations=False, max_check=4, \
            same_repeats=50, max_values=(6 ** 6) - 1, chord_num=0, max_acceptable_score=125):
      # set to 1 to skip the roll completely. If the score is too high, move immediately to permutations. Took longer, got worse results. Bad idea. Keep it at 4.
      logging.info(f'in brute_force_tuning. {chord_num}: {chord_in_cents}')
      roll_by = chord_in_cents.shape[0]
      if bypass_permutations:
            list_of_intervals = np.array([np.roll(chord_in_cents.reshape(4),roll_amt) for roll_amt in np.arange(roll_by)]) 
      else: 
            list_of_intervals = np.array(list(permutations(chord_in_cents.reshape(4,))))
      overall_best_score = 99_999
      overall_best_result = np.zeros(4,dtype=int)
      for chord_arrangement in list_of_intervals:
            best_score, best_cent = refine_and_score_chord(chord_arrangement, tonal_diamond, limit_max, ratio_factor, max_check=max_check, same_repeats=same_repeats, max_values=max_values, chord_num=chord_num)
            if best_score < overall_best_score: 
                  overall_best_score = best_score
                  overall_best_result = best_cent
      logging.info(f'{overall_best_score = }, {max_acceptable_score = }')
      return overall_best_result, overall_best_score

# print just the necessaries                  
def print_simple_report(best_results, best_scores, tonal_diamond, keys, print_intervals=True, print_to_output=True):
      prev_chord = np.zeros(4, dtype=int)
      total_score = 0
      chord_num = 0
      max_measured_score = 0
      max_measured_chord = 0
      score_results = []
      for inx, chord, best_score in zip(count(0,1), best_results, best_scores):
            if np.array_equal(prev_chord, chord):
                  pass
            else:
                  total_score += best_score
                  max_measured_score = np.max([best_score, max_measured_score])
                  if best_score == max_measured_score: max_measured_chord = inx
                  if print_to_output:
                        print(f'{inx}:', end='\t')
                        print(f'{[int(round(note/100)) % 12 for note in chord]}\t{[keys[int(round(note/100)) % 12] for note in chord]}',end='\t')
                        print(np.array2string(chord, formatter={'int': lambda x: '%+4s' % x}),end='\t')
                        print(f'{atu.score_chord_cents_v2(chord, tonal_diamond)}')  
                  if print_intervals:
                        print(f'{inx}:\t{[(inx1, inx2, np.array2string(abs(chord[inx1] - chord[inx2]), formatter={'int': lambda x: '%+4s' % x}), \
                        dmu.cents_to_ratio(abs(chord[inx1] - chord[inx2]),limit_denominator = 42).center(5)) \
                        for inx1, inx2 in combinations(np.arange(4),2)]}', end = '\n')
                  chord_num += 1 # only count unique chords in the total and average values
                  prev_chord = chord.copy()
                  score_results.append((best_score, inx))
      return score_results, total_score, chord_num, max_measured_score, max_measured_chord 
