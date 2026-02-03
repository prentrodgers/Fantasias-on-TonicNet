#!/usr/bin/env python
# coding: utf-8


import sys 
import os

user = 'prent'
base_dir = os.path.join('/home', user, 'Dropbox') 
WAVE_DIR = os.path.join('/home', user, 'Music', 'sflib')
numpy_dir = os.path.join(base_dir, 'Tutorials', 'TonicNet')
diamond_dir = os.path.join(base_dir, 'Tutorials', 'Diamond_Music')
print(f'{numpy_dir = }\n{diamond_dir = }')
sys.path.insert(0, numpy_dir )
sys.path.insert(0, diamond_dir) # on the host
import adaptive_tuning_util as atu 
import diamond_music_utils as dmu 
import numpy as np
rng = np.random.default_rng()
import os
import time
from importlib import reload
import music21 as m21
import logging
import platform
from itertools import count, combinations, permutations
import matplotlib.pyplot as plt
import pprint as pp
print(f'{platform.uname() = }')
reload(atu)
reload(dmu)
from fractions import Fraction
import multiprocessing as mp
stringify = lambda x: '1/1' if x == 1 else str(Fraction(x).limit_denominator(65))
np.set_printoptions(legacy='1.21', precision=3) # don't print the datatypes (np.str_, np.float64() etc, and only 3 decimal places)
# np.set_printoptions(legacy=False) # don't print the datatypes (np.str_, np.float64() etc, and only 3 decimal places)
flats = True # set this to False if the key uses sharps. It will later get set based on reading the key signature from the corpus.
keys = atu.set_accidentals(flats)
CSD_FILE = numpy_dir + '/ball9.csd'
CSD_C_FILE = numpy_dir + '/ball9c.csd' 
JUPYTER_LOG = numpy_dir + '/slide_tuning.log'
dmu.start_logger(JUPYTER_LOG, log_level = 'info')
CS_LOGNAME = 'slide_tuning.log' # this doesn't need any directory. 
MIDI_DIR = '.' 
UPLOADS_DIR = base_dir + '/Uploads'
TRIM_SCRIPT = numpy_dir + '/trim.sh'
CS_SOURCE_DIR = numpy_dir


print(f'{CSD_FILE = }\n{CSD_C_FILE = }\n{UPLOADS_DIR = }\n{TRIM_SCRIPT = }\n{CS_SOURCE_DIR = }\n{WAVE_DIR = }\n{CS_LOGNAME = }\n{JUPYTER_LOG = }')



# keep track of all the voice features, and where they are in time
voice_time = atu.init_voice_time()
pp.pprint(voice_time, sort_dicts=False)



# List all the works available by Bach: 
paths = m21.corpus.getComposer('bach')
print(*paths, sep = '\n')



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
              #             ['C♮','C♯','D♮','D♯','E♮','F♮','F♯','G♮','G♯','A♮','A♯','B♮']
      major_keys = np.array([[0,   0,   2,   0,   4,   0,   6,   1,   0,   3,   0,   5 ],  # sharps
                             [0,   5,   0,   3,   0,   1,   6,   0,   4,   0,   2,   0 ]])  # flats
      minor_keys = np.array([[0,   4,   0,   6,   1,   0,   3,   0,   5,   0,   0,   2 ],  # sharps
                             [3,   0,   1,   6,   0,   4,   0,   2,   0,   0,   5,   0 ]])  # flats
      if mode == 'major':
            accidentals = np.array([major_keys[0][root],major_keys[1][root]])
      elif mode == 'minor':
            accidentals = np.array([minor_keys[0][root],minor_keys[1][root]])
      return np.max(accidentals), np.argmax(accidentals) # how many sharps or flats, flats set to true if it should be flats instead of sharps



def tune_chorale(chorale, keys, top_notes, ratio_factor=1, limit_max=31, max_score=70, use_perm_or_roll=True, improvement_attempts=6, cooling_rate=0.98, penalize_7_11=True, bypass_permutations=False, multiply=False):
    # this is where the cent values are determined for all the chords in the chorale
    # set some hyperparameters that influence the tuning process. 
    # ratio_factor is importance of low numbered integer ratios in both the denominator and numerator
    # dist_factor is reciprocal of ratio_factor, how important staying close to the 12TET note.
    dist_factor = 1 / ratio_factor
    logging.debug(f'{ratio_factor = }, {round(dist_factor,2) = }')  
    # What is the limit of the tonality diamond. I have only had success with 31-limit
#     tonal_diamond = np.array(atu.build_tonal_diamond(limit_max)) # load the 213 ratios and their cent values and numerator and denominators. Add one more for the  ratio 2:1 to make 214
    tonal_diamond = np.array(atu.build_tonal_diamond(limit_max, penalize_7_11=penalize_7_11, multiply=multiply)) # penalize the ratios that contain 7 & 11 
#     logging.info(f'About to call midi_to_notes_octaves. {tonal_diamond.shape = }, {penalize_7_11 = }')  # (213, 3)
    # here is where we assign anchor notes that the algorithm transpose whole chords to maintain these locations, starting with the first one
#     top_notes = top_notes_dictionary[version]
 
    logging.debug(f'{top_notes.shape = }, {top_notes = }')
    logging.debug(f'{keys[top_notes[0] % 12] = }')
    range = limit_max // 3 # changed on 10/25/24 to see if I could make max_limit = 15 work. It was limit_max // 3
    chorale_in_cents, scores = atu.midi_to_notes_octaves_trimmed(chorale, top_notes, tonal_diamond, ratio_factor = ratio_factor, dist_factor = dist_factor,  flats = flats, range = range, use_perm_or_roll = use_perm_or_roll, improvement_attempts = improvement_attempts, cooling_rate = cooling_rate, bypass_permutations = bypass_permutations)
#     print(f'Out of midi_to_notes_octaves_trimmed {chorale_in_cents[:,::4,0].T = }\n{scores[:4] = }')
    return(chorale_in_cents, tonal_diamond, ratio_factor, top_notes, scores)
# end of tune_chorale


# load the chorale from the Music21 corpus into a numpy array as (notes, voices)
def assign_chorale(version, save_midi_file = False):        #, quantization = 4):
# this is the new version that doesn't require mido, only music21. 
    chorale, root, mode, time_sig, s = atu.stream_to_midi_array(version, save_midi_file = save_midi_file)
    print(f'{version = }, {chorale.shape = }, {root = }, {keys[root] = }, {mode = }, {time_sig = }')
#     print(f'{top_notes_dictionary[version] = }')
    return chorale, root, mode, time_sig, s
# end of assign_chorale

def show_chorale(s, version):
    print(f'in show_chorale. writing to musicxml.png')
    s.show(f'{version}.png')
#     s.show()


# define the functions for the arpeggiated parts, finger piano, pizzicato strings, guitars, harp, etc.
def finger_piano_part_glides(chorale, glides, repeats, voice_names, voice_time, tpq, volume_function, probs = None):
      # set the default value for probs if it is not passed as a keyword argument.
      if probs is None:
            probs = [[0.99, 0.01], [0.95627622, 0.04372378]]
      logging.debug(f'in finger_piano_part_glides. {chorale.shape = }, {glides = }, {repeats = }, {voice_names = }, {probs = }')
      voices = voice_names.shape[0] # if you want it to last twice as long, make twice as many voices: voice_names.shape[0] * 2, or increase the value of repeats
      # print(f'before repeating: {chorale.shape = }, {glides.shape = }, {repeats = }') # chorale.shape = (4, 44, 2), glides.shape = (4, 44), repeats = 12
      chorale = np.repeat(chorale, repeats, axis = 1) # make each note repeats times as long
      # chorale_in_cents_slides = np.repeat(chorale_in_cents_slides, repeats, axis = 1)
      glides = np.repeat(glides, repeats, axis = 1) # make each glide repeats times as long
      # print(f'after repeating: {chorale.shape = }, {glides.shape = }') 
      # after repeating: chorale.shape = (4, 528), glides.shape = (4, 528)
      logging.debug(f'after repeating each note {repeats = }: {chorale.shape = }, {glides.shape = }')
      chorale = np.repeat(chorale, voices // 4, axis = 0)
      glides = np.repeat(glides, voices // 4, axis = 0)
      logging.debug(f'after doubling voices: {chorale.shape = }, {glides.shape = }') # (8, 3216, 2)
      # revised volume_array use a spline function 5/21/23
      logging.debug(f'{volume_function = }') # array([7, 7, 1, 3, 1, 1, 1, 4, 6]) # 9 elements, could be another number
      sustain = 15 # was 8 - how long to make the repeating mask.
      volume_array = dmu.build_density_function(volume_function, int(np.ceil(chorale.shape[1] / (repeats * sustain)))) # (33,)
      logging.debug(f'{volume_array.shape = }') # volume_array.shape = (33,)
      volume_array = np.clip(np.repeat(volume_array, repeats * sustain, axis = 0), 0, 10)
      volume_array = volume_array[:chorale.shape[1]] # truncate it to the length of the chorale
      volume_array = volume_array[:-24] # truncate it to just short of the lenth of the chorale, let the winds finish on their own.
      logging.debug(f'after repeat & clip: {volume_array.shape = }, {repeats = }, {sustain = }')
      # revised 3/22/23 - 3/28/23
      # revise 4/7/23 to move build_notes_features earlier in the stack.
      logging.debug(f'{chorale.shape = }') # all must be the same shape, (2,2), (3,2) etc. 
      gls = np.array([[0, 0], [0, 0], [0, 0], [0, 0]]) # no slides for the finger_piano_part_glides
      gls_p = np.array([[.5, .5], [.5, .5], [.5, .5], [.5, .5]])
      ups = np.array([[-1, 0], [-2, 1], [1, 2], [-2, -1]])
      ups_p = np.array([[.5, .5], [.5, .5], [.5, .5], [.5, .5]])
      env = np.array([[1, 0], [2, 8], [16, 17], [2, 8]])
      env_p = np.array([[.5, .5], [.8, .2], [.5, .5], [.5, .5] ])
      vel = np.array([[71, 74], [74, 77], [76, 79], [73, 76]])
      vel -= 2 # lower the volume on the finger piano parts to avoid clipping
      vel_p = np.array([[.5, .5], [.5, .5], [.5, .5], [.5, .5]])
      guev_array = np.stack((gls, gls_p, ups, ups_p, env, env_p, vel, vel_p), axis = 0)
      rng.shuffle(guev_array, axis=1)
      logging.debug(f'In finger piano. feature array after stack. {guev_array.shape = }') # guev_array.shape = (8, 3, 2)
      # revised 9/15/23 Here is where can I include glides
      # print(f'about to update notes_features_6. {chorale.shape = }, {glides = }, {repeats = }')
      # in finger_piano_part_glides. chorale.shape = (8, 420), glides.shape = (8, 420), repeats = 10
      notes_features_6 = atu.add_features_glides(chorale, glides, guev_array) # start with the chorale, which is (notes, octaves), and add the gls, ups, env, vel arrays
      logging.debug(f'after loading notes_features_6.{notes_features_6.shape = }')
      logging.debug([np.unique(feature, return_counts = True) for feature in notes_features_6])
      octave_array = notes_features_6[1] # all the octaves for all the voices, notes
      # create an array to mask some notes so that octave = 0, which makes them silent
      density_function = np.array([rng.choice(2, size = (voices, (repeats // 2) - 1), p = prob) 
                  for prob in probs]).reshape(voices, -1) # This will be used over and over again throughout the piece. But I want it to change every few measures in some way to avoid monotony.
      logging.debug(f'after first creation: {density_function.shape = }') # (8,24)
      logging.debug(f'after creation: {np.sum(density_function) = }')
      density_function = np.concatenate((np.full((voices, 1), rng.choice(2), dtype = int), density_function), axis = 1) # make sure the down beat is always either all zeros or all ones, probabilistically.
      logging.debug(f'after adding ones to first beat: {density_function.shape = }')
      # density_function = np.tile(density_function, chorale.shape[1] // density_function.shape[1] + 1)
      stop = chorale.shape[1] // density_function.shape[1] + 1 # store it for future multiple uses
      logging.debug(f' {stop = }') # 290 that sounds really high. I was expecting something closer to q08_r08 64. Come back to this.k
      density_function = np.tile(density_function, stop) # make enough repetitions to match the size of the octave_array
      logging.debug(f'after tiling: {density_function.shape = }')
      zero_odds = .5 # no roll at all 50% of the time
      alt_probabilities = np.array([-8, -4, -2, -1, 0, 1, 2, 4, 8])
      choices = alt_probabilities.shape[0] # how many alternatives are you using this time?
      p = np.full(choices, zero_odds / (choices - 1)) # build the appropriate probabilities array
      p[4] = zero_odds # set the one with 0 to the zero_odds probability, initially 50%, meaning no roll 50% of the time
      logging.debug(f'about to roll some of the sections. {p.shape = }, {p = }, {np.sum(p) = }')
      for inx in np.arange(0, chorale.shape[1], stop): # alter a few of the repetitions to increase surprises
            roll_size = rng.integers(-4, 5) # how much to alter the repetition in either direction
            roll_size = rng.choice(alt_probabilities, p = p)
            # logging.info(inx, roll_size) # document how far that section was altered
            density_function[:,inx : inx + stop] = np.roll(density_function[:,inx : inx + stop], roll_size, axis = 1)
            if rng.random() < .15: # 15% of the time, flip the section after rolling it
                 density_function[:,inx : inx + stop] = np.flip(density_function[:,inx : inx + stop], axis = 1)
                 logging.debug('flipped')
      # logging.info() # end of line
            
      logging.debug(f'after tiling. {density_function.shape = }')
      logging.debug(f'after tiling: {np.sum(density_function) = }')
      logging.debug(f'{octave_array.shape = }, {density_function.shape = }') # octave_array.shape = (8, 6480), density_function.shape = (8, 6500)
      # changed on 5/21/23 - make sure it doesn't mess up the octaves as zeros
      octave_alteration_mask = atu.build_octave_alteration_mask(repeats, voices, chorale, octave_reduce = 2, octave_stretch = 5) # set the probability of each octave being used. Some very low, some very high, but most in the middle 3 choices
      logging.debug('finger_piano_part_glides. octave_alteration_mask buckets: values, counts')
      logging.debug([np.unique(octave, return_counts=True) for octave in octave_alteration_mask])
      logging.debug(f'{octave_alteration_mask.shape = }')
      logging.debug('octave_array prior to spread (values, counts): ')
      logging.debug([np.unique(octave, return_counts=True) for octave in octave_array])
      for voice in np.arange(octave_array.shape[0]):
            for note in np.arange(octave_array.shape[1]):
                  if octave_array[voice, note] > 0: octave_array[voice, note] += octave_alteration_mask[voice, note]
      logging.debug(f'before masking: {np.sum(octave_array) = }')
      logging.debug(f'about to mask the octave array with the density_function: {density_function[:, :octave_array.shape[1]].shape = }')
      octave_array = octave_array * density_function[:, :octave_array.shape[1]] # make the octave go to zero for some percent of the notes
      logging.debug(f'after masking. {np.sum(octave_array) = }')
      logging.debug(f'{notes_features_6.shape = }') #                             0      1        2      3         4         5
      notes_features_6[1] = octave_array #  add_features returns this :np.stack((notes, octaves, gliss, upsample, envelope, velocity), axis = 0)
      notes_features_15 = dmu.piano_roll_to_notes_features(notes_features_6, volume_array, voice_names, tpq, voice_time)
      notes_features_15 = atu.clip_note_features(notes_features_15, voice_time) # make sure the octaves are in range and the volume adjusted per the voice_time dictionary
      # notes_features_15 contains one row for every note: note, oct, glis, ups, env, vel, vol, voice, 
      logging.debug(f'{notes_features_15.shape = }')
      return notes_features_15
# end of finger_piano_part_glides


# define the functions for the long held parts, horns, winds, bowed strings, brass, etc.
def woodwinds_part(chorale_in_cents_slides, glides, repeats, voice_names, voice_time, tpq, volume_function, \
            mask = True, prob_silence = None, octave_reduce = 0, woodwinds_volume = 6):

# woodwinds_part(chorale_in_cents_slides, glides, repeats, brass_section, voice_time, tpq, volume_function[4], mask = mask, prob_silence = prob_silence, octave_reduce = octave_reduce, woodwinds_volume = woodwinds_volume)
      if prob_silence is None:
            prob_silence = [.5, .5]
      if octave_reduce == 0:
            octave_reduce = 2
      logging.debug(f'in woodwinds_part. {chorale_in_cents_slides.shape = }, {glides = }, {repeats = }, {voice_names = } {prob_silence = }')
      voices = voice_names.shape[0] # if you want it to last twice as long, pretend there are twice as many voices: voice_names.shape[0] * 2
      chorale_in_cents_slides = np.repeat(chorale_in_cents_slides, repeats, axis = 1) # make each note repeats making it n times as long on each note.
      glides = np.repeat(glides, repeats, axis = 1)
      logging.debug(f'after repeating each note {repeats = }: {glides.shape = }')
      chorale_in_cents_slides = np.repeat(chorale_in_cents_slides, voices // 4, axis = 0) # make the proper number of voices so each voice gets one track. 
      glides = np.repeat(glides, voices // 4, axis = 0) # to to glides what you just did to chorale_in_cents_slides
      logging.debug(f'after doubling voices: {chorale_in_cents_slides.shape = }, {glides.shape = }')      
      logging.debug(f'{volume_function = }')

      sustain = 15 # was 8                                        # 3216 // (12 * 8) = 34
      volume_array = dmu.build_density_function(volume_function, int(np.ceil(chorale_in_cents_slides.shape[1] / (repeats * sustain)))) # (34,)
      logging.debug(f'{volume_array.shape = }') # volume_array.shape = (10,)
      volume_array = np.clip(np.repeat(volume_array, repeats * sustain, axis = 0), 0, 10)
      volume_array = volume_array[:chorale_in_cents_slides.shape[1]] # truncate it to the length of the chorale
      logging.debug(f'after repeat and clip. {volume_array.shape = }') # volume_array.shape = (1656,), repeats = 12, sustain = 15
      # revised 3/22/23 revised again 5/21/23 to give more control over relative volume of each instrument
      # revised 4/6/23 to move midi_to_notes_octaves earlier in the stack
           
      gls = np.array([[0, 0], [0, 0], [0, 0], [0, 0]]) # this needs to be replaced with one slide for every note in every chord in the piece.
      gls_p = np.array([[.5, .5], [.5, .5], [.5, .5], [.5, .5]])
      ups = np.array([[2, 1],[2, 1],[1, 0],[0, 1]])
      ups_p = np.array([[.5, .5], [.5, .5], [.5, .5], [.5, .5]])
      env = np.array([[1, 16], [6, 9], [0, 5], [9, 6]])
      env_p = np.array([[.5, .5], [.5, .5], [.5, .5], [.5, .5]])
      vel = np.array([[64, 66], [64, 69], [63, 70], [64, 69]]) # how loud the note will be at different points in the piece across all voices.
      vel -= 3 # lower the volume on the woodwinds parts to avoid clipping
      vel_p = np.array([[.5, .5], [.5, .5], [.5, .5], [.5, .5]])
      
      if mask:
            guev_array = np.stack((gls, gls_p, ups, ups_p, env, env_p, vel, vel_p), axis = 0)
            rng.shuffle(guev_array, axis=2)
      else: guev_array = np.stack((gls[0], gls_p[0], ups[0], ups_p[0], env[0], env_p[0], vel[0], vel_p[0]), axis = 0).reshape(8,1,2) # no content for these variables if mask is False
            
      logging.debug(f'{guev_array = }')
      logging.debug(f'In woodwinds. feature array after stack. {guev_array.shape = }') # guev_array.shape = (8, 1, 2)
      # revised 9/1/23 Here is where can I include glides
      # print(f'in woodwinds_part. {chorale_in_cents_slides.shape = }, {glides.shape = }, {repeats = }')
      notes_features_6 = atu.add_features_glides(chorale_in_cents_slides, glides, guev_array)
      logging.debug(f'feature values and counts in this order: notes, octaves, gliss, upsample, envelope, velocity (values, counts)')
      logging.debug([np.unique(feature, return_counts=True) for feature in notes_features_6])
      logging.debug(f'{notes_features_6.shape = }') # notes_features_6.shape = (8, 915, 6) (voices, notes, features)
      if mask:
            octave_array = notes_features_6[1] # all the octaves for all the voices, notes, taken down
            logging.debug(f'in woodwinds_part. {octave_reduce = }')
            # assert octave_reduce == 1, 'octave_reduce must be 1 for woodwinds_part'
            octave_alteration_mask = atu.build_octave_alteration_mask(repeats, voices, chorale_in_cents_slides, octave_reduce = octave_reduce, octave_stretch = 4) 
            logging.debug('woodwinds part. octave_alteration_mask buckets: values, counts')
            logging.debug([np.unique(octave, return_counts=True) for octave in octave_alteration_mask])
            logging.debug(f'{octave_alteration_mask.shape = }')
            logging.debug('octave_array prior to spread (values, counts): ')
            logging.debug([np.unique(octave, return_counts=True) for octave in octave_array])
            for voice in np.arange(octave_array.shape[0]):
                  for note in np.arange(octave_array.shape[1]):
                        if octave_array[voice, note] > 0: octave_array[voice, note] += octave_alteration_mask[voice, note]
            logging.debug(f'after spread: {np.sum(octave_array) = }')
            logging.debug('octave_array after spread (values, counts): ')
            logging.debug([np.unique(octave, return_counts=True) for octave in octave_array])
            # octave_silence_mask = atu.build_long_mask(repeats, voices, chorale_in_cents_slides) 
            octave_silence_mask = atu.build_long_mask(repeats, voices, chorale_in_cents_slides, p1 = prob_silence) # chance of silence is around 99%
            logging.debug(f'{octave_array.shape = }, {octave_silence_mask.shape = }') 
            octave_array = octave_array * octave_silence_mask     
            logging.debug('octave_array after masking (values, counts): ')
            logging.debug([np.unique(octave, return_counts=True) for octave in octave_array])
            notes_features_6[1] = octave_array
      else: 
            notes_features_6[1] -= 1 # take down the octave by one
            # print(f'before incrementing: {volume_array.shape = }, {volume_array[:10] = }')
            volume_array += woodwinds_volume # increase the volume by 6
            # print(f'after  incrementing: {volume_array.shape = }, {volume_array[:10] = }')
      logging.debug(f'{notes_features_6.shape = }')
      notes_features_15 = dmu.piano_roll_to_notes_features(notes_features_6, volume_array, voice_names, tpq, voice_time)
      notes_features_15 = atu.clip_note_features(notes_features_15, voice_time) # make sure the octaves are in range and the volume adjusted per the voice_time dictionary
      logging.debug(f'{notes_features_15.shape = }')
      return notes_features_15
# end of woodwinds_part


# 
# ### This is the main note generating module
def initialize_chorale_and_instruments(chorale, root, mode, version, repeats, double_ending = True):
    logging.debug(f'In initialize_chorale_and_instruments. {chorale.shape = }, {version = }')
    if mode == 'minor': # D G C F Bb Eb
        if root in ([2,7,0,5,10,3]): # minor keys notated with flats d, g, c, f, bb, eb
            keys = atu.set_accidentals(True) # True = flats False = sharps
        else: keys = atu.set_accidentals(False) 
    else:    
        if root in ([7,2,9,4,11,6]): # major keys notated with sharps" G D A E B, F#
            keys = atu.set_accidentals(False) # True = flats False = sharps
        else: keys = atu.set_accidentals(True) 
    
    logging.debug(f'{chorale.shape = }, {keys[root] = }, {mode = }')
    # chorale = chorale[:,0:32] # if you want only some notes [102, 132, 140, 141]
    # chorale = np.array([[0, 7, 4, 0], [9, 4, 0, 9], [2, 9, 5, 2], [7, 7, 2, 11],[0, 7, 4, 0]]).T + 60 # keenan comma pump
    logging.debug(f'sliced chorale: {chorale.shape = }')
    logging.debug(f'you should have successfully read the corpus into a numpy array by this point.')
    voice_time = atu.init_voice_time()
    logging.debug(f'average midi number for each voice (SATB): {[round(np.average(voice),2) for voice in chorale] = }') # sanity check
    logging.debug(f'{repeats = }')
    # repeats = 2 # set it to 2 for testing to make sure it sounds good.
    # remember to come back here and uncomment this next line that creates an exteded duration ending
    logging.debug(f'This is what will be added at the end of the chorale. {chorale.shape = }, {chorale[:,-1]= }')
    if double_ending: 
        chorale = np.concatenate((chorale, np.repeat(chorale[:,-1], repeats, axis = 0).reshape(4, repeats)), axis = 1) # add a bit at the end so you make sure you have a nice bunch of repeated chords at the end. Fade out later
    logging.debug(f'after adding the last bit. {chorale.shape = }')
    # initialize the instrument arrays
    dmu.init_voice_start_times(voice_time) # start from the beginning - set all instruments to start at time zero
    
    # Instruments to use in csound - place the higher instruments early in the array, bass later. Use this model: SS AA TT BB 
    finger_pianos = np.array(['fing1', 'fing2', 'fing3', 'fing4', 'fing5', 'fing6', 'bfin1', 'bfin2'])
    wood_winds = np.array(['flut1', 'clar1', 'oboe1', 'oboe2', 'frnh1', 'frnh2', 'basn1', 'basn2'])
    pizz_strings = np.array(["vlip1", "vlip2", "vlip3", "vlip4", "vlap1", "vlap2", "celp1", "celp2"]) 
    bowed_strings = np.array(["vliv1", "vliv2", "vliv3", "vliv4", "vlav1", "vlav2", "celv1",  "celv2"])
    brass_section = np.array(["trmp1", "trmp2", "trmp3", "trmp4", "trmb1", "trmb2", "tuba1", "tuba2"])
    perc_guitar = np.array(["xylp1", "mari1", "vibp1", "harp1", "ebss1", "stri1", "bgui1", "long1"])
    # Choose the notes that you would like to anchor in place and not allow to drift
    unique_note_names, count_of_note_names = np.unique(np.array([voice % 12 for voice in chorale]), return_counts=True)
    logging.debug(f'all notes used in this MIDI file: {unique_note_names}\nNames of the notes: {keys[unique_note_names]}\nHow often each note appears in the chorale: {count_of_note_names}')
    return(chorale, repeats, voice_time, keys, finger_pianos, wood_winds, pizz_strings, bowed_strings, brass_section, perc_guitar)
# end of initialize_chorale_and_instruments


# ## Select the notes that you don't want to move around
# ### Anchor up to 12 notes in place based on the values in top_notes
# <p>Choose these carefully so they don't cause conflicts between them. The algorithm will transpose any chord that has the anchor notes to the specified cent value, starting with the first one in the array, and continuing to the later ones if one of the first one's aren't found. </p>
# <p>My recommendation is to start with just one anchor note, the root key of the piece. For example, of the root key is A, then pick midi note 9 at 900 cents. They run the whole notebook to completion and listen to the results. Take a look at the reports that are created to see what the most common cent values are. The notebook will automatically find the most common midi values, but not the cent values that the algorithm will tend to choose. Those will be obvious from the report at the end of the notebook.</p>
# <p>Replace these default cent values with ones that make sense in this key. For example, you might find that the most common cent values are 900, 86, and 594 for A, C#, F#. Use those to populate the top_notes array, then run the algorithm to completion again. See if there are other cent values that appear more often, and include those in the top_notes array. I usually found that six notes is the maximum I could anchor. No additional anchor notes would ever have an effect. </p>
# To limit to just the first of the top notes, use this code
# <code>
# top_notes = top_notes[:, :1]
# </code>
# After running the algorithm several times, and gradually anchoring more notes you will end up with a top_notes array like this:
# <code>
# top_notes[1] = np.array([900, 402, 86, 1104, 584, 788]) # choose the most commonly used cent values. Come back and refine over time.
# </code>
# 


def set_probabilities(mask):        # (repeats, quantization): # we no longer use repeats in this function and quanitzation is gone
      # set the probabilities that notes will sound using subtractive synthesis
      # How would the different values for repeats and quantization affect the construction of the two probabilities?  
      # I haven't decided if I want to do this. My current goal is to enable changing it several times during the piece,  
      #  kind of like the volume_function, but not linked to the volume_function.   
      #
      # probs only affects the finger_piano_part prob_silence only affects the woodwinds part    
      start = 0.001
      stop = 0.20
      step = rng.uniform(low = 0.02, high = 0.07) # all values are equally likely.
      if rng.integers(8) == 0: # for every 8 pieces, up the odds by 3x make finger_piano_part more dense
            step *= 3
            stop *= 3
            stop = np.clip(stop, 0, 1)
            logging.debug(f'increased the finger_piano_part of probs odds by 3. {round(stop,4) = }')
      elif rng.integers(10) == 0: # for every 10 pieces, up the odds by 6x
            step *= 6
            stop *= 6
            stop = np.clip(stop, 0, 1)
            logging.debug(f'increased the finger_piano_part odds of probs by 6. {round(stop,4) = }')
      elif rng.integers(8) == 0: # for every n pieces, decrease the odds by nx
            step /= 4
            stop /= 4
            logging.debug(f'decreased the finger_piano_part odds of probs by 4, {round(stop,4) = }')
      probs = np.array([(1 - prob, prob) for prob in np.arange(start, stop, step)])
      if probs.shape[0] < 5: 
            probs = np.tile(probs, (2, 1))
            logging.debug(f'probs had too few elements. Tiled by 2: {probs.shape = }')
      probs = rng.permutation(probs, axis = 0) # permute it before using it.
      sum_of_probs = np.array([np.sum(prob) for prob in probs])
      assert sum_of_probs.all() == 1, logging.info(f'{probs = } needs to sum each of the elements to 1. Failed') 
      assert (np.max(probs[:,1]) < 1 and np.min(probs[:,1]) > 0), logging.info(f'{probs = } make sure probabilities do not include numbers greater than 1 or less than 0.\n Failed. {start = }, {stop = }, {round(step,4) = }')
      
      # prob_silence only affects woodwinds_part
      max_silence = rng.uniform(low = 0.85, high = 0.95) # was low = 0.90 high was 0.95 then 0.99
      if rng.integers(5) == 0:
            max_silence -= .1 # set it to less silent
            logging.debug(f'decreased woodwinds_part odds. reduced max_silence by .1. {round(max_silence,4) = }')
      elif rng.integers(10) == 0:
            max_silence -= .2 # set it to 70% silent
            logging.debug(f'decreased woodwinds_part odds. reduced max_silence by .2. {round(max_silence,4) = }')
      elif rng.integers(18) == 0: # for every 8, now 18 pieces, set the silence to a higher value
            max_silence = rng.uniform(low = 0.95, high = 0.99)
            logging.debug(f'decreased woodwinds_part odds. {round(max_silence,4) = }')      

      if mask: prob_silence = [max_silence, 1 - max_silence] 
      else: 
            max_silence = 0
            prob_silence = [1, 0] # if mask is False, then there is no masking of notes
      assert np.sum(prob_silence) == 1.0, logging.debug(f'prob_silence needs to sum to 1. {np.sum(prob_silence) = }, {prob_silence = }') 
      assert (np.max(prob_silence) <= 1 and np.min(prob_silence) >= 0), logging.debug(f'{prob_silence = } needs to make sure probabilities do not include numbers greater than 1 or less than 0. Failed. {max_silence = }')
      return probs, step, prob_silence, max_silence       


# this function takes the original chorale array and expands it dramatically. It is only called once per chorale.
def expand_chorale(repeats, chorale_in_cents_slides, glides, stored_gliss, voice_time, finger_pianos, wood_winds, pizz_strings, bowed_strings,\
      brass_section, mod, perc_guitar, mask=True, wood=True, fing=True, tpq=0, octave_reduce=0, woodwinds_volume=8, include_instruments=[],\
      print_only=10, limit=0):

    # send the arrays to the file new_output.csd which csound will convert to a wave file to make music
    # duration, volume_function = expand_chorale(repeats, chorale_in_cents, chorale_in_cents_slides, glides, stored_gliss, voice_time, \
    # finger_pianos, wood_winds, pizz_strings, bowed_strings, brass_section, perc_guitar, \
    #     mask = mask, fing = fing, wood = wood, octave_reduce = octave_reduce, woodwinds_volume = woodwinds_volume)
    # set the time per quarter note if not specified in the default parameter tpq   
    logging.debug(f'In expand_chorale. {chorale_in_cents_slides.shape = }, {glides.shape = }, {stored_gliss.shape = } {include_instruments = }')
    if tpq == 0:
        tpq = 0.25
    # set the default value for octave_reduce
    if octave_reduce == 0:
        octave_reduce = 2
    quantization = 5 # this is only used to influence the tempo, it's not actually quantizing anything. 8 went too far (fast)
    # choose the tempo based on how many times the notes are repeated
    if repeats * quantization > 65:
        tempo = rng.choice(np.arange(115, 120, 4)) # choose from any number in a set of 120, 124, 128, 132
    elif repeats * quantization > 40:
        tempo = rng.choice(np.arange(90, 115, 4)) # choose from any number in a set of 102, 106, 110, 114, 118
    elif repeats * quantization > 30:
        tempo = rng.choice(np.arange(70, 90, 4)) # choose from any number in a set of 80, 84, 88, 92, 96, 100
    else: tempo = rng.choice(np.arange(40, 70, 8)) # choose from any number in a set of 40, 48, 56, 64, 72,
    if not fing: tempo = 24 # 48
    print(f'{repeats = }, {quantization = }, {repeats * quantization = }, {tempo = }')
    
    # set the probabilities that notes will sound using subtractive synthesis
    probs, step, prob_silence, max_silence = set_probabilities(mask) 
    # logging.info(f'probabilities: steps\tstep\tarp max\tarp avg\twinds odds')
    logging.info(f'probabilities: {probs.shape[0] = }, {round(step,4) = }, {round(np.max(probs[:,1]),4) = }, {round(np.average(probs[:,1]),4) = }, {round(1 - max_silence, 4) = }')
    
    
    # build the volume masks for different instrument clusters
    logging.debug(f'{mask = }')
    if mask: volume_function = np.array([
                    [7,7,0,2,0,0,0,3,5],  # finger_pianos  0
                    [5,0,0,4,0,3,5,3,5],  # wood_winds     1
                    [0,0,3,0,7,5,0,3,6],  # pizz_strings   2   
                    [0,0,0,0,7,0,0,3,5],  # bowed_strings  3
                    [0,5,5,0,0,3,2,3,6],  # brass          3
                    [0,0,3,7,1,1,7,3,7]]) # perc_guitar  4 # 9/20/23, reduced the upper numbers by 1. 8 became 7, and so forth. Trying to reduce clipping.
    else: volume_function = np.full((6, 9), 2,dtype = int)
    logging.debug(f'before shuffle: {[np.sum(vol) for vol in volume_function.T] = }')
    end_value = volume_function.T[-1].reshape(-1,1)
    volume_function = volume_function[:,np.random.permutation(volume_function.shape[1] - 1)]
    volume_function = np.concatenate((volume_function, end_value), axis = 1)
    logging.debug(f'after shuffle: {[np.sum(vol) for vol in volume_function.T] = }')
    
    # initialize the notes_features_15 array that will accumulate the csound notes array for each instrument cluster.
    #                              0  1    2     3    4     5     6      7       8    9      10        11    12     13     14
    # notes_features_15 structure: 1, dur, hold, vel, note, octv, voice, stereo, env, glis1, upsample, renv, glis2, glis3, volume 
    notes_features_15 = np.empty((0,15), dtype = int) # start with an empty array you can concatenate onto.
    if fing:
        notes_features_15 = np.concatenate((notes_features_15, finger_piano_part_glides(chorale_in_cents_slides, glides, repeats, finger_pianos, voice_time, tpq, volume_function[0], probs = probs)), axis = 0)
        notes_features_15 = np.concatenate((notes_features_15, finger_piano_part_glides(chorale_in_cents_slides, glides, repeats, perc_guitar, voice_time, tpq, volume_function[5], probs = probs)), axis = 0)
        notes_features_15 = np.concatenate((notes_features_15, finger_piano_part_glides(chorale_in_cents_slides, glides, repeats, pizz_strings, voice_time, tpq, volume_function[2], probs = probs)), axis = 0)
    
    if wood:
        if mask:
            notes_features_15 = np.concatenate((notes_features_15, woodwinds_part(chorale_in_cents_slides, glides, repeats, brass_section, voice_time, tpq, volume_function[4], mask = mask, prob_silence = prob_silence, octave_reduce = octave_reduce, woodwinds_volume = woodwinds_volume)), axis = 0)
            notes_features_15 = np.concatenate((notes_features_15, woodwinds_part(chorale_in_cents_slides, glides, repeats, bowed_strings, voice_time, tpq, volume_function[3], mask = mask, prob_silence = prob_silence, octave_reduce = octave_reduce, woodwinds_volume = woodwinds_volume)), axis = 0)
            notes_features_15 = np.concatenate((notes_features_15, woodwinds_part(chorale_in_cents_slides, glides, repeats, wood_winds, voice_time, tpq, volume_function[1], mask = mask, prob_silence = prob_silence, octave_reduce = octave_reduce, woodwinds_volume = woodwinds_volume)), axis = 0)
        else:
            notes_features_15 = np.concatenate((notes_features_15, woodwinds_part(chorale_in_cents_slides, glides, repeats, brass_section, voice_time, tpq, volume_function[4], mask = mask, prob_silence = prob_silence, octave_reduce = octave_reduce, woodwinds_volume = woodwinds_volume)), axis = 0)
            logging.debug(f'if wood. {notes_features_15.shape = }')
            notes_features_15 = np.concatenate((notes_features_15, woodwinds_part(chorale_in_cents_slides, glides, repeats, wood_winds, voice_time, tpq, volume_function[1], mask = mask, prob_silence = prob_silence, octave_reduce = octave_reduce, woodwinds_volume = woodwinds_volume)), axis = 0)
            logging.debug(f'if wood. {notes_features_15.shape = }')
    # now that you have the voices, assign note start times from durations of notes in a voice
    notes_features_final, voice_time = dmu.fix_start_times(notes_features_15, voice_time)
    print(f'{notes_features_final.shape = }')
    # print out the duration of each voice by voice if it played any notes.
    if voice_time['fing1']['start'] > 0: print("finger_pianos: ", *[(inst, dmu.format_seconds_to_minutes((voice_time[inst]["start"] * 60) / tempo + 3)) for inst in finger_pianos if voice_time[inst]["start"] > 0],sep='\t')
    if voice_time['flut1']['start'] > 0: print("wood_winds: ", *[(inst, dmu.format_seconds_to_minutes((voice_time[inst]["start"] * 60) / tempo + 3)) for inst in wood_winds if voice_time[inst]["start"] > 0],sep='\t')
    if voice_time['vlip1']['start'] > 0: print("pizz_strings: ", *[(inst, dmu.format_seconds_to_minutes((voice_time[inst]["start"] * 60) / tempo + 3)) for inst in pizz_strings if voice_time[inst]["start"] > 0],sep='\t')
    if voice_time['trmp1']['start'] > 0: print("brass_section: ",*[(inst, dmu.format_seconds_to_minutes((voice_time[inst]["start"] * 60) / tempo + 3)) for inst in brass_section if voice_time[inst]["start"] > 0], sep = '\t')

    # limit = 60 * 45 # only send the first xxx seconds to csound just to see if it's in the right universe 
    # of possibilities. zero means no limit. 60 * 45 is 45 minutes, which is an arbitrary large number that will certainly come back to bite me.
    # send the arrays to the file new_output.csd which csound will convert to a wave file to make sounds
    logging.debug(f'about to update_gliss_table with {stored_gliss.shape = }')
    tables = dmu.update_gliss_table(stored_gliss, stored_gliss.shape[0])
    logging.debug(f'back from update_gliss_table with {stored_gliss = }, {tables = }')
    print(f"Final list of notes with all features: {notes_features_final.shape = }, and {include_instruments = }. {CSD_FILE = }, {print_only = }")
    result = dmu.send_to_csound_file(notes_features_final, voice_time, CSD_FILE, tempos='t0 '+str(tempo), path_to_output="new_output.csd",\
            limit=limit, tempo=tempo, print_only=print_only, include_instruments=include_instruments) 
    print(f'Back from send_to_csound_file. {result.shape = }')
    # report how long each instrument cluster plays for

    seconds_fp = voice_time[finger_pianos[0]]["start"] # how many seconds will it take to play the piece
    seconds_wd = voice_time[wood_winds[0]]["start"]
    seconds_ps = voice_time[pizz_strings[0]]["start"]
    seconds_bs = voice_time[bowed_strings[0]]["start"]
    seconds_bg = voice_time[perc_guitar[0]]["start"]
    seconds_br = voice_time[brass_section[0]]["start"]
    duration = round(np.max((seconds_fp, seconds_wd, seconds_ps, seconds_bs, seconds_bg, seconds_br)) * 60 / tempo + 6,0)
    logging.debug(f'duration in seconds: {duration}')
    dur_short = str(dmu.format_seconds_to_minutes(duration))[3:8]
    # dur_short = dur_short[3:8] # 00:24:59.000 just the minutes and seconds
    logging.debug(f'duration: {dur_short}, {tempo = }')
    avg_probs = round(np.average(probs[:,1]),2)
    if not fing: avg_probs = 1.0
    mod = f'{mod}_a{avg_probs:.2f}_w{round(1 - max_silence, 2):.2f}_d{dur_short}_t{tempo:03}'
    mod = atu.windows_compliant_filename(mod) # get rid of the windows invalid characters in the file name
    return duration, volume_function, mod
# end of expand_chorale



def play_csound(csound = True, play = False):
	# os.system(f'play ~/Music/starting_csound.wav')
	result = 0
	if csound:
		logging.debug(f'logging csound output to csound_{CS_LOGNAME}')
		result = os.system(f'csound new_output.csd -Ocsound_{CS_LOGNAME}') # give it a log file to write csound messages to.
		result = os.system(f"grep 'invalid|replacing|range|error|cannot|rtevent|overall' -E csound_{CS_LOGNAME}") # inspect the log for important information
	if play: result = os.system(f'play {WAVE_DIR}/ball8.wav')
	
	return result



def trim_csound(version, duration, trim = True):
    logging.debug(f'{version = }')
    result = 0  
    if trim: # replace the duration and the input directory. Csound doesn't read sound files from the SSDIR. 
        print(f'In trim_csound. {duration = }')
        result = os.system(f"sed -i 's/replaceme/{duration}/' {CSD_C_FILE}") # change the duration field in the csound convolution operation to the length in seconds of the wave file.
        print(f"Sent this to os.system. sed -i s/replaceme/{duration}/ {CSD_C_FILE}. {result = }")
      #   print(f'after sed: {duration = }')
      #   result = os.system(f"sed -i 's@WAVE_DIR@{WAVE_DIR}@' {CSD_C_FILE}") # change the input file locations in the convolution csound input file
      #   print(f"Sent this to os.system. sed -i s@WAVE_DIR@{WAVE_DIR}@ {CSD_C_FILE}. {result = }")
        command = f'sh {TRIM_SCRIPT} ball9 {version} {CS_SOURCE_DIR} {UPLOADS_DIR}'
        print(f'sending command to exectute the trim script:\n{command}')
        result = os.system(command) # trim.sh - convolve and trim, convert to mp3
        result = os.system(f"sed -i 's/{duration}/replaceme/' {CSD_C_FILE}") # change it back to what it was previously after you finish the {TRIM_SCRIPT} operation
        print(f'Sent this to os.system. sed -i s/{duration}/replaceme/ {CSD_C_FILE}. {result = }')
      #   result = os.system(f"sed -i 's@{WAVE_DIR}@WAVE_DIR@' {CSD_C_FILE}") # change the input and output file locations
      #   print(f'Sent this to os.system. sed -i s/{duration}/replaceme/ {CSD_C_FILE}. {result = }')
    else: print(f'Please note that you set {trim = } which means it will not be convolved.') 
#     np.save(version, chorale_in_cents) # save a copy of the chorale_in_cents with cent values and octaves for the tuned chorale.
    return result



def display_volumes(volume_function, instrument_labels = None):
    if instrument_labels is None:
        instruments_labels = ["finger_pianos", "wood_winds", "pizz_strings", "bowed_strings", "brass_section", "perc_guitar"]
    for vf in volume_function:
        # print(f'{vf = }') # array([7, 7, 1, 3, 1, 1, 1, 4, 6]) # 9 elements, could be another number
        sustain = 15 
        repeats = 9
        volume_array = dmu.build_density_function(vf, int(np.ceil(4004 / (repeats * sustain)))) 
        volume_array = np.clip(np.repeat(volume_array, repeats * sustain, axis = 0), 0, 10) # then repeat each element so it stays in place for a long time, and lasts the whole piece long.
        plt.plot(range(volume_array.shape[0]), volume_array)
        
    # Put a legend to the right of the current axis    
    ax = plt.subplot(111)
    box = ax.get_position()
    ax.set_position([box.x0, box.y0, box.width * 0.8, box.height])
    ax.legend(instruments_labels, loc='center left', bbox_to_anchor=(1, 0.5))
    # show the chart
    plt.show()



# see if you could have reduced the quantizer and still preserve all the notes. 
# returns true if there is at least one 1/16th note in the chorale.
def check_quantizer(chorale):
    found = 0
    for voice_num, note in zip(count(0,1), chorale):
        # print(f'{voice_num = }, {note.shape = }')
        prev_note = -1
        for chord_num, this_note in zip(count(0,1), note):
            if this_note != prev_note:
                if chord_num != chord_num // 2 * 2: # if the chord_num is odd, let me know about it.
                    print(f'measure {(chord_num - 1) // 16} beat {(chord_num - 1) % 16}')
                    print(f'chord_num = {chord_num - 1}, {voice_num = }\t{note[chord_num - 1]}')
                    print(f'{chord_num = }, {voice_num = }\t{this_note}')
                    print()
                    found += 1
                prev_note = this_note
    return found 


# # Process the chorale to csound output
# This is the cell that does all the work described in the functions created in earlier cells.
# 1.  Assign the chorale to be processed. This notebook supports of the chorales from the St. John Passion of J.S. Bach. Other chorales can be called, but they first must be studied to determine what cent values should be anchored in place to prevent drift. 
# 2.  Optionally show the sheet music display of the chorale as retrieved from the Music21 corpus.
# 3.  Tune the chorale to the optimal cent values for each note. 
# 4.  Expand the chorale by increasing the duration, holding notes longer, and arpeggiating some voices to provide rhythm.
# 5.  Send the results to Csound to generate a wav file.
# 6.  Send the wav file back through a different csound processor that convolves the wav file with an impulse response file from a cathedral in Madrid.
# 7.  Display a chart of the volumes of each instrument over time.


top_notes_dictionary = {} # These are some of the chorales in the wedding chorales. 
# https://en.wikipedia.org/wiki/List_of_chorale_harmonisations_by_Johann_Sebastian_Bach#BWV_253%E2%80%93438
top_notes_dictionary["bwv253"] = np.array([[0],[0]])
top_notes_dictionary['bwv254'] = np.array([[0],[0]])
top_notes_dictionary["bwv255"] = np.array([[0],[0]])
top_notes_dictionary["bwv256"] = np.array([[0],[0]])
top_notes_dictionary["bwv257"] = np.array([[0],[0]])
top_notes_dictionary["bwv258"] = np.array([[0],[0]])
top_notes_dictionary["bwv260"] = np.array([[0],[0]])
top_notes_dictionary["bwv261"] = np.array([[0],[0]])
top_notes_dictionary["bwv262"] = np.array([[0],[0]])
top_notes_dictionary["bwv263"] = np.array([[0],[0]])
top_notes_dictionary["bwv264"] = np.array([[0],[0]])
# np.save(numpy_dir + "/" + version, top_notes_dictionary[version])
root = 0



# these are the chorals in the St. John Passion
top_notes_dictionary['bwv245.11'] = np.array([[0],[0]])
top_notes_dictionary['bwv245.14'] = np.array([[0],[0]])
top_notes_dictionary['bwv245.15'] = np.array([[0],[0]])
top_notes_dictionary['bwv245.17'] = np.array([[0],[0]])
top_notes_dictionary['bwv245.22'] = np.array([[0],[0]])
top_notes_dictionary['bwv245.26'] = np.array([[0],[0]])
top_notes_dictionary['bwv245.28'] = np.array([[0],[0]])
top_notes_dictionary['bwv245.3'] = np.array([[0],[0]])
top_notes_dictionary['bwv245.37'] = np.array([[0],[0]])
top_notes_dictionary['bwv245.40'] = np.array([[0],[0]])
top_notes_dictionary['bwv245.5'] = np.array([[0],[0]])



get_ipython().system('ls -lth /home/prent/Dropbox/Tutorials/TonicNet/bwv254top-notes.npy')
top_notes = np.load('/home/prent/Dropbox/Tutorials/TonicNet/bwv254top-notes.npy')
print(f'{top_notes = }')



for version in top_notes_dictionary:
      try:
            file_name = os.path.join(numpy_dir, f'{version}top-notes.npy')
            print(f'Loading data from {file_name = }')
            top_notes_dictionary[version] = np.load(file_name)
            
      except OSError:
            print(f'top_notes_dictionary file not there, Initializing the array to [[{root}],[{root * 100}]]')
            top_notes_dictionary[version] = np.array([[root],[root * 100]])


print(f'{base_dir = }, {numpy_dir = }')
top_notes_dictionary = {} # These are some of the chorales in the wedding chorales. 
# https://en.wikipedia.org/wiki/List_of_chorale_harmonisations_by_Johann_Sebastian_Bach#BWV_253%E2%80%93438
top_notes_dictionary["bwv253"] = np.array([[0],[0]])
top_notes_dictionary['bwv254'] = np.array([[0],[0]])
top_notes_dictionary["bwv255"] = np.array([[0],[0]])
top_notes_dictionary["bwv256"] = np.array([[0],[0]])
top_notes_dictionary["bwv257"] = np.array([[0],[0]])
top_notes_dictionary["bwv258"] = np.array([[0],[0]])
top_notes_dictionary["bwv260"] = np.array([[0],[0]])
top_notes_dictionary["bwv261"] = np.array([[0],[0]])
top_notes_dictionary["bwv262"] = np.array([[0],[0]])
top_notes_dictionary["bwv263"] = np.array([[0],[0]])
top_notes_dictionary["bwv264"] = np.array([[0],[0]])
root = 0
for version in top_notes_dictionary:
      try:
            file_name = numpy_dir + "/" + version + 'top-notes' + '.npy'
            print(f'loading {file_name = }',end=' ')
            top_notes_dictionary[version] = np.load(file_name)
            print(f'succeeded')
      except OSError:
            print(f'\ntop_notes_dictionary file not there, Initializing the array to [[{root}],[{root * 100}]]')
            top_notes_dictionary[version] = np.array([[root],[root * 100]])
      top_notes = top_notes_dictionary[version]
      print(f'top notes for {version}:')
      print(*[note for note in top_notes[0]], sep = '\t')
      print(*[keys[note] for note in top_notes[0]], sep = '\t')
      print(*[cent_value for cent_value in top_notes[1]], sep = '\t')



for version in top_notes_dictionary:
      print(f'{version = }')



# save the full top_notes_dictionary value with all 12 notes. Or as many as are needed.
# value and counts come out of the print_interval_cents_report function
# this could be improved. If two midi notes have two different cent values close together, 
# you should combine their counts and move them up based on the combined counts. Sounds complicated
def save_top_note_array(chorale_in_cents_octaves):

      midi_values = np.ones((12), dtype = int) * 13
      cent_values = np.ones((12), dtype = int) * 1300
      inx = 0
      
      value, counts = np.unique(chorale_in_cents_octaves[:,:,0].T, return_counts = True)
      for v, c in zip(value[np.argsort(counts,axis=0)[::-1]], counts[np.argsort(counts, axis=0)[::-1]]):
            if inx < 12: # already saved a value here
                  # print(f'{np.array([int(round(v / 100,0)), v])}')
                  # if we haven't already stored a cent value for a midi number, save this tuple as a new midi,cent
                  if round(v / 100, 0) % 12 in midi_values:
                        logging.debug(f'already found midi note number {int(round(v / 100,0) % 12)} with higher probability')
                  else:
                        midi_values[inx] = int(round(v / 100,0)) % 12
                        cent_values[inx] = v
                        logging.debug(f'found notes that round to midi value # {inx = }, {midi_values[inx] = }, {cent_values[inx] = }')
                        inx += 1
      arr = np.array([midi_values[:inx], cent_values[:inx]])
      # I need to delete the file if it exists, because maestral doesn't support rewriting a file without creating a new one as a conflicted copy.
      path_to_output = os.path.join(numpy_dir, version + 'top-notes')
      try:
            os.remove(path_to_output)
      except OSError:
            logging.debug(f'file {path_to_output} does not exist. No need to delete it.')
      np.save(path_to_output, arr) # saved under the name bwv263top-notes.npy 
      logging.debug(f'{arr = }')
      print(f'{arr.shape = } saved to {version}')  



def print_cache_report():
      # Load the current cache values achieved from atu.adaptive_tuning_util.py and print the non-empty ones
      command = f'grep total_cache_count_sr slide_tuning.log | tail -n 2'
      result = os.system(command)
      print(f'result of {command}: {result = }')
      command = f'grep total_cache_count_sc slide_tuning.log | tail -n 2'
      result = os.system(command)
      print(f'result of {command}: {result = }')

      cache_sr, total_cache_count_sr, non_cached_count_sr, cache_fi, total_cache_count_fi, non_cached_count_fi, cache_sc,total_cache_count_sc, non_cached_count_sc, cache_fc, total_cache_count_fc, non_cached_count_fc = atu.query_cache_values()
      
      print(f'{len(cache_sr) = }, {len(cache_sc) = }, {len(cache_fi) = }, {len(cache_fc) = },') # why is it always 0 for all four? 
      total_access = total_cache_count_sr + non_cached_count_sr
      if total_access > 0:
            print(f'for select_ratios function: {total_cache_count_sr = }, {non_cached_count_sr = }, cached: {round(total_cache_count_sr/total_access * 100,1)}%, non-cached: {round(non_cached_count_sr/total_access * 100,1)}%')
      total_access = total_cache_count_sc + non_cached_count_sc
      if total_access > 0:
            print(f'for score_chords function: {total_cache_count_sc = }, {non_cached_count_sc = }, cached: {round(total_cache_count_sc/total_access * 100,1)}%, non-cached: {round(non_cached_count_sc/total_access * 100,1)}%')
      total_access = total_cache_count_fi + non_cached_count_fi
      if total_access > 0:
            print(f'for find_intervals function: {total_cache_count_fi = }, {non_cached_count_fi = }, cached: {round(total_cache_count_fi/total_access * 100,1)}%, non-cached: {round(non_cached_count_fi/total_access * 100,1)}%')
      total_access = total_cache_count_fc + non_cached_count_fc
      if total_access > 0:
            print(f'for hard_problems_v2 function: {total_cache_count_fc = }, {non_cached_count_fc = }, cached: {round(total_cache_count_fc/total_access * 100,1)}%, non-cached: {round(non_cached_count_fc/total_access * 100,1)}%')


# this is a simulated annealing method. Best results so far by a small amount
# provide a list of probabilities that favors the first elements of the array 
# the higher the r value, the more uniform the distribution 
# for low values of r (0.1) the standard deviation is 8.4, meaning a wide distribution
# for high values of r (0.75) the standard deviation is 3.4 
# for value of 1.0, the standard deviation is 1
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

def tune_chord_sim_anneal(chord, ratio_factor, limit_max, tonal_diamond, top_notes, chord_num, original_12, \
            initial_temperature=1000.0, cooling_rate=0.95, max_attempts=1000, max_intervals = 15, r_value=0.3):
      current_solution = np.copy(chord)
      current_score = atu.score_chord_cents_v2(current_solution, tonal_diamond)

      temperature = initial_temperature
      attempts = 0
    
      while temperature > 1 and attempts < max_attempts:
            # Generate a new solution by making a random change to the current solution
            new_solution = np.copy(current_solution)
            for inx in combinations(np.arange(4, dtype=int), 2): # (0 1),(0 2),(0 3),(1 2),(1 3),(2 3)
                  interval = np.array([new_solution[inx[0]], new_solution[inx[1]]]) # interval to optimize
                  # choose the valid ratios for this interval, ratio_factor, tonal_diamond, and limit_max
                  interval_indices, cent_moves = atu.select_ratios(interval, ratio_factor, tonal_diamond, limit_max=limit_max)
                  choose_from = np.min([len(interval_indices), max_intervals]) # how many indices are there to choose from?
                  if choose_from > 1:
                        if temperature < initial_temperature // 2: # if more than 1/2 through narrow the search
                        # if there are some alternatives, pick one. this one favors the best ones more than the worse ones
                              suggested_inx = rng.choice(np.arange(choose_from), p=_choose_probabilities(choose_from,r=r_value))
                        else: suggested_inx = rng.choice(np.arange(choose_from)) # don't favor the first ones.
                        # I need to sometimes do this and sometimes do the other, based on the temperature
                  else:
                        suggested_inx = 0 
                  
                  suggested_interval = cent_moves * tonal_diamond[interval_indices[suggested_inx], 1]
                  new_solution[inx[1]] = (interval[0] + suggested_interval) % 1200

            new_score = atu.score_chord_cents_v2(new_solution, tonal_diamond)

            # Calculate the acceptance probability
            if new_score < current_score or np.random.rand() < np.exp((current_score - new_score) / temperature):
                  current_solution = new_solution.copy()
                  current_score = new_score

            # Cool down the system
            temperature *= cooling_rate # as it cools, choose fewer random values and more optimal ones
            attempts += 1
      # This is where we need to check the transposition based on surrounding notes
      current_solution, _ = atu.transpose_top_notes(current_solution, top_notes, chord_num, original_12)
      # logging.info(f'Ending tune_chord_sim_anneal. {temperature = }, {attempts = }, {current_solution = }, {current_score = }')
      if temperature > 1: print(f'{attempts = }') # if temperature never reached less than 1, we need to increase max_attempts
      return current_solution, current_score

def roll_and_tune(chord, ratio_factor, limit_max, tonal_diamond, top_notes, chord_num, original_12, cooling_rate, \
                  initial_temperature, max_attempts, max_intervals, r_value, rolls = 2):
      
      temp_cent = np.zeros([rolls, 4], dtype=int)
      temp_score = np.zeros(rolls, dtype=int)

      for roll_num in np.arange(rolls):
            temp_cent[roll_num], temp_score[roll_num] = tune_chord_sim_anneal(chord, ratio_factor, limit_max, tonal_diamond, \
                  top_notes, chord_num, original_12, initial_temperature=initial_temperature, cooling_rate=cooling_rate, \
                  max_attempts=max_attempts, max_intervals=max_intervals, r_value=r_value)   
            chord = np.roll(chord, roll_num)

      best_temp_score_inx = np.argmin(temp_score)

      return temp_cent[best_temp_score_inx], temp_score[best_temp_score_inx]

def perm_and_tune(chord, ratio_factor, limit_max, tonal_diamond, top_notes, chord_num, original_12, cooling_rate, \
            initial_temperature, max_attempts, max_intervals, r_value, rolls):
      
      temp_cent = np.zeros([24, 4], dtype=int)
      temp_score = np.zeros(24, dtype=int)

      for perm_num, perm in zip(count(0,1), permutations(np.arange(4))):
            temp_cent[perm_num], temp_score[perm_num] = tune_chord_sim_anneal(chord[[perm]][0], ratio_factor, limit_max, tonal_diamond, top_notes, chord_num, \
                  original_12, initial_temperature=initial_temperature, cooling_rate=cooling_rate, max_attempts=max_attempts, max_intervals=max_intervals, \
                  r_value=r_value)
            
      best_temp_score_inx = np.argmin(temp_score)
      return temp_cent[best_temp_score_inx], temp_score[best_temp_score_inx]

# parallel using mp.Pool and pool.starmap
def tune_chords_parallel_pool(chord_sequence, chorale, ratio_factor, limit_max, tonal_diamond, top_notes, \
            cooling_rate=0.99, initial_temperature=5000.0, max_attempts=10000, max_intervals=15, r_value=0.5, num_cores=4, perm=False, rolls=2):
      print(f'In tune_chords_parallel_pool. {chord_sequence.shape = }, {chorale.shape = }')
      pool = mp.Pool(processes=num_cores)

      # We create a list of tuples, where each tuple contains the arguments for the roll_and_tune function for a specific chord.
      chord_arguments = [(chord.copy(), ratio_factor, limit_max, tonal_diamond, top_notes, chord_num, original_12, \
            cooling_rate, initial_temperature, max_attempts, max_intervals, r_value, rolls) \
                  for chord_num, chord, original_12 in zip(count(0,1), chord_sequence, chorale)]
      # print(f'{chord_arguments = }')
      if perm:    
            results = pool.starmap(perm_and_tune, chord_arguments)
      else:       
           results = pool.starmap(roll_and_tune, chord_arguments) 

      # Close the pool
      pool.close()
      pool.join()

      return results


import multiprocessing

def tune_chord_worker(args):
    chord, ratio_factor, limit_max, tonal_diamond, top_notes, chord_num, original_12, \
        cooling_rate, initial_temperature, max_attempts, max_intervals, r_value, rolls = args

    if perm:
        result = perm_and_tune(chord, ratio_factor, limit_max, tonal_diamond, top_notes, chord_num, original_12,
                              cooling_rate, initial_temperature, max_attempts, max_intervals, r_value, rolls)
    else:
        result = roll_and_tune(chord, ratio_factor, limit_max, tonal_diamond, top_notes, chord_num, original_12,
                               cooling_rate, initial_temperature, max_attempts, max_intervals, r_value, rolls)

    return result

def tune_chords_parallel_process(chord_sequence, chorale, ratio_factor, limit_max, tonal_diamond, top_notes,
            cooling_rate=0.99, initial_temperature=5000.0, max_attempts=10000, max_intervals=15, r_value=0.5, num_cores=4, perm=False, rolls=2):
    print(f'In tune_chords_parallel_process. {chord_sequence.shape = }, {chorale.shape = }')

    # Create a list of arguments for each process
    chord_arguments = [(chord.copy(), ratio_factor, limit_max, tonal_diamond, top_notes, chord_num, original_12,
                         cooling_rate, initial_temperature, max_attempts, max_intervals, r_value, rolls)
                       for chord_num, chord, original_12 in zip(count(0, 1), chord_sequence, chorale)]

    # Create a list of processes
    processes = [multiprocessing.Process(target=tune_chord_worker, args=args) for args in chord_arguments]

    # Start the processes
    for p in processes:
        p.start()

    # Wait for all processes to complete
    for p in processes:
        p.join()

    # Gather the results from each process
    results = [p.exitcode for p in processes]

    return results


# Test if all notes in the cent values round to the same value as the original chorale.
def mismatch_v2(final_chorale_in_cents, final_scores, chorale):
      print(f'chord#\tchord_12\tcents/100\tequal?\tcent values\t\tscore')
      prev_chord = np.zeros(4)
      mismatched = 0
      # how can I be printing note values of 12, when the note is % 12?
      for chord_num, chord_in_cents, score, chord_12 in zip(count(0,1), final_chorale_in_cents, final_scores, chorale):
            if np.array_equal(prev_chord, chord_12):
                  pass
            else:
                  if not np.array_equal(np.array([note % 12 for note in chord_12]), np.array([int(round(note / 100, 0)) % 12 for note in chord_in_cents])):
                        mismatched += 1
                        print(f'{chord_num}:\t{np.array([note % 12 for note in chord_12])}\t{np.array([int(round(note / 100,0)) % 12 for note in chord_in_cents])}\t{np.array_equal(np.array([note % 12 for note in chord_12]), np.array([int(round(note / 100,0)) for note in chord_in_cents]))}\t{chord_in_cents}\t{score}')
            prev_chord = chord_12.copy()
      if not mismatched:
            print(f'No chords are mismatched. All good')
      else:
            print(f'Total {mismatched = }')
      return mismatched



# this is all the necessaries.
def compress_chorale(chorale, chorale_in_cents):
      unique_chorale_rows, indices = np.unique(chorale.T, axis=0, return_index=True)
      unique_chorale_in_cents_rows = chorale_in_cents.T[indices]
      return unique_chorale_rows, unique_chorale_in_cents_rows, indices

# This is after we have called the parallelizer routine on the compressed list of chords
def decompress_chorale(chorale, unique_chorale, unique_cents, unique_scores, indices, tonal_diamond):
      final_chorale_in_cents = np.zeros(chorale.T.shape, dtype=int)
      final_scores = np.zeros(chorale.shape[1],dtype=int)
      print(f'in decompress_chorale. {unique_chorale.shape = }, {unique_cents.shape = }, {unique_scores.shape = }, {indices.shape = }')
      print(f'This function loads values to: {final_chorale_in_cents.shape = }, {final_scores.shape = }')  
      indices = np.array(sorted(indices))
      chorale_12 = np.array([[note % 12 for note in chord] for chord in chorale.T])

      for chord_num, chord_12 in zip(count(0,1), chorale.T):
            match_index = np.array([i for i in np.arange(unique_chorale.shape[0]) if np.array_equal(unique_chorale[i], chord_12)])
            final_chorale_in_cents[chord_num] = unique_cents[match_index[0]] 
            # final_scores[chord_num] = unique_scores[match_index[0]]
      
      for inx, chord in zip(count(0,1), final_chorale_in_cents):
            final_scores[inx] = atu.score_chord_cents_v2(chord, tonal_diamond)
      
      return final_chorale_in_cents, final_scores

# some helpful debugging codes:
# print(f'{chord_num = } Assigning values to rows initialized to zero. {np.array([int(round(note / 100,0)) for note in chord_in_cents])}, chorale: {np.array([note % 12 for note in chord])}, looking for {chord = }')
# 
# print(f'{chord_num}: {match_index = }, {unique_cents[match_index] = } ')
# print(f'{chord_num = } Value assigned. cents rounded: {np.array([int(round(note / 100,0)) for note in final_chorale_in_cents[chord_num]])}, chorale: {np.array([note % 12 for note in chord])}')



def chorale_to_wave_v3(version, album, limit_max=47, ratio_factor=1.0, reset_cache=True, penalize_7_11=False, \
                  short_repeats=True, include_list=np.array([]), csound=True, convolve=True, mod_letter='a', max_cents_slide=48, \
                  wood=True, print_only=0, limit=0, save_top_notes_file=True, save_chorale_in_cents=True, num_cores=4, tolerance=1, \
                  initial_temperature=1000.0, cooling_rate=0.995, max_attempts=1_500, max_intervals = 15, r_value=0.3, perm=True, \
                  print_intervals=False, print_report=False, initial_chords_tempered=True, print_simple_report=True, rolls=2, multiply=False):
      print(f'In chorale_to_wave_v3. {save_top_notes_file = }, {print_only = }')
      if short_repeats: # if you just want a straight woodwind/brass chorale, set short_repeats = True
            mask = False # no complex algorithm to create different repeating arpeggio patterns
            fing = False # no percussion and pizzicato
            show_volumes = False # show a graph of the volumes for each of the instrument collections over the time of the piece
            woodwinds_volume = 15 
            sr = 1
      else:
            mask = True
            fing = True # play the arpeggiated instrument collections: finger pianos, guitar strings, percussion, pizzicato strings
            show_volumes = False # show a graph of the volumes for each of the instrument collections over the time of the piece
            woodwinds_volume = 12
            sr = 0
      print(f'{short_repeats = }, {mask = }, {fing = }, {show_volumes = }, { woodwinds_volume = }, {sr = }')
      # dist_factor = 1 / ratio_factor
      if reset_cache: atu.reset_cache_values() # have to do this once before running this cell.
      
      tonal_diamond = np.array(atu.build_tonal_diamond(limit_max, penalize_7_11=penalize_7_11, multiply=multiply)) 
      
      if multiply: 
            print(f'multiplying numerator by denominator instead of adding them.')
            # for inx in tonal_diamond:
            #       print(f'{atu.limit_format(inx)}')

      if short_repeats: 
            repeats = 2
      else: 
            repeats = rng.integers(3, high = 20) # how many 1/16th notes in a measure - 8/21/24 
            if rng.integers(7) == 0: repeats *= 2 # for 1 out of 7 times through, double the repeats

      # Load the chorale and some metadata
      chorale_in_cents, top_notes, chorale, root, mode, keys = atu.load_chorale_in_cents(version, numpy_dir)
      print(f'After loading {version = } by atu.load_chorale_in_cents. top notes:')
      print(*[note for note in top_notes[0]], sep = '\t')
      print(*[keys[note] for note in top_notes[0]], sep = '\t')
      print(*[cent_value for cent_value in top_notes[1]], sep = '\t')
      # chorale_in_cents.shape = (4, 160),  chorale.shape = (4, 160)
      print(f'After loading chorale_in_cents. calling mismatch_v2. {chorale_in_cents.shape = },  {chorale.shape = }')
      mismatch_v2(chorale_in_cents.T, np.zeros(chorale_in_cents.shape[1]), chorale.T)
      if not initial_chords_tempered: # not False is True. then tune the cents to 12 TET initially instaed of using top_notes
            chorale_in_cents = np.array([[(note % 12) * 100 for note in chord] for chord in chorale.T]).reshape(chorale.shape[1],4).T
            print(f'After tempering chorale_in_cents. calling mismatch_v2. {chorale_in_cents.shape = },  {chorale.shape = }')
            mismatch_v2(chorale_in_cents.T, np.zeros(chorale_in_cents.shape[1]), chorale.T)

      if len(include_list) > 0:
            chorale_in_cents = chorale_in_cents[:,include_list]
            chorale = chorale[:,include_list]
      if len(include_list) < chorale.shape[1]: 
            print(f'{include_list = }')
      print(f'{chorale.shape = }, {chorale_in_cents.shape = }, {top_notes.shape = }')
      
      # prepare for the parallel operations
      print(f'{num_cores = }') # how many can I spread this out over?

      # compress out the duplicates, but keep track of where they belong
      unique_chorale_rows, unique_chorale_in_cents_rows, indices = compress_chorale(chorale, chorale_in_cents)
      print(f'Running the tuning on the unique chords only. {unique_chorale_in_cents_rows.shape = }, {unique_chorale_rows.shape = }, {indices.shape = }')
      #  unique_chorale_rows.shape = (7, 4), unique_chorale_in_cents_rows.shape = (7, 4), indices.shape = (7,)

      # call the function that can be parallelized:
      return_values = tune_chords_parallel_pool(unique_chorale_in_cents_rows, unique_chorale_rows, ratio_factor, \
            limit_max, tonal_diamond, top_notes, cooling_rate=cooling_rate, initial_temperature=initial_temperature, \
            max_attempts=max_attempts, max_intervals=max_intervals, r_value=r_value, num_cores=num_cores, perm=perm, rolls=rolls)
      print_cache_report()
      
      # convert from a sequence to a numpy array.
      unique_cents, unique_scores = zip(*return_values)
      unique_cents = np.array(unique_cents)
      unique_scores = np.array(unique_scores)
      # unique_cents.shape = (43, 4), unique_cents.shape = (43, 4)
      print(f'After tune_chords_parallel_pool. calling mismatch_v2. {unique_cents.shape = }, {unique_scores.shape = }, {indices.shape = }, {chorale.T[indices,:].shape = }')
      mismatch_v2(unique_cents, unique_scores, chorale.T[indices,:])

      # print(f'back from tune_chords_parallel_pool. {unique_cents.shape = }, {unique_scores.shape = } ')
      # decompress the chorale, chorale_in_cents, and scores
      new_cents, new_scores = decompress_chorale(chorale, unique_chorale_rows, unique_cents, unique_scores, indices, tonal_diamond)

      print(f'After decompress_chorale. calling mismatch_v2. {new_cents.shape = }, {new_scores.shape = }, {chorale.T.shape = }')
      mismatch_v2(new_cents, new_scores, chorale.T)

      print(f'{cooling_rate = }, {initial_temperature = }, {r_value = }, {perm = }, {penalize_7_11 = }') 
      print(f'{max_attempts = }, {max_intervals= }, {ratio_factor = }, {tolerance = }, {multiply = }, {limit_max = }')
      print(f'{version = }, {rolls = }, Max score: {np.max(new_scores)}, Max chord: {np.argmax(new_scores)}, temp: {initial_temperature}, r_val: {r_value}')
      print(f'Max chord cent values: {new_cents[np.argmax(new_scores)]}, midi values: {chorale.T[np.argmax(new_scores)]}, note names: {[keys[note % 12] for note in chorale.T[np.argmax(new_scores)]]}\t',end='')
      if not perm: print(f'{rolls = }, ')
      if print_simple_report:
            result = atu.print_simple_report(new_cents, new_scores, tonal_diamond, keys, print_intervals=print_intervals, print_to_output=250, worse_count=45)
      
      chorale_in_cents = new_cents.T.copy()
      if save_chorale_in_cents: 
            # Delete the file if it exists, because maestral doesn't support rewriting a file without creating a new one as a conflicted copy.
            path_to_output = os.path.join(numpy_dir, version + '-cents')
            try:
                  os.remove(path_to_output)
            except OSError:
                  logging.debug(f'file {path_to_output} does not exist. No need to delete it.')
            np.save(path_to_output, chorale_in_cents)

      # create a string of the key variables for use in the name of the MP3 file.    
      if penalize_7_11: 
            pn = 1
      else: 
            pn = 0  
      mod = f'{version[-2:]}{mod_letter}{album}_l{limit_max:02}_r{repeats:02}_f{ratio_factor:.2f}_c{chorale.shape[1]:04}_sr{sr}_p{pn}'

      # this function creates the dictionaries for each group of instruments, and initializes the voice_time dictionary. 
      # print(f'About to call initialize_chorale_and_instruments. {chorale.shape = }')
      chorale, repeats, voice_time, keys, finger_pianos, wood_winds, pizz_strings, bowed_strings, brass_section, perc_guitar = initialize_chorale_and_instruments(chorale, root, mode, version, repeats, double_ending = False) 
      # print(f'After call to initialize_chorale_and_instruments. {chorale.shape = }')

      logging.debug(f'{finger_pianos = }, {wood_winds = }, {pizz_strings = }, {bowed_strings = }, {brass_section = }, {perc_guitar = }')

      # Take the octave from the midi array chorale, and add them as a separate dimension in the choral_in_cents array.
      # We need to handle the case of the 1150+ cent values requiring lowering the octave for that chord by one. 
      # And the case where there are more than one note in the chord.
      print(f'About to create a new dimension to store the octaves: same shape? {chorale_in_cents.shape == chorale.shape = }')
      # chorale_in_cents.shape = (4, 160), chorale.shape = (4, 160) - both are the same shape. That's good. 
      octave = np.array([[note // 12 for note in chord] for chord in chorale])
      # print(f'After creating octave. {octave.shape = }. {np.unique(octave.T, return_counts = True)}')
      chorale_in_cents_octaves = np.stack((chorale_in_cents, octave), axis = 2)
      print(f'Before fixing octave values based on 1150+ cent values: {np.unique(chorale_in_cents_octaves[:,:,1].T, return_counts = True)}')
      # We need to handle the case of the 1150+ cent values requiring lowering the octave for that chord by one. 
      # print(f'{chorale_in_cents.shape = }, {octave.shape = }, {chorale_in_cents_octaves.shape = }')
      for chord_num, chord in zip(count(0,1),chorale_in_cents_octaves[:,:,0].T):
            for voice_num, note in zip(count(0,1), chord):
                  if note > 1150: 
                        logging.debug(f'original octave: {chorale_in_cents_octaves[voice_num, chord_num, 1] = }')
                        chorale_in_cents_octaves[voice_num, chord_num, 1] -= 1
                        logging.debug(f'in {chord_num = } {voice_num = } found {note = } greater than 1150, lower octave for chorale_in_cents_octaves[{voice_num}, {chord_num}, 1]')
                        logging.debug(f'new octave: {chorale_in_cents_octaves[voice_num, chord_num, 1] = }')
      print(f'After fixing octave values based on 1150+ cent values: {np.unique(chorale_in_cents_octaves[:,:,1].T, return_counts = True)}')

      print(f'{chorale_in_cents_octaves.shape = }, {chorale_in_cents.shape = }, {tonal_diamond.shape = }')
      
      logging.debug(f'about to call print_interval_cent_report with {chorale_in_cents_octaves.shape = }, {chorale.shape = }')
      if print_report: 
            max_score, sum_scores, count_scores, unique_cent_values, scores_array, counts, value = atu.print_interval_cent_report(chorale_in_cents_octaves, chorale, top_notes, tonal_diamond, keys, ratio_factor, print_intervals=print_intervals)
            avg_score = round(sum_scores / count_scores, 1)
            print(f'{unique_cent_values = }, {scores_array.shape = }, {max_score = }, {avg_score = }, {counts = }, {value = }')
      
      # by now it is too late to make changes to the chorale_in_cents_octaves.
      logging.debug(f'about to call build_glides_array with {chorale_in_cents_octaves.shape = }')
      # build the glides arrays - look for pairs of notes that need to have slide between them
      # if they have the same midi value but a different cent value, up to a limit of a certain number of cents
      chorale_in_cents_slides, glides, stored_gliss, t_num = \
            atu.build_glides_array(chorale_in_cents_octaves, keys, max_cents_slide=max_cents_slide)
      logging.debug(f'Back in main line. back from build_glides_array. {glides.shape = }, {stored_gliss.shape = }, {t_num = }')
      if print_report: atu.build_glides_report(chorale_in_cents_slides, glides, stored_gliss) 
      include_instruments = np.array([]) # empty array means all instruments are played. 
      # If you only want some instruments, put their corresponding number in the array
      # fpno vlnp vlap celp mrba xylp vibe harp vlnm vlam celm bssn  clar flut oboe frnh vln  vla  cel  barg ebal long stng bfin trum trom tuba
      #  1    2    3    4    5    6    7    8    9   10    11   12   13   14   15   16   17   18   19   20    21   22   23   24   25   26   27
      logging.debug(f'about to call expand_chorale with {chorale_in_cents_octaves.shape = }\n{chorale_in_cents_slides.shape = }')
      
      duration, volume_function, mod = expand_chorale(repeats, chorale_in_cents_slides, glides,\
            stored_gliss, voice_time, finger_pianos, wood_winds, pizz_strings, bowed_strings, brass_section, mod, \
            perc_guitar, mask=mask, fing=fing, wood=wood, octave_reduce=1, woodwinds_volume=woodwinds_volume,\
            include_instruments=include_instruments, print_only=print_only, limit=limit)

      if csound: # send the results to csound
            result_of_call = play_csound(csound = True, play = False)
            if result_of_call != 0: print(f'possible failure in play_csound function. {result_of_call = }')              
      print(f'about to call trim_csound. {mod = }, {duration = }')    
      if convolve: # convolve the results 
            result_of_call = trim_csound(mod, duration, trim = True)
            if result_of_call != 0: print(f'possible failure in convolution using trim_csound. {result_of_call = }')
      if show_volumes: # show a graph of the volume function
            display_volumes(volume_function)
      # if False: # if you want to see how many 1/16th notes are in the chorale after reading. This is no longer needed. 
      #       result = check_quantizer(chorale)
      #       if result > 2: print(f'found {result} unexpected 1/16th notes. Recommend increasing quantization above current value: {quantization} to a multiple of 4')

      if save_top_notes_file: save_top_note_array(chorale_in_cents_octaves)
      print(f'End of song generation step') 
      return(chorale)
# end of chorale_to_wave_v3



def print_scores(version, chorale, limit_max):
      cent_file_name = os.path.join(numpy_dir, f'{version}-cents.npy')
      chorale_in_cents = np.load(cent_file_name)
      # print(f'after np.load {cent_file_name = }, {chorale_in_cents.shape = }')

      tonal_diamond = np.array(atu.build_tonal_diamond(limit_max, penalize_7_11=False)) 
      new_scores = np.zeros(chorale_in_cents.shape[1],dtype=int)
      for inx, chord in zip(count(0,1), chorale_in_cents.T):
            new_scores[inx] = atu.score_chord_cents_v2(chord, tonal_diamond)
                  # print(f'{inx}: {chord = }, {new_scores[inx] = }')

            
      print(f'{chorale.shape = }, {chorale_in_cents.shape = }, {top_notes.shape = }')
      print(f'{version = }, Average score: {round(np.average(new_scores),1)}, Max score: {np.max(new_scores)}, Max chord: {np.argmax(new_scores)}')
      return round(np.average(new_scores),1), np.max(new_scores)



# mainline - this cell tunes and creates music
#############################
#############################
#### Simulated Annealing ####
#############################
#############################
reload(atu)

dmu.start_logger(JUPYTER_LOG, log_level = 'info')

total_cache_count_sr = 0
non_cached_count_sr = 0
cache_s= {}
total_cache_count_fi = 0
non_cached_count_fi = 0
cache_fi = {}
total_cache_count_sc = 0
non_cached_count_sc = 0
cache_sc = {}
total_cache_count_fc = 0
non_cached_count_fc = 0
cache_fc = {}
short_repeats = False # Bypass the repeats calculation and just do the minimum number of repeats. Use this if you just want a basic chorale with no frills.
show_sheet_music = False # show a png file of the sheet music for the original chorale
save_midi_file = False # if you want to write a midi file out to disk 
save_top_notes_file = False # if you are working with a subset of notes, not the whole chorale, set this to False
save_chorale_in_cents = False #  
# include_list = np.array([10,24,42,50,86,110,118,128,140,150])
include_list = np.array([24, 26, 28],dtype=int) #  set it to an empty numpy array if you want all the chords
include_list = np.arange(172, 204, 1)
include_list = np.array([])
wood = True # Don't Change This! play the long held note instrument collections: brass, woodwinds, bowed strings, This should always be True.
csound = True # run the generated .csd file through csound to create a .wav file
convolve = True # csound convolution impulse response using Teatro Alcorcon in Madrid made by Angelo Farina
limit = 0 # how many seconds to produce. 0 means no limit.
initial_chords_tempered = False # If True then it uses the top_notes to pick initial cents values. False is uses 12 TET. Marginally better with False. 
penalize_7_11 = False # if true then double the value of all the intervals in the atu.build_tonal_diamond function which calls _find_limit to do the deed
# ratio_factor = rng.choice([0.5, 1.0, 1.5, 2.5])
ratio_factor = 1.0 # This is no longer has any role in choosing intervals
max_cents_slide = 50 # keep this under 50 or you get some very annoying glides
reset_cache = True # must set this to true the first time through the cell. 
print(f'{JUPYTER_LOG = }') # where will the log print
print_report = True
print_intervals = True
print_simple_report = True
max_intervals = 25
cooling_rate = 0.999 # controls how fast we cool the simulated annealing
initial_temperature = 4 # starting temperature for simulated annealing 
r_value = 0.3 # Middle of the range of useful values. Controls how far into the tonal diamond array to pull a ratio.
max_attempts = 10_000 # stop when you get this far. In practice, it is reaching a temperature below 1.0 that ends the search. 
perm = False # Set to true to use Permutations of chord arrangement, false if rolls are used instead
multiply = False # if True, multiply numerator times denominator instead of adding them. Has no benefit.
rolls = 8 # it doesn't look like there is any benefit from rolling 4 times to get all the notes at the top of the chord. Test it on all chorales.
num_cores = mp.cpu_count()
print(f'{num_cores = }')
tolerance= 1
print_only = 10 # how many lines of csound code should be printed to the log file.
# limit_max = rng.choice([31, 37, 41, 43, 47, 53]) # tonality diamond to the limit_max
limit_max = 47 # optimum value
mod_letter = 'w' # append a letter to the output file name to help distinguish between different runs through.
albums = [5] # list of albums you would like to create
album = albums[0]
total_averages = 0
max_overall_score = 0
num_chorales = 0
# ['bwv261']: # ['bwv261', 'bwv253']: #  
for version in  ['bwv253','bwv254','bwv255','bwv256','bwv257','bwv258','bwv260','bwv261', 'bwv262','bwv263','bwv264']: 
      if True:
            # set the start time
            start_time = time.perf_counter()
            chorale = chorale_to_wave_v3(version, album, limit_max=limit_max, ratio_factor=ratio_factor,\
                  reset_cache=reset_cache, penalize_7_11=penalize_7_11, short_repeats=short_repeats, include_list=include_list,\
                  csound=csound, convolve=convolve, mod_letter=mod_letter, max_cents_slide=max_cents_slide, wood=wood,\
                  print_only=print_only, limit=limit, save_top_notes_file=save_top_notes_file,\
                  save_chorale_in_cents=save_chorale_in_cents, num_cores=num_cores, tolerance=tolerance,\
                  initial_temperature=initial_temperature, cooling_rate=cooling_rate, max_attempts=max_attempts,\
                  max_intervals=max_intervals, r_value=r_value, perm=perm, print_intervals=print_intervals,\
                  print_report=print_report, initial_chords_tempered=initial_chords_tempered,\
                  print_simple_report=print_simple_report, rolls=rolls, multiply=multiply)
            # compare the start time with the ending time and print the result
            average_score, max_score = print_scores(version, chorale, limit_max)
            total_averages += average_score 
            max_overall_score = np.max([max_score, max_overall_score])
            end_time = time.perf_counter()
            elapsed_seconds = end_time - start_time
            print(f"Elapsed time: {round(elapsed_seconds,2)} seconds")
            num_chorales += 1
      print(f'{total_averages = }, Average of averages: {round(total_averages / num_chorales,2)}, {max_overall_score = }')


# Generate a playlist of all the pieces in this album
import os
import numpy as np
print(f'{numpy_dir = }')
print(f'{UPLOADS_DIR = }, {albums = }, {mod_letter}')
if csound and convolve:
      for n in [albums][0]:
            print(f'{n = }, {albums = }, {mod_letter = }')
            # create a playlist of this set of pieces in the uploads directory sorted by duration, shortest first.
            print(f'{mod_letter = }, {n = }. Creating {UPLOADS_DIR}/Playlist_{mod_letter}{n}.m3u') 
            os.system(f'ls -Sr1 {UPLOADS_DIR}/ball9-t??{mod_letter}{n}_*.mp3 > {UPLOADS_DIR}/Playlist_{mod_letter}{n}.m3u')
            os.system(f'cat {UPLOADS_DIR}/Playlist_{mod_letter}{n}.m3u') # show me the list that was copied to the Uploads directory 

