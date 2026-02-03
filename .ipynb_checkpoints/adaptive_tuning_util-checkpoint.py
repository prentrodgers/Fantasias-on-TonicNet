import sys  
sys.path.insert(0, '../Diamond_Music') # you must have already obtained the Diamond_Music repo from github and put it in the right dir.
import diamond_music_utils as dmu
import numpy as np
from fractions import Fraction
rng = np.random.default_rng()
from functools import cache
import os
import math
# import muspy
# import mido
import music21 as m21
import logging
from itertools import count, combinations, permutations

def set_accidentals(flats):
    if flats: 
        keys = np.array(['C♮', 'D♭', 'D♮', 'E♭', 'E♮', 'F♮', 'G♭', 'G♮', 'A♭', 'A♮', 'B♭', 'B♮'])
    else: keys = np.array(['C♮', 'C♯', 'D♮', 'D♯', 'E♮', 'F♮', 'F♯', 'G♮', 'G♯', 'A♮', 'A♯', 'B♮'])
    return keys

def windows_compliant_filename(filename):
    replacements = {
        ":": "_",
        "?": "",
        "/": "-"
    }
    for char, replacement in replacements.items():
        filename = filename.replace(char, replacement)
    return filename

def init_voice_time():
      voice_time = {                                                             # "time_tracker_number" is reset at the end of the function to consecutive numbers 0-n
            "fing1": {"full_name": "finger piano 1", "start": 0, "csound_voice": 1,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 2, "max_oct": 7},
            "fing2": {"full_name": "finger piano 2", "start": 0, "csound_voice": 1,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 2, "max_oct": 7},
            "fing3": {"full_name": "finger piano 3", "start": 0, "csound_voice": 1,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 2, "max_oct": 7},
            "bfin1": {"full_name": "bass finger piano 1", "start": 0, "csound_voice": 24,"time_tracker_number": 0,  "volume_factor": 1, "min_oct": 1, "max_oct": 5},
            "fing4": {"full_name": "finger piano 4", "start": 0, "csound_voice": 1,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 2, "max_oct": 7},
            "fing5": {"full_name": "finger piano 5", "start": 0, "csound_voice": 1,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 2, "max_oct": 7},
            "fing6": {"full_name": "finger piano 6", "start": 0, "csound_voice": 1,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 2, "max_oct": 7},
            "bfin2": {"full_name": "bass finger piano 2", "start": 0, "csound_voice": 24,"time_tracker_number": 0,  "volume_factor": 1, "min_oct": 1, "max_oct": 5},

            "vlip1": {"full_name": "violin pizzicato1", "start": 0, "csound_voice": 2,"time_tracker_number": 0,  "volume_factor": 1, "min_oct": 3, "max_oct": 7},
            "vlip2": {"full_name": "violin pizzicato2", "start": 0, "csound_voice": 2,"time_tracker_number": 0,  "volume_factor": 1, "min_oct": 3, "max_oct": 7},
            "vlap1": {"full_name": "viola pizzicato1", "start": 0, "csound_voice": 3,"time_tracker_number": 0,  "volume_factor": 1, "min_oct":  2, "max_oct": 6},
            "celp1": {"full_name": "cello pizzicato1", "start": 0, "csound_voice": 4,"time_tracker_number": 0,  "volume_factor": 1, "min_oct": 1, "max_oct": 5},
            "vlip3": {"full_name": "violin pizzicato1", "start": 0, "csound_voice": 2,"time_tracker_number": 0,  "volume_factor": 1, "min_oct": 3, "max_oct": 7},
            "vlip4": {"full_name": "violin pizzicato2", "start": 0, "csound_voice": 2,"time_tracker_number": 0,  "volume_factor": 1, "min_oct": 3, "max_oct": 7},
            "vlap2": {"full_name": "viola pizzicato1", "start": 0, "csound_voice": 3,"time_tracker_number": 0,  "volume_factor": 1, "min_oct":  2, "max_oct": 6},
            "celp2": {"full_name": "cello pizzicato1", "start": 0, "csound_voice": 4,"time_tracker_number": 0,  "volume_factor": 1, "min_oct": 1, "max_oct": 5},

            "mari1": {"full_name": "marimba1", "start": 0, "csound_voice": 5,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 4, "max_oct": 7},
            "xylp1": {"full_name": "xylophone1", "start": 0, "csound_voice": 6,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 4, "max_oct": 7},
            "vibp1": {"full_name": "vibraphone1", "start": 0, "csound_voice": 7,"time_tracker_number": 0,  "volume_factor": 1, "min_oct": 4, "max_oct": 7},
            "harp1": {"full_name": "harp1", "start": 0, "csound_voice": 8,"time_tracker_number": 0,  "volume_factor": 2, "min_oct": 2, "max_oct": 7},

            "bgui1": {"full_name": "baritone guitar1", "start": 0, "csound_voice": 20,"time_tracker_number": 0,  "volume_factor": 1, "min_oct": 1, "max_oct": 6},
            "ebss1": {"full_name": "Ernie Ball Super Slinky1", "start": 0, "csound_voice": 21,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 3, "max_oct": 6},
            "long1": {"full_name": "long string1", "start": 0, "csound_voice": 22,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 1, "max_oct": 7},
            "stri1": {"full_name": "original string1", "start": 0, "csound_voice": 23,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 1, "max_oct": 6},

            "vlim1": {"full_name": "violin martele1", "start": 0, "csound_voice": 9,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 3, "max_oct": 6},
            "vlim2": {"full_name": "violin martele2", "start": 0, "csound_voice": 9,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 3, "max_oct": 6},
            "vlim3": {"full_name": "violin martele3", "start": 0, "csound_voice": 9,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 3, "max_oct": 6},
            "vlim4": {"full_name": "violin martele4", "start": 0, "csound_voice": 9,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 3, "max_oct": 6},
            "vlam1": {"full_name": "viola martele1", "start": 0, "csound_voice": 10,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 3, "max_oct": 5},
            "vlam2": {"full_name": "viola martele2", "start": 0, "csound_voice": 10,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 2, "max_oct": 5},
            "celm1": {"full_name": "cello martele1", "start": 0, "csound_voice": 11,"time_tracker_number": -1,  "volume_factor": 0, "min_oct": 2, "max_oct": 5},
            "celm2": {"full_name": "cello martele2", "start": 0, "csound_voice": 11,"time_tracker_number": -1,  "volume_factor": 0, "min_oct": 2, "max_oct": 5},

            "clar1": {"full_name": "clarinet1", "start": 0, "csound_voice": 13,"time_tracker_number": 0,  "volume_factor": -1, "min_oct": 3, "max_oct": 6},
            "clar2": {"full_name": "clarinet2", "start": 0, "csound_voice": 13,"time_tracker_number": 0,  "volume_factor": -1, "min_oct": 3, "max_oct": 6},
            "flut1": {"full_name": "flute1", "start": 0, "csound_voice": 14,"time_tracker_number": 0,  "volume_factor": 2, "min_oct": 3, "max_oct": 6},
            "flut2": {"full_name": "flute2", "start": 0, "csound_voice": 14,"time_tracker_number": 0,  "volume_factor": 2, "min_oct": 3, "max_oct": 6},
            "oboe1": {"full_name": "oboe1", "start": 0, "csound_voice": 15,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 3, "max_oct": 6},
            "oboe2": {"full_name": "oboe2", "start": 0, "csound_voice": 15,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 3, "max_oct": 6},
            "frnh1": {"full_name": "french horn1", "start": 0, "csound_voice": 16,"time_tracker_number": 0,  "volume_factor": 1, "min_oct": 1, "max_oct": 5},
            "frnh2": {"full_name": "french horn2", "start": 0, "csound_voice": 16,"time_tracker_number": 0,  "volume_factor": 1, "min_oct": 1, "max_oct": 5},
            "basn1": {"full_name": "bassoon1", "start": 0, "csound_voice": 12,"time_tracker_number": 0,  "volume_factor": 1, "min_oct": 1, "max_oct": 6},
            "basn2": {"full_name": "bassoon2", "start": 0, "csound_voice": 12,"time_tracker_number": 0,  "volume_factor": 1, "min_oct": 1, "max_oct": 6},
            
            "vliv1": {"full_name": "violin with vib1", "start": 0, "csound_voice": 17,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 3, "max_oct": 7},
            "vliv2": {"full_name": "violin with vib2", "start": 0, "csound_voice": 17,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 3, "max_oct": 7},
            "vliv3": {"full_name": "violin with vib3", "start": 0, "csound_voice": 17,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 3, "max_oct": 7},
            "vliv4": {"full_name": "violin with vib4", "start": 0, "csound_voice": 17,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 3, "max_oct": 7},
            "vlav1": {"full_name": "viola with vib1", "start": 0, "csound_voice": 18,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 3, "max_oct": 5},
            "vlav2": {"full_name": "viola with vib2", "start": 0, "csound_voice": 18,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 3, "max_oct": 5},
            "celv1": {"full_name": "cello with vib1", "start": 0, "csound_voice": 19,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 1, "max_oct": 5},
            "celv2": {"full_name": "cello with vib2", "start": 0, "csound_voice": 19,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 1, "max_oct": 5},

            "trmp1": {"full_name": "trumpet1", "start": 0, "csound_voice": 25,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 2, "max_oct": 6},
            "trmp2": {"full_name": "trumpet2", "start": 0, "csound_voice": 25,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 2, "max_oct": 6},
            "trmp3": {"full_name": "trumpet3", "start": 0, "csound_voice": 25,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 2, "max_oct": 6},
            "trmp4": {"full_name": "trumpet44", "start": 0, "csound_voice": 25,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 2, "max_oct": 6},
            "trmb1": {"full_name": "trombone1", "start": 0, "csound_voice": 26,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 1, "max_oct": 5},
            "trmb2": {"full_name": "trombone2", "start": 0, "csound_voice": 26,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 1, "max_oct": 5},
            "tuba1": {"full_name": "tuba1", "start": 0, "csound_voice": 27,"time_tracker_number": 0,  "volume_factor": 1, "min_oct": 1, "max_oct": 4},
            "tuba2": {"full_name": "tuba2", "start": 0, "csound_voice": 27,"time_tracker_number": 0,  "volume_factor": 1, "min_oct": 1, "max_oct": 4},
            }
      for inx, voice in zip(count(0,1), voice_time):
            # print(voice)
            voice_time[voice]["time_tracker_number"] = inx
      return (voice_time)


def find_root_mode(midi_file_name):
      keys = set_accidentals(False) # this use of keys is to search through the letters. It requires only the naturals and sharps
      # logging.debug(f'determining root & mode for: {file_name = }')
      s = m21.converter.parse(midi_file_name)
      fis = str(s.analyze('key'))
      # logging.debug(f'music21 says: {fis = }')
      key_name, mode = fis.split()
      # logging.debug(f'after split. {key_name = }, {mode = }')
      i = 0
      root = 9999
      for key in keys:
            letter_only = key[0]
            # logging.debug(f'{letter_only = }, {key_name = }')
            if letter_only.upper() == key_name.upper():
                  root = i
                  # logging.debug(f'found a match between music21 {letter_only = }, and {key = } as {root = }, {mode = }')
                  break
            i += 1
      if root == 9999: return (9999)
      return (root, mode, s)

def load_from_midi_file(file_name, quantization = 4):
      logging.debug(f'{file_name = }, {quantization = }')
      mid = mido.MidiFile(file_name, clip = True)
      logging.debug(f'{mid.length = }') # total playback time in seconds 24.5
      measures = int(mid.length)
      ticks_per_beat = mid.ticks_per_beat
      slots_per_quarter = ticks_per_beat // quantization
      logging.debug(f'{ticks_per_beat = }, {slots_per_quarter = }, {ticks_per_beat // slots_per_quarter * quantization * 12 = }')
      logging.debug(f'{mid.length = }')
      chorale = np.zeros((4, ticks_per_beat // slots_per_quarter * quantization * measures), dtype = int)
      logging.debug(f'{chorale.shape = },')
      mido_keys = [['A', 'A#m', 'Ab', 'Abm', 'Am', 'B', 'Bb', 'Bbm', 'Bm', 'C', 'C#', 'C#m', 'Cb', 'Cm', 'D', 'D#m', 'Db',\
               'Dm', 'E', 'Eb', 'Ebm', 'Em', 'F', 'F#', 'F#m', 'Fm', 'G', 'G#m', 'Gb', 'Gm'],
            [9, 10, 8, 8, 9, 11, 10, 10, 11, 0, 1, 1, 11, 0, 2, 3, 1, 2, 4, 3, 3, 4, 5, 6, 6, 5, 7, 8, 6, 7],
             ['maj', 'min', 'maj', 'min', 'min', 'maj', 'maj', 'min', 'min', 'maj', 'maj', 'min', 'maj', 'min', 'maj', 'min', 'maj',\
             'min', 'maj', 'maj', 'min', 'min', 'maj', 'maj', 'min', 'min', 'maj', 'min', 'maj', 'min']]
      for track_num, track in enumerate(mid.tracks):
            chorale_num = 0
            voice = track_num - 1
            for msg_num, msg in zip(count(0,1), track):
                  if msg.is_meta:
                        if msg.type == 'key_signature':
                              root = msg.key
                              logging.debug(f'{msg_num = }, {track_num = }: {root = }')
                        elif msg.type == 'time_signature':
                              time_sig_num = msg.numerator
                              time_sig_den = msg.denominator
                              time_sig_clocks = msg.clocks_per_click
                              ticks_32_per_beat = msg.notated_32nd_notes_per_beat
                              logging.debug(f'{msg_num = }, {track_num = }: {time_sig_num = }, {time_sig_den = }, {time_sig_clocks = }, {ticks_32_per_beat = }')
                        elif msg.type == 'set_tempo':
                              tempo = msg.tempo
                              logging.debug(f'{msg_num = }, {track_num = }: {tempo = }')
                        elif msg.type == 'end_of_track': pass
                              # end_of_track = msg.time
                              # print(f'{msg_num = }, {track_num = }: {end_of_track = }')
                  else: # not meta
                        if msg.type == 'note_on': pass
                        elif msg.type == 'note_off':
                              slots = msg.time // slots_per_quarter
                              logging.debug(f'note off: {voice = }, {msg.time = }, note info: {msg.note}, {msg.note // 12}, {slots = }, {chorale_num = }')
                              chorale[voice, chorale_num:chorale_num + slots] = msg.note
                              # print(f'chorale[{voice}, {chorale_num}:{chorale_num + slots}], {chorale[voice, chorale_num:chorale_num + slots] = }')
                              chorale_num += slots
                        elif msg.type == 'pitchwheel': pass
                        elif msg.type == 'program_change': pass
                        else: print(f'{msg_num = }, {voice = }: {msg = }')
      chorale = chorale[:voice + 1, :chorale_num]
      
      time_sig = str(time_sig_num) + '/' + str(time_sig_den)
      
      for root_num in np.arange(len(mido_keys[0])):
            if mido_keys[0][root_num] == root:
                  break
      root_note = mido_keys[1][root_num]
      mode = mido_keys[2][root_num]
      if mode == 'min': mode = 'minor'
      elif mode == 'maj': mode = 'major'
      logging.debug(f'{root = }, {mode = }, {chorale_num = }, {quantization = }, {slots_per_quarter = }')
      return chorale, root_note, mode, time_sig 

def read_from_midi(midi_file_name, quantizer = 4):
      root, mode, s = find_root_mode(midi_file_name)
      # print(f'{len(s) = }')
      music = muspy.from_music21(s, resolution=24) # convert the music21 object to a muspy object
      # print(f'{len(music) = }')
      sample, root, mode, pit_cl_ent, pcu = muspy_to_sample_root_mode(music, quantizer = quantizer)  
      return sample.T, root, mode, s, pit_cl_ent, pcu

def midi_to_music21(midi_file_name, chorale_number):
      root, mode, s = find_root_mode(midi_file_name)
      logging.debug(f'just back from find_root_mode. {root = }')
      # mid = MidiFile(os.path.join(midi_file_name))
      numpy_file = 'chorale' + str(chorale_number) + '.npy'
      chorale = np.load(numpy_file)
      # chorale = np.concatenate((chorale, np.zeros((4,1),dtype=int)),axis = 1) # add a bit at the end so you don't loose the ending
      logging.debug(f'{chorale_number = }, {root = }, {mode = }, {chorale.shape = }')
      return chorale, root, mode, s

# this is passed a muspy music object - optimize quantizer
def muspy_to_sample_root_mode(music, quantizer = 4):
    if music.key_signatures != []: # check if the midi file includes a *key signature* - some don't
        root = music.key_signatures[0].root 
        mode = music.key_signatures[0].mode # major or minor
    else: 
        logging.debug('Warning: no key signature found. Assuming C major')
        mode = "major"
        root = 0    
    if music.time_signatures != []: # check if the midi file includes a *time signature* - some don't
        numerator = music.time_signatures[0].numerator
        denominator = music.time_signatures[0].denominator 
    else: 
        logging.debug('Warning: no time signature found. Assuming 4/4')
        numerator = 4
        denominator = 4
    # turn it into a piano roll
    piano_roll = muspy.to_pianoroll_representation(music, encode_velocity=False)
    q = music.resolution # quarter note value in this midi file. Default resolution is 24. 
#     beats = music.beats # list of beat times in seconds
    # This means each quarter note consumes 24 time slots. 1/8th note is 12, 1/16th note is 6. 
    # This implies that I could pick up every 6th note and get everything I need. Or compress the result by 6x. 
    q16 = q  // quantizer # 24 / 4 = 6 which equates to catching every 1/16th note. In some cases this is too little, or too much. I'll have to figure out how to determine this more systematically. I just created a dictionary that has the right quantizer value for each chorale. This will cause trouble later. 
    logging.debug(f'time signatures: {numerator}/{denominator}')
    time_steps = int(np.ceil(piano_roll.shape[0] / q16)) # the higher of the number of voices or q16
    logging.debug(f'music.resolution: {q = }. {q16 = }, {time_steps = } 1/16th notes. {piano_roll.shape = }') # q = 24
    # piano_roll.shape = (1537, 128) # 1537 time steps, midi notes from 0 - 127
    pit_cl_ent = muspy.pitch_class_entropy(music) # determine the pitch class entropy of the chorale
    pcu = muspy.n_pitch_classes_used(music)    # how many pitches were used out of the 12 possible
    # This loop is able to load an array of shape N,4 with the notes that are being played in each time step
    sample = np.zeros(shape=(time_steps, 4), dtype = int) # typical chorale has 257 time_steps. Lasso has more.   
    notes_in_chord = 0
    for click in np.arange(0, piano_roll.shape[0], q16): # send every 6th note in the piano roll to be processed
        time_interval = click // q16
        voice = 3 # assign the first to the low voices and decrement voice for the higher voices
        for inx in np.arange(piano_roll.shape[1]): #  check if any notes are non-zero, that will be the one-hot item
            note_in_chord = 0
            if (piano_roll[click][inx]): # if velocity anything but zero - unless you set encode_velocity = False
                  sample[time_interval][voice] = inx 
                  notes_in_chord += 1
                  voice -= 1 # next instrument will get the higher note. 
            if notes_in_chord < 4: logging.debug(f'{click = }, {inx = }, {notes_in_chord = }')
    logging.debug(f'{sample.shape = }') # (257, 4)
    while np.sum(sample[-1:] == 0): # if the last note is all zeros, remove it.
          sample = sample[0:-1,:]
          logging.debug(f'{sample.shape = }') # (256, 4)
    if np.sum(sample[-1:] == 0): # this should never execute
          sample = sample[0:-1,:]
          logging.debug(f'{sample.shape = }') # (256, 4)
    
    return (sample, root, mode, pit_cl_ent, pcu)     

def read_from_corpus(work, quantizer = 4):
      s = m21.corpus.parse(work) # use music21 to pull a chorale from the corpus. For example Herzliebster is 'bwv244.3'
      # then immediately convert it to a muspy object. 
      
      muspy_object = muspy.from_music21(s)
      logging.debug(f'{muspy_object = }')
      sample, root, mode, pit_cl_ent, pcu = muspy_to_sample_root_mode(muspy_object, quantizer = quantizer)
      logging.debug(f'{sample.shape = }, {root = }, {mode = }, {round(pit_cl_ent,2) = }, {pcu = }')
      chorale = sample.T
      logging.debug(f'{chorale.shape = }')
      return chorale, root, mode, s


def read_from_numpy(chorale_number):
      file_name = 'sample' + str(chorale_number) + '.mid' # pull from the set of synthetic chorales
      chorale, root, mode, s = midi_to_music21(file_name, chorale_number)
      return chorale, root, mode, s

# This function goes through the array of cents, octaves and builds a list of slides to deal with cent values that have the same midi note but different cent values.
# In other words, if the composer did not intend to have a new note at the point where the cent value changes, I will alter the chorale_in_cents array as follows:
# 1.    If two notes in a voice have the same 12 TET value, this indicates the composer intend them to be played as one note.
# 2.    If my tuning algorithm made them two different cent values, then this function will make them one note, but with a slide from the first cent value to the next.
# 3.    Downstream functions treat notes with any change in cent value, octave, or glide as a single note. 
#     All with the same values will sound as a single note
# this function should be called once for each chorale processed. 
def build_glides_array(chorale_in_cents_slides, keys, max_cents_slide=45):                       
    logging.debug(f'In build_glides_array. {chorale_in_cents_slides.shape = }, {chorale_in_cents_slides.shape[0:2] = }') # , {chorale_in_cents[:,:].shape = }
    t_num = 1500 # this is the number of the first ftable dedicated to slides
    glides = np.zeros(chorale_in_cents_slides.shape[0:2], dtype = int)
    logging.debug(f'{glides.shape = }')
    stored_fn = np.zeros(9, dtype = float)
    stored_gliss = dmu.init_stored_gliss(starting_location = t_num, values_in_ftable = stored_fn.shape[0]) # initialize the stored_gliss array 
    logging.info(f'{stored_gliss.shape = }')
    
    prev_chord_12 = np.zeros((4,), dtype = int)
    prev_chord_cents = np.zeros((4,), dtype = int)
    max_delta_cents = 0
    min_delta_cents = 0 
    # 12/10/23 changed logging.debug to logging.info to surface the glides/slides

    for chord_num in np.arange(chorale_in_cents_slides.shape[1]): # some number of chords in every chorale.
        modified_chord = False
        chord_cents = chorale_in_cents_slides[:,chord_num,0] # this is the cent value
        octave = chorale_in_cents_slides[:,chord_num,1] # this is the octave value
        chord_12 = np.array([int(round(note / 100, 0) % 12) for note in chord_cents]) # original midi number
        note_names = np.array([keys[note] for note in chord_12])
        logging.info(f'chord# {chord_num}, {chord_cents = }, {chord_12 = }, {note_names = }, {octave = }')
        for note_num, note_cents, note_12, prev_note_cents, prev_12 in zip(count(0), chord_cents, chord_12, prev_chord_cents, prev_chord_12):
            if note_12 == prev_12: # if the two notes have the same 12TET note value, then inspect their cent values for differences between adjacent time steps
                if note_cents > 1150: note_cents = note_cents - 1200
                if prev_note_cents > 1150: 
                     temp_prev_note_cents = prev_note_cents - 1200 # how does this affect downstream processing?
                else: temp_prev_note_cents = prev_note_cents
                delta_cents = note_cents - temp_prev_note_cents # calculate the cent value difference # 
            #     if abs(delta_cents) > 1: 
                logging.info(f'checking slide size. {note_cents = }, {temp_prev_note_cents = }, {abs(delta_cents) = }')
                if 1 < abs(delta_cents) < max_cents_slide: # if it's more than 1 (should this be a larger slop value?) and less than max_cents_slide make the slide
                    modified_chord = True
                    logging.info(f'starting the slide. voice_num = {note_num}, {note_cents = }, {prev_note_cents = }, {temp_prev_note_cents = }, {delta_cents = }')
                    max_delta_cents = np.max([max_delta_cents, delta_cents])
                    min_delta_cents = np.min([min_delta_cents, delta_cents])
                    logging.info(f'{min_delta_cents = }, {max_delta_cents = }, {delta_cents = }')
                    logging.info(f'same 12 TET note, {delta_cents = }, chord# {chord_num}, voice# {note_num}, {keys[prev_12]}, {temp_prev_note_cents = }, {note_cents = }')
                    
                    prev_chord_num = chord_num - 1 # set the lookback index to one prior to the current chord number 
                    while prev_note_cents == chorale_in_cents_slides[note_num, prev_chord_num,0] and prev_chord_num >= 0: # if the cent value is the same, keep going back
                        logging.info(f'{prev_chord_num = }, chorale_in_cents_slides[{note_num}, {prev_chord_num}, 0]: {chorale_in_cents_slides[note_num,prev_chord_num, 0]}')
                        prev_chord_num -= 1
                    first_chord_num = prev_chord_num + 1 # store the first cent value equal to the one at the change
                    logging.info(f'found first instance of {prev_note_cents = } at voice {note_num} in chord# {first_chord_num}')
                    next_chord_num = chord_num # start searching for all the time slots that have the second cent value 
                    # while note_cents == chorale_in_cents_slides[note_num, next_chord_num, 0] and next_chord_num < chorale_in_cents_slides.shape[1] - 1: 
                    while next_chord_num < chorale_in_cents_slides.shape[1] and note_cents == chorale_in_cents_slides[note_num, next_chord_num, 0]:
                        logging.info(f'{next_chord_num = }, chorale_in_cents_slides[{note_num}, {next_chord_num}, 0]{chorale_in_cents_slides[note_num,next_chord_num, 0]}')
                        next_chord_num += 1
                    if next_chord_num == chorale_in_cents_slides.shape[1]: # if you are at the end of the array
                        next_chord_num += 1
                    last_chord_num = next_chord_num # store last one in the set equal to the one after the change
                    logging.info(f'found last instance of {note_cents = } at voice# {note_num} in chord# {last_chord_num - 1}')
                    slide_array = chorale_in_cents_slides[note_num, first_chord_num:last_chord_num, 0] # a list of cents, some at the initial value, others at the target value
                    u, ind = np.unique(slide_array, return_index=True)
                    slide_unique_order_preserved = u[np.argsort(ind)]
                    logging.info(f'need a slide from chord: {first_chord_num} to chord {last_chord_num} {slide_array = }, {slide_array.shape = }, {slide_unique_order_preserved = }')
                    ratio = round(np.power(2, delta_cents/1200), 6) # how large to make the slide, convert the cents to a decimal ratio. 6 decimal places is probably too many
                    logging.info(f'{delta_cents = }, {ratio = }')
                    chorale_in_cents_slides[note_num, first_chord_num:last_chord_num, 0] = prev_note_cents # set the cents in all the identified time slots to the initial cent value 
                    logging.info(f'about to fix the octaves across the slide. {chorale_in_cents_slides[note_num, first_chord_num:last_chord_num, 1] = }, {prev_note_cents = }')
                    if prev_note_cents > 1150: 
                        chorale_in_cents_slides[note_num, first_chord_num:last_chord_num, 1] = chorale_in_cents_slides[note_num, first_chord_num, 1]
                        logging.info(f'after the fix octaves across the slide. {chorale_in_cents_slides[note_num, first_chord_num:last_chord_num, 1] = }')
                    logging.info(f'chorale_in_cents_slides[{note_num}, {first_chord_num}:{last_chord_num}: {chorale_in_cents_slides[note_num, first_chord_num:last_chord_num, 0]}')
                    # smoothest array is this: f1504.0 0 256.0 -6 1 128 0.9860465 128 0.972093  
                    fn_array = np.array([t_num, 0, 256, -6, 1, 128, np.average((1, ratio)), 128, ratio]) # 'cubic64_64_128' segments of cubic polynomials,
                    logging.info(f'{[round(item,3) for item in fn_array[[0,8]]] = }, {fn_array.shape = }')
                    # look in the table of gliss ftables for one that nearly exactly matches the one required here. Strip off the 0th element, that's the table number
                    found = False
                    if stored_gliss.shape[0] > 0:
                        for look_for_fn in stored_gliss:
                            # if this ftable array is in the stored_gliss array, then use it.
                            if np.allclose(fn_array[1:], look_for_fn[1:], rtol = 1e-4): # relative tolerance level is small: 0.0001
                                found = True
                                logging.info(f'{found = }. Already stored this fn_array: {[round(item,3) for item in fn_array[[0,8]]] = } as ftable {look_for_fn[0] = }') 
                                logging.info(f'assigning {look_for_fn[0]} ftable to glides[{note_num}, {first_chord_num}:{last_chord_num}]')
                                glides[note_num, first_chord_num:last_chord_num] = look_for_fn[0] # store the existing fn number in all the chords that need it
                    logging.info(f'{found = }, {stored_gliss.shape = }')
                    if not found: # if you didn't find the array in the stored_gliss array, then store it there 
                        logging.info(f'did not find the array in {stored_gliss.shape = }. store this array as glide {t_num} at glides[{note_num}, {first_chord_num}:{last_chord_num}]')
                        logging.info(f'assigning {t_num} ftable to glides[{note_num}, {first_chord_num}:{last_chord_num}]')
                        glides[note_num, first_chord_num:last_chord_num] = t_num
                        stored_gliss = np.vstack((stored_gliss, fn_array))
                        logging.info(f'In newly found, after vstack. {[round(item,3) for item in fn_array[[0,8]]] = }, {t_num = }, {stored_gliss.shape = }')
                        t_num += 1
        prev_chord_cents = chord_cents
        prev_chord_12 = chord_12   
        if modified_chord: logging.debug(f'chord# {chord_num}, {chord_cents = }, {chord_12 = }, {note_names = }, {octave = }')
    logging.info(f'{min_delta_cents = }, {max_delta_cents = }')
    logging.info(f'end of build_glides_array. {chorale_in_cents_slides.shape = }, {glides.shape = }, {stored_gliss.shape = }, {t_num = }')
    return chorale_in_cents_slides, glides, stored_gliss, t_num  


def mismatch_check(chorale_in_cents, chorale):
      logging.debug(f'In mismatch_check. {chorale_in_cents.shape = }, {chorale.shape = }')
      mismatch = False
      prev_chord = np.zeros(4, dtype=int)
      for chord_num, chord_in_cents, chord_in_midi in zip(count(0,1), chorale_in_cents.T, chorale.T):
            if not np.array_equal(prev_chord, chord_in_midi):
                  final_12 = np.array([int(round(note / 100,0) % 12) for note in chord_in_cents])
                  original_12 = np.array([note % 12 for note in chord_in_midi])
                  best_voicing = np.array([np.array_equal(original_12, voicing) for voicing in np.array(list(permutations(final_12)))])
                  final_result = np.array(list(permutations(chord_in_cents)))[np.argmax(best_voicing)]
                  final_12 = np.array([int(round(note / 100,0) % 12) for note in final_result])
                  logging.debug(f'in mismatch_check in atu. {chord_num= }, {final_12 = }, {original_12 = }')
                  if not np.array_equal(final_12, original_12):
                        logging.debug(f'mismatch between the original MIDI notes {chord_num = }, {original_12 = }, {final_12 =  }')
                        print(f'mismatch between the original MIDI notes {chord_num = }, {original_12  = }, {final_12 =  }')
                        print(f'Original scale degrees: {original_12 % 12 = }\nScale degrees derived from the cent values: {final_12 = }')
                        print(f'{original_12 % 12 = }')
                        mismatch = True
            prev_chord = np.copy(chord_in_midi)
      return mismatch

def _find_limit(ratio_string, penalize_7_11=False, multiply=False):
        if len(ratio_string) == 1: # Fraction returns a '1' for the ratio 1/1. All other Fraction ops return a ratio
            den = ratio_string
            num = '1'
        else:
            num, den = ratio_string.split('/')
        max_num_den = int(num) + int(den)
        if multiply:
              max_num_den = int(num) * int(den)

        if penalize_7_11:
            if '7' in ratio_string :
                  max_num_den *= 2
            elif '13' in ratio_string or '17' in ratio_string or '11' in ratio_string:
                  max_num_den *= 3
            elif '19' in ratio_string or '23' in ratio_string or '29' in ratio_string:
                  max_num_den *= 4
      #   max_num_den = np.max([int(num), int(den)]) # I originally just used either the num or den, whichever is greater they switched to sum
        return max_num_den # int(num), int(den) 

# this builds an array of ratio, cents, num_dem for each ratio in the tonality diamond. If penalize_7_11, then double the value of num_dem
def build_tonal_diamond(limit_value, limit_denominator=50, penalize_7_11=False, multiply=False):
    tonal_diamond_ratios = np.array(dmu.build_all_ratios(limit_value = limit_value)) # assemble an array floating point ratios to the 31 limit # limit_value = limit_value
    tonal_diamond_ratios = np.append(tonal_diamond_ratios, [2.0], axis=0) # add 2:1 to the end of the array to make 257.
    tonal_diamond_ratios = np.unique(tonal_diamond_ratios, axis = 0) # reduce from 256 to a sorted list of 214 values
    # ratio, cents, num_dem
    # you now have a list of all the ratios in the tonality diamond to the 31 limit 
    # convert the ratios to cents. 
    tonal_diamond_cents = np.array([int(round(dmu.ratio_to_cents(just_ratio),0)) for just_ratio in tonal_diamond_ratios])
    # You now have a list of cent values that are within the tonality diamond to the 31 limit
    # assemble a list of numerators and denominators for all of the values in the ratio and cent arrays
    tonal_diamond_num_den = np.array([_find_limit(str(Fraction(just_ratio).limit_denominator(limit_denominator)), penalize_7_11=penalize_7_11, multiply=multiply) for just_ratio in tonal_diamond_ratios])
    
              
    # this array will enable you to score based on the numerators and denominators of the ratios to the 31 limit
    # Each array has 214 values, assuming limit_value = 31. 
    tonal_diamond_values = np.array([(ratio, cents, num_dem) for ratio, cents, num_dem in zip(tonal_diamond_ratios, tonal_diamond_cents, tonal_diamond_num_den)])
    logging.debug(f'{[var.shape for var in [tonal_diamond_ratios, tonal_diamond_cents, tonal_diamond_num_den, tonal_diamond_values]]}') 
    # for limit_value = 31: this results in [(214,), (214,), (214, 3)]
    # from now on, the arrays are sorted, so you can use np.searchsorted to find where the desired value would go if it existed. 
    logging.debug(f'{tonal_diamond_values.shape = }')
    return tonal_diamond_values

stringify = lambda x: '1/1' if x == 1 else str(Fraction(x).limit_denominator(50))

# when provided with a 4 note chord in midi_numbers (0-127) this function returns the steps in cents (1200 EDO)
# I assign values based on the 12TET cent values. 
def note_to_1200_edo(midi_numbers, original_12 = np.arange(0, 1200, 100)):
      # Convert a midi_number value of zero to -1. 0 indicates no number in this midi time_step format.
      if np.sum(midi_numbers) == 0: # watch out for a chord of all zeros. That's not right.
            logging.debug(f'{midi_numbers = }')
            return np.zeros(4, dtype = int)
      # convert all the midi_numbers to steps in cents unless 0
      ifzero = lambda num: -1 if num == 0 else original_12[num % 12] # do I still need this? Yes because otherwise you end up with zeros in notes.
      step_in_1200_edo = np.array([ifzero(note) for note in midi_numbers]) # execute the lambda function in a list comprehension
      # at this point you have converted the notes with zero values to another note value in the chord, so it won't influence the interval calculations.
      return step_in_1200_edo

def limit_format(values):
      # this function expects three values, and can't handle fewer. 
      ratio = values[0]
      cents = values[1]
      num_dem = values[2]
      return stringify(ratio), int(round(cents)), int(num_dem)

# This function is passed a 1 to n note chord in 1200 edo (cents), and returns the score.
# The score is calculated by examining the cent distance between each note and every other note in the chord. 
# For 4 notes, that's 6 compares.
# When it finds the ratio distance of an interval in tonal_diamond_values, it then sums the numerator and denominator of the ratio distance and returns the sum of the two as a score for that interval. 
# I'm still not certain if I should return the max of numerator and denominator or the sum of the same. 
# The latter will make the score difference more pronounced. I originally was going to use the product, but I decided not to.
# It sums the results of those six compares.
# what if the interval distance ratio is not found. With all the rounding I'm doing, it's sometimes has a mismatch. 
# I try one cent higher and one cent lower to see if the interval can be found nearby.
# @cache Can't cache numpy arrays, only hashable types like tuples. TypeError: unhashable type: 'numpy.ndarray'
def score_chord_cents(chord_1200, tonal_diamond_values, tolerance = 1):
      score = 0
      logging.debug(f'in score_chord_cents')
      for notes in combinations(chord_1200, 2): # compare every note in the chord to every other note in the chord two at a time, 6 compares for a 4 note chord
      # for notes in permutations(chord_1200,2): # just gives 2x the score from combinations. No new information., 
            distance = abs(notes[0] - notes[1])
            # need to search for this distance in the tonal_diamond_cents array
            logging.debug(f'{notes = }, {distance = }')
            found = False
            index_to_limits = 0
            if distance > 0:
                  for gap in np.array([0, -1 * tolerance, tolerance]): # it checks the distance plus or minus tolerance
                        logging.debug(f'checking near distances. {gap = }')
                        index_to_limits = np.searchsorted(tonal_diamond_values[:,1], distance + gap)
                        logging.debug(f'{index_to_limits = }, {distance + gap = }') # gap = 0, distance = 316, index = 56
                        if index_to_limits > tonal_diamond_values.shape[0]:
                              logging.debug(f'{index_to_limits = }, should not exceed {tonal_diamond_values.shape = }')
                        if tonal_diamond_values[index_to_limits, 1] == distance + gap: # example: 316 is in the table
                              found = True
                              logging.debug(f'found a cent in the table. {limit_format(tonal_diamond_values[index_to_limits])}')
                              break
                  if not found:
                        score += 1000 # this is a stopgap remedy to prevent moving a note. 
                        logging.debug(f'could not find the interval in the ratio table. {distance = }')
                  # logging.debug(f'{tonal_diamond_values[index_to_limits,2] = }')
                  logging.debug(f'{notes[0]}, {notes[1]}, {distance = }, {tonal_diamond_values[index_to_limits, 2]}')
                  score +=  tonal_diamond_values[index_to_limits, 2] # 2 is max of num_den for this discovered interval
      logging.debug(f'in score_chord_cents. {round(score,1) = }') # 8/19/23 should I make this division? 8/27/23: no, it's not necessary.
      return round(score,1)

# the hotter the temperature (closer to 1.0) the more likely it will choose values that are less optimal. As it cools, it is more likely to choose the optimum. 
def annealing(temperature, range = 7): 
      return int(np.round(range * temperature,0))


# this function takes in a 4-note chord in cents and returns a optimized chord also in cents
# it picks the best choice for the six intervals in a 4-note chord, optimized by low integer ratios and distance from original.
# 10/24/24 I'd like to make sure the range of intervals to choose from does not include any that would cause a change of the midi number
# 10/31/24 Added the ability to pick the 2nd best alternative if sim_anneal=True. 
# This routine is called 23 times for every chord, representing all possible permutations of a chord. The best one is kept. 
# on 11/10/24 - I changed the try_permutations to call numpy.roll instead of permutations. They both evaluate every chord with different starting arrangements, which I think is the benefit from permutations. Not sure.
# 11/10/24 Modify find_intervals to systematically try the best alternatives instead of randomly choosing an alternative based on temperature and mass checking. I need to get rid of all the conflicting options and parameters in this function. 
def find_intervals(initial_chord, tonal_diamond_values, ratio_factor = 1.0, dist_factor = 1.0, range = 6, sim_anneal = False, temperature = 1.0):
      already_changed = np.repeat(False, 6) # keep track of notes whose cent values were changed
      order_of_compares = combinations(np.arange(4),2) # this generates all possible pairs of indices into the initial_chord array.
      logging.debug(f'in find_intervals. {initial_chord = }')
      # find the intervals between two notes in the chord using itertools combinations. 
      for inx1, inx2 in order_of_compares:
            first = initial_chord[inx1]
            sec = initial_chord[inx2]
            logging.debug(f'in find_intervals. {inx1 = }, {inx2 = }, {first = }, {sec = }, diff: {np.abs(first - sec)}, {sim_anneal = }, {range = }, temp: {round(temperature,2)}')
            distance = abs(first - sec) # distance in cents from one note to the another
            # if first < sec: 
            #       cent_moves = 1
            # else:
            #       cent_moves = -1
            cent_moves = 1 if first < sec else -1
            logging.debug(f'from {first = } to {sec = }: {distance = }, {cent_moves = }')
            if distance == 0:
                  break
            # this returns the index into tonal_diamond_values that is close to or at the optimal cent choice
            initial_ratio_index = np.searchsorted(tonal_diamond_values[:,1], distance)
            logging.debug(f'{initial_ratio_index = }, pointing to: {limit_format(tonal_diamond_values[initial_ratio_index])}, {range = }')
            indices_to_tonal_diamond = np.arange(initial_ratio_index - range, initial_ratio_index + range, 1) # pick cent values from ratios higher and lower than the initial. Then trim the indices_to_tonal_diamond to valid indices (no negative numbers or numbers outside the range of the tonality diamond)
            indices_to_tonal_diamond = np.array([inx for inx in indices_to_tonal_diamond if inx < tonal_diamond_values.shape[0] and inx >= 0])
            logging.debug(f'{indices_to_tonal_diamond.shape[0] = } pointers to ratios to evaluate: {indices_to_tonal_diamond}')       
            # print the whole array before trimming
            logging.debug(f'{[(inx, limit_format(tonal_diamond_values[inx])) for inx in indices_to_tonal_diamond]}')
            # make sure the range does not include cent values that would resolve to a different midi value. 
            banned_intervals = np.zeros(indices_to_tonal_diamond.shape[0], dtype = int)
            for inx3, inx4 in zip(count(0,1), indices_to_tonal_diamond):
                  if int(round((first + (tonal_diamond_values[inx4,1] * cent_moves)) / 100,0)) != int(round(sec / 100,0)):
                       logging.debug(f'These should be equal: {first + tonal_diamond_values[inx4,1] * cent_moves = }, {int(round(sec / 100,0)) = }')
                       logging.debug(f'We expect the target cent value {int(round((first + (tonal_diamond_values[inx4,1] * cent_moves)) / 100,0))} to have a midi value: {int(round(sec / 100,0))} Banning it.')
                       banned_intervals[inx3] = 1
            if banned_intervals.any(): 
                  logging.debug(f'{banned_intervals = }')
                  # A big thank you to mistral-nemo for coming up with this solution. Very nice. 
                  indices_to_tonal_diamond = indices_to_tonal_diamond[banned_intervals == 0]
                  logging.debug(f'New list of {indices_to_tonal_diamond.shape[0] = }, {indices_to_tonal_diamond = }')
            # choose the ratio that provides a cent value that is close to the initial cent value. 
            # Here is the key choice of the whole application, choosing the best ratio that meets the conditions.
            # but sometimes the 2nd or 3rd choice might be better. 
            if (not sim_anneal):
                  best_choice_overall = np.argmin(abs(tonal_diamond_values[indices_to_tonal_diamond,1] - distance) * dist_factor + tonal_diamond_values[indices_to_tonal_diamond,2] * ratio_factor) # just return the optimal and be done with it.
                  logging.debug(f'this path is only for {sim_anneal = }  Only for the former, not the latter')
            else: # If you are passed sim_anneal=True, then use simulated annealing method
                  all_choices = np.argsort(abs(tonal_diamond_values[indices_to_tonal_diamond,1] - distance) * dist_factor + tonal_diamond_values[indices_to_tonal_diamond,2] * ratio_factor)
                  logging.debug(f'{sim_anneal = }, {all_choices.shape = }')
                  alternate = np.min([annealing(temperature, range = range), all_choices.shape[0] - 1]) # limit alternate to the all_choices array size (could be 24, or 1) or the annealing temp
                  logging.debug(f'{alternate = }, {all_choices.shape = }')
                  if all_choices.shape[0] > 1: # normally true. But some small ratios have full ban array
                        best_choice_overall = all_choices[alternate] # pick either the optimum or near optimum, based on probabilities. High temperature means more freedom of choice
                        logging.debug(f'using {sim_anneal = }, {alternate = },found {best_choice_overall = }, temp: {round(temperature,2)}, itds: {indices_to_tonal_diamond.shape[0]}, chosen ratio: {limit_format(tonal_diamond_values[indices_to_tonal_diamond[best_choice_overall]])}')
                  else:
                        logging.debug(f'{all_choices = }, {initial_chord = }')
                        best_choice_overall = np.argmin(abs(tonal_diamond_values[indices_to_tonal_diamond,1] - distance) * dist_factor + tonal_diamond_values[indices_to_tonal_diamond,2] * ratio_factor)
            
            chosen_vs_target = abs(distance - tonal_diamond_values[indices_to_tonal_diamond[best_choice_overall], 1])
            logging.debug(f'Optimizer choice: {limit_format(tonal_diamond_values[indices_to_tonal_diamond[best_choice_overall]])}, {first = }, {sec = }, delta: {distance * cent_moves}, {chosen_vs_target = }')
            if tonal_diamond_values[indices_to_tonal_diamond[best_choice_overall], 1] == distance: # if the new value will not change don't do it
                  logging.debug(f'in find_intervals. no change needed to  {initial_chord[inx2] = }. already at the desired cent value')
            else: # you might want to change the second note in the interval if it makes the chord score lower
                  if already_changed[inx2] and not sim_anneal: 
                        logging.debug(f'Already changed {inx1} to {inx2}')
                        # you have already changed this chord note once. Evaluate if you should change it again.
                        prev_score = score_chord_cents(initial_chord, tonal_diamond_values) # before the second change to this note
                        logging.debug(f'score for the chord before changing {initial_chord = }: score = {prev_score}')
                        prev_chosen_note = initial_chord[inx2] # save what it used to be
                        new_note = (initial_chord[inx1] + cent_moves * tonal_diamond_values[indices_to_tonal_diamond[best_choice_overall], 1]) % 1200 
                        logging.debug(f'proposed {new_note = }')
                        initial_chord[inx2] = new_note # stick the new one into the array temporarily 
                        new_score = score_chord_cents(initial_chord, tonal_diamond_values)
                        logging.debug(f'score for the chord after making a change to {initial_chord = }: score = {new_score}')
                        if new_score > prev_score:
                              logging.debug(f'{new_score = } is higher than the {prev_score = }. undoing the change ')
                              initial_chord[inx2] = prev_chosen_note
                        else:
                             logging.debug(f'new best interval. {initial_chord = }, {first = }, {sec = }, diff: {np.abs(first - sec)},')
                  else: # not already_changed[inx2] go ahead and make the change. It can be overriden later if a better choice is found.
                        initial_chord[inx2] = (initial_chord[inx1] + cent_moves * tonal_diamond_values[indices_to_tonal_diamond[best_choice_overall], 1]) % 1200
                        logging.debug(f'First change to {inx2}: {initial_chord = }')
                  already_changed[inx2] = True
            logging.debug(f'end of find_intervals. new {first = }, {sec = }, {np.abs(first - sec) = }, {initial_chord = }')
      return initial_chord

# this function converts a four note chord in midi values into a tuned four note chord in cents
# +-- tuned chord
# |               +-- score of this tuned chord
# |               |           +-- how many iterations it took before it found a chord that scored at or below max_score
# |               |           |                              +-- 4 note chord in midi values
# |               |           |                              |     +-- prebuilt tonality diamond to an arbitrary limit
# |               |           |                              |     |              +--  temperature level
# |               |           |                              |     |              |                            +-- inverse of temperature
# chord_in_cents, final_cost, iterations = try_permutations(chord, tonal_diamond, ratio_factor = ratio_factor, dist_factor = dist_factor,
#  +-- maximum acceptable score. If it finds a score this low, it will decide that it's finished looking
#  |                      +-- how high and low will it go looking for the ideal ratio from an initial value
# switched to permutations when I implemented annealing function, temperature, cooling_rate, improvement_attempts
def try_permutations(initial_chord, chord_in_1200, tonal_diamond_values, \
                  ratio_factor = 1, dist_factor = 1, range = 6, improvement_attempts = 20, \
                  cooling_rate = 0.98, bypass_permutations = False, sim_anneal = False):
      logging.debug(f'in try_permutations. {initial_chord = }, initial tuning: {chord_in_1200 = }')
      num_notes = initial_chord.shape[0]
      best_result = chord_in_1200
      best_score = 99_999
      iterations = 0
      temperature = 1.0
      if improvement_attempts > 0: sim_anneal = True
      score = score_chord_cents(chord_in_1200, tonal_diamond_values)
      logging.debug(f'start permutations. {chord_in_1200 = }, initial {score = }, temp: {round(temperature,2)}')
      if bypass_permutations: # use roll instead of permutations
            list_of_intervals = [np.roll(chord_in_1200.reshape(num_notes),roll_amt) for roll_amt in np.arange(num_notes)]
      else: # use permutations instead of rolls
            list_of_intervals = np.array(list(permutations(chord_in_1200.reshape(num_notes,))))
      # Regardless of the way you choose the order of intervals, try to optimize the choices
      for inx, initial_chord in zip(count(0,1), list_of_intervals): 
            logging.debug(f'permutation: {inx}. start here {initial_chord = }, midi numbers: {[int(round(note / 100,0)) for note in initial_chord]}')
            # call find_intervals first without sim_annealing
            result = find_intervals(initial_chord, tonal_diamond_values, ratio_factor = ratio_factor, dist_factor = dist_factor, range = range, sim_anneal = False, temperature = temperature) 
            score = score_chord_cents(result, tonal_diamond_values) # 
            if score < best_score: 
                  best_score = score
                  best_result = np.copy(result) # store the best so far
                  logging.debug(f'new best in try_permutations: {inx}: {score = }, {best_score = }, {best_result = }, temp: {round(temperature,2)}, sim_anneal = False')
            iterations += 1
            tries = 0
            # keep trying to find a better score. Keep saving the best result and best score. Don't stop at an arbitrary score. Keep optimizing.
            # sim_annealing here
            temperature = 1.0
            # improvement_attempts = best_score // 2 # try this out. It would mean lots of iterations if the score is bad, not so many otherwise
            while tries < improvement_attempts:
                  result = find_intervals(initial_chord, tonal_diamond_values, ratio_factor = ratio_factor, dist_factor = dist_factor, range = range, sim_anneal = sim_anneal, temperature = temperature) 
                  score = score_chord_cents(result, tonal_diamond_values)
                  logging.debug(f'is this better? {score < best_score}, {score = }, {best_score = },')
                  if score < best_score: # if the result is better than the best so far 
                        best_score = score 
                        best_result = np.copy(result) 
                        logging.debug(f'new best at permutation: {inx}: with sim_annealing. {iterations = }, {tries = }, temp: {round(temperature,2)}, {score = }, {best_score = }, {best_result = }')
                  tries += 1 
                  temperature *= cooling_rate
                  if abs(temperature) <= 1e-2:
                        break
                  iterations += 1
            logging.debug(f'after {iterations = } {tries = }, {score = }, {best_result = }, {best_score = }, temp: {round(temperature,2)}')
      logging.debug(f'after all permutations: {iterations = }, {best_result = }, {best_score = }, temp: {round(temperature,2)}')
      return best_result, best_score, iterations


def transpose_top_notes(final_result, top_notes, chord_number, midi_notes):
      # This function is presented with a tuned chord, and an array of top_notes with (12TET value, cent value)
      # the goal of the function is to strive to move the chord so that the highest priority top_notes appear at the requested cent value.
      # It finds notes in the chord that are also in the top_notes. The first one found becomes the target for the transposition.
      gap = 0
      original_midi_12 = midi_notes % 12 # find the 0-11 value of the original midi chord
      logging.debug(f'in transpose_top_notes. {chord_number = } Original arrangement: {midi_notes = }, {original_midi_12 = }')
      final_12 = np.array([int(round(note / 100,0) % 12) for note in final_result]) # find the 12TET scale (0-11) equivalent of final_result
      logging.debug(f'in transpose_top_notes. {chord_number = } before rearranging. {final_result = }, {final_12 = }')
      
      
      # find the permutation of the final_12 that is identical to the original midi chord
      
      best_voicing = np.array([np.array_equal(original_midi_12, voicing) for voicing in np.array(list(permutations(final_12)))])
      logging.debug(f'in transpose_top_notes. all permutations: {[voicing for voicing in np.array(list(permutations(final_12)))] = }')
      logging.debug(f'in transpose_top_notes. {chord_number = } {best_voicing = }')
      final_result = np.array(list(permutations(final_result)))[np.argmax(best_voicing)]

      final_12 = np.array([round(note / 100,0) % 12 for note in final_result]) # find the new locations for midi values
      logging.debug(f'{chord_number = } in transpose_top_notes. after rearranging. {chord_number = } {final_result = }, {final_12 = }')
      found = np.zeros(4, dtype=int) # assume you haven't found a top note yet. 
      for top_note, top_cent in top_notes.T: # step through the top_notes until you find one to transpose to, then stop looking 
            #  +-- if you haven't found one yet
            #  |                     +-- and there is one that you have just found
            if found.any() == 0 and (top_note in final_12): # you found 1st top_note in the midi values of chord
                  logging.debug(f'is the {top_note = } in {final_12 = } ?')
                  found = np.where(final_12 == top_note, 1, 0) # where is this top_note midi value in the chord? Stick a 1 where found
                  logging.debug(f'located {top_note} in {final_12} at locations: {found}')
                  if found.any() > 0: # found at least one match between the midi_note values in the chord and the top_notes
                        logging.debug(f'at least one note in final_result was in top_notes {final_result[np.nonzero(found)] = }')
                        if final_result[np.nonzero(found)][0] == top_cent:  # if the cent value in the chord and in top_notes is the same
                              logging.debug(f'{top_cent = } is right where it belongs. first come, first served. Bail.')
                        else:
                              if top_cent == 0 and final_result[np.nonzero(found)][0] > 1150: 
                                   top_cent = 1200 # rounds up to 1200 so the next calculation will be correct
                              gap = top_cent - final_result[np.nonzero(found)][0]
                              # check to see if making this change would change the original the midi_note to another midi_note. 
                              # if so, don't do it. 
                              logging.debug(f'check to ensure this gap will not change the midi_note value. {gap = }')
                              f_12 = np.array([int(round(note / 100, 0)) % 12 for note in final_result + gap])
                              m_12 = midi_notes % 12
                              if np.array_equal(f_12, m_12):
                                    final_result = final_result + gap
                                    logging.debug(f'made a transposition to the chord. {gap = } {final_result = } ')
                                    break
                              else: logging.debug(f'arrays not equal. Do not transpose: {f_12} ne {m_12}')
      
      final_result = final_result % 1200
      if found.any() == 0:                  
           logging.info(f'No top_notes in chord {chord_number = }, {final_result = }')
           print(f'No top_notes in chord {chord_number = }, {final_result = }')
      logging.debug(f'after transposition: {chord_number = }, {final_result = }')
      # here is where I should do the rearrangement of the chord to find the best voicing. But I need the original midi chord to do that.
      return final_result, gap

# This function clips all the notes in the notes_features_15 array to the min and max octaves and volumes for the voice
def clip_note_features(notes_features_15, voice_time): # start here
      for inx in np.arange(notes_features_15.shape[0]): # how many notes with 15 features are in the input stream?
            short_name, _ = dmu.show_voice_time_short_name(notes_features_15[inx,[6]], voice_time) # returns short_name, csound_voice_number. Discard the latter value.
            logging.debug(f'{inx = }, {short_name = }\n{[round(feature,0) for feature in notes_features_15[inx,[6,4,5,14]]]}') # [[6, 4, 5, 14]] voice, note, octave, volume  array([[ 0., 86.,  5.,  7.],
            logging.debug(f'{voice_time[short_name]["min_oct"] = }, {voice_time[short_name]["max_oct"] = }, {voice_time[short_name]["volume_factor"] = }') # clipping octave volume information
            note_cents = notes_features_15[inx,4] # at some point I'll clip the octave if it's at the max and the note_cents is greater than 300 cents.
            logging.debug(f'before adjusting the volume by {voice_time[short_name]["volume_factor"] = }, {round(notes_features_15[inx,14],1) = }]')
            if notes_features_15[inx,14] > 0: notes_features_15[inx,14] += voice_time[short_name]["volume_factor"]
            logging.debug(f'after adjusting the volume {round(notes_features_15[inx,14],1) = }, before adjusting octave: {notes_features_15[inx,5] = }]')
            
            notes_features_15[inx,5] = np.max((voice_time[short_name]["min_oct"], notes_features_15[inx,5]))
            notes_features_15[inx,5] = np.min((voice_time[short_name]["max_oct"], notes_features_15[inx,5]))
            logging.debug(f'after adjusting octave: {notes_features_15[inx,5] = }, cent value of note: {notes_features_15[inx,4] = }]')
            if notes_features_15[inx,5] == voice_time[short_name]["max_oct"] and note_cents > 350:
                  notes_features_15[inx,5] -= 1 # take it down an octave it's at the max and has a high cent value
            logging.debug(f'{inx = }, {[round(feature,0) for feature in notes_features_15[inx,[6,4,5,14]]]}') #   
      logging.debug(f'in clip_note_features. {np.sum(notes_features_15[5]) = }')
      return notes_features_15

# This function will inspect MIDI chords and replace any 0's with another note that is not zero. 
# This is to prevent polution of the scores for a chord that includes 0, since 0 means it's silent, not the note C.
# zeros in midi numbers mean the note is silent. 
def remove_zeros_from_midi(initial_chord):
      saved_values = np.array(np.nonzero(initial_chord)) # save the index to the initial_chord of those values that are not zero
      zeros = 0
      # print(f'{saved_values.shape = }')
      if saved_values.shape == (1,0): # if they are all zeros, return an array of zeros
            return np.zeros(4, dtype = int)
      if saved_values.shape[1] < 4: # not all are zeros, but some are. Replace the zeros with the first non-zero value in the chord
            for inx, note in zip(count(0,1), initial_chord):
                  if note == 0:
                        logging.debug(f'in remove_zeros_from_midi. {initial_chord = }, {initial_chord % 12} {zeros = }, {note = }, {saved_values = }')
                        initial_chord[inx] = initial_chord[saved_values[0, zeros % saved_values.shape[1]]]
                        zeros +=1
      return initial_chord

# This function is passed a 4-note midi chord and checks if it's in the cache. If found, it returns the cent value of a previously analyzed chord, if any. If not found it returns 4 zeros. I don't use it any more. 8/17/24. 
def scan_chord_cache(chord, chord_cache):
    for cache in chord_cache:
        if np.array_equal(chord, cache[:4]):
            logging.debug(f'found a match and returning {cache = }')
            return(cache[4:]) # cent values for this chord
    logging.debug(f'no match found in {chord_cache.shape[0] = }')
    return np.zeros((1, 4), dtype = int)

# 8/17/24 This function takes a chorale of midi notes and returns a chorale with cent values and octaves
# it currently uses the try_permutation function to check all the possible arrangements of the notes in the chord.
def midi_to_notes_octaves_trimmed(chorale, top_notes, tonal_diamond, ratio_factor = 1, dist_factor = 1, \
            flats = True, range = 6, use_perm_or_roll = True, improvement_attempts = 6, cooling_rate = 0.98, bypass_permutations = False): 
      logging.debug(f'In midi_to_notes_octaves_trimmed. {chorale.shape = }') # In midi_to_notes_octaves. chorale.shape = (4, 256)
      # this function is passed a numpy array of note numbers in midi format, four per time step SATB. input is of the form: voice, midi_note
      # it converts the midi numbers into two features: cents and octaves
      # It returns a numpy array of (voices, notes, features), but only two features (cents and octaves)
      keys = set_accidentals(flats)
      # assigning the octaves is pretty trivial. Except when the cents are 1150 or more. 
      octave = np.array([midi_number // 12 for midi_number in chorale]) # a few of these will need to be reduced if the cents come out just under 1200
      logging.debug(f'octave values & counts by voice:')
      logging.debug([np.unique(voice, return_counts=True) for voice in octave])
      logging.debug(f'{chorale.T.shape = }')

      scores = np.zeros(chorale.shape[1])
      score_inx = 0
      total_score = 0
      chorale_in_cents = np.zeros((chorale.T.shape), dtype = int) # this will be filled with the final tuned and transposed chords
      prev_chord = np.zeros(4, dtype = int)
      max_iterations = 0
      for inx, chord in zip(count(0,1), chorale.T):
            chord = remove_zeros_from_midi(chord) # a midi value of zero indicates that the voice is silent. 
            # Replace the zero with another note in the chord. I don't think I have that problem any more. But who knows for certain any more.
            if np.array_equal(chord, prev_chord):
                  logging.debug(f'same midi values in this chord as the previous. Assign the previous retuning to this chord. {chord = },  {prev_chord = }\n')
                  chorale_in_cents[inx] = chorale_in_cents[inx - 1]
                  # this may need to be removed if I get the multiple scores logic implemented.
            else:
                  prev_chord = np.copy(chord) # make a new array that is a copy. Original not affected by changes to the copy unless the original is a python object. 
                  # provide an initial tuning using the top_notes values for each note in the chord. 
                  logging.debug(f'{chord = }, {top_notes.shape = }, {inx = }')
                  chord_in_1200 = np.array([top_notes[1][np.where(top_notes[0] == chord[inx] % 12)] for inx in np.arange(chord.shape[0])]).reshape([4]) # added 10/29/24 to start at a better initial value than 12 TET
                  # logging.debug(f'After assigning initial value to {chord % 12 = }, result is; {chord_in_1200 = }')
                  final_cost = score_chord_cents(chord_in_1200, tonal_diamond)
                  logging.debug(f'score using initial values from top_notes: {final_cost = }')
                  if use_perm_or_roll: 
                       logging.debug(f'calling try_permutations. chord_num: {inx}, {chord = }, {chord % 12 = }, {ratio_factor = }, {range = }, {use_perm_or_roll = }, {improvement_attempts = }, {cooling_rate = } ') 
                       chord_in_cents, final_cost, iterations = try_permutations(chord, chord_in_1200, tonal_diamond, ratio_factor = ratio_factor, dist_factor = dist_factor, range = range, improvement_attempts = improvement_attempts, cooling_rate = cooling_rate, bypass_permutations = bypass_permutations)
                       max_iterations = np.max([max_iterations, iterations])
                       logging.debug(f'before transposition. {chord_in_cents = }')
                       trans_chord_in_cents, gap = transpose_top_notes(chord_in_cents, top_notes, inx, chord)
                       logging.debug(f'{trans_chord_in_cents = }, transposed by {gap = }')                        
                       chorale_in_cents[inx] = trans_chord_in_cents
                       logging.debug(f'after transposing and rearranging: chord_num: {inx}, {chorale_in_cents[inx] = }, {[keys[int(round(note / 100, 0) % 12)] for note in chorale_in_cents[inx]]}, score: {final_cost}')
                  else:
                       trans_chord_in_cents = chord_in_1200 # this is the tuning using the top_notes unchanged, a tempered 12 note scale. 
                       chorale_in_cents[inx] = trans_chord_in_cents 
                       iterations = 0
                       max_iterations = np.max([max_iterations, iterations])
                       
                  total_score += final_cost 
                  scores[score_inx] = final_cost
                  score_inx += 1
                  
            # if any note has cents above 1150, then you need to reduce the octave by one.
            for voice_num, note in zip(count(0,1), trans_chord_in_cents):
                  if note > 1150: 
                        logging.debug(f'{octave[voice_num, inx] = }')
                        octave[voice_num, inx] -= 1
                        logging.debug(f'found {note = } greater than 1150, reduce octave for {voice_num = }, chord {inx} octave[{voice_num}, {inx}]')
                        logging.debug(f'{octave[voice_num, inx] = }')
      scores = scores[:score_inx] # clip it to just the chords with valid scores
      logging.info(f'# of scores: {score_inx}, total_score: {total_score}, max_iter: {max_iterations}, average score: {round(total_score / score_inx,1)}')
      # for inx, chord in zip(count(0,1),chord_in_cents):
      #       if inx % 4 == 0:
      #             logging.info(f'# of scores: {chord}')
      logging.info(f'# of scores: {chorale_in_cents.shape = }, {[chord for chord in chorale_in_cents[::4,:]] = }')
      logging.debug(f'{chorale_in_cents.shape = }, {octave.shape = }') 

      return np.stack((chorale_in_cents.T, octave), axis = 2), scores 

# the goal of this function is to string a bunch of octave changes together 
# target_array_value = np.array([[1,1,1,1,1,1,1,1,1,1,1,1,2,2,2,2,2,2,2,2,-1,-1,-1,-1,-1,-1,-1,-1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
#                 [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,1,1,1,1,1,1,1,1,1,1,1,2,2,2,2,2,2,2,2,-1,-1,-1,-1,-1,-1,-1,-1],
#                 [-1,-1,-1,-1,-1,-1,-1,-1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,1,1,1,1,1,1,1,1,1,1,1,2,2,2,2,2,2,2,2],
#                 [2,2,2,2,2,2,2,2,-1,-1,-1,-1,-1,-1,-1,-1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,1,1,1,1,1,1,1,1,1,1,1]])
#
# once target_array_value is assembled, you will add it to the octave_array, then the result is multiplied by the octave_mask
# the octave_mask is the same dimension and contains only 0's and 1's
# dimension of target_array_value must be (voices, chorale.shape[1])
# repeats is how many times each 1/16th note is repeated in the chorale.
# notice that row 1 is the same as row 0 rolled by some number that is a multiple of repeats. 
# This could be used to create all voices, just roll the initial array to create additional dimensions.
# How long you stay in place must be a multiple of repeats. Stay is the maximum length to stay in place, multiplied by repeats. like repeats * 3 or repeats * 6 at max
# 
def build_octave_alteration_mask(repeats, voices, chorale, \
            octave_stretch = 4, p1 = [.2, .3, .3, .2], octave_reduce = 2, stay = 7, \
            p2 =  [.1, .1, .2, .2, .2, .1, .1]):
      octave_alteration_mask = np.empty(0, dtype = int)
      done = False
      # p1 needs to sum to 1 - for octave_stretch = 5 p1 = [.1, .2, .3, .2, .2]
      # was p1 = [.2, .3, .3, .2] but I needed to make it stretch farther
      while not done:
            # returns a single number 0,1,2,3,4,5 - 2 = -2,-1,0,1,2,3 rarely hitting the largest and smallest values
            some_octave_change = rng.choice(octave_stretch, p = p1) - octave_reduce
            some_repeat_value = (1 + rng.choice(stay, p = p2)) * repeats
            repeated_octave_change = np.repeat(some_octave_change, some_repeat_value, axis = 0)
            octave_alteration_mask = np.concatenate((octave_alteration_mask, repeated_octave_change), axis = 0)
            done = octave_alteration_mask.shape[0] > chorale.shape[1] 
      octave_alteration_mask = octave_alteration_mask[:chorale.shape[1]] # cut off the excess array elements
      return np.array([np.roll(octave_alteration_mask, iteration * repeats, axis = 0) for iteration in np.arange(voices)])

# the following is designed to build a mask that sets long strings of zeros and ones.
# the result is an octave mask that has long held notes followed by long rests, at least as long as the repeats value
# This is used in the woodwind_part to create the long held notes. It does not spread the octaves out
def build_long_mask(repeats, voices, chorale, p1 = [.5, .5], stay = 7, p2 =  [.1, .1, .2, .2, .2, .1, .1]):
      octave_alteration_mask = np.empty(0, dtype = int)
      done = False
      while not done:
            some_octave_change = rng.choice(2, p = p1)  # returns a zero or one, mostly zero
            some_repeat_value = (1 + rng.choice(stay, p = p2)) * repeats # pick a number between 1 and 7 inclusive to stay a zero or one
            repeated_octave_mask = np.repeat(some_octave_change, some_repeat_value, axis = 0)
            octave_alteration_mask = np.concatenate((octave_alteration_mask, repeated_octave_mask), axis = 0)
            done = octave_alteration_mask.shape[0] > chorale.shape[1] 
      octave_alteration_mask = octave_alteration_mask[:chorale.shape[1]] # cut off the excess array elements
      octave_alteration_mask = np.array([np.roll(octave_alteration_mask, iteration * repeats, axis = 0) for iteration in np.arange(voices)])
      return octave_alteration_mask

# This functions fills out the gliss, upsamples, envelopes, and velocities for each note in as interesting a way as possible. It's no longer used, after modifying it to include glides 9/23
def add_features(voices_notes_features, guev_array):
      gls, gls_p, ups, ups_p, env, env_p, vel, vel_p = np.moveaxis(guev_array, 0, 0)
      # logging.debug(f'gls, gls_p, ups, ups_p, env, env_p, vel, vel_p: {[value for value in (gls, gls_p, ups, ups_p, env, env_p, vel, vel_p)]}')
      # voices_notes_features shape = (4, 256, 2) (voices, notes, features (note, octave))
      break_point = voices_notes_features.shape[1] // env.shape[0] # # of notes divided by the shape of env
         
      notes = voices_notes_features[:,:,0] # the 0th feature is the note # (4, 256)
      octaves = voices_notes_features[:,:,1] # the 1th feature is the octave # (4, 256)
      # set the features for each note in the chorale, all voices
      gliss = np.zeros(notes.shape, dtype = int)
      upsample = np.zeros(notes.shape, dtype = int)   
      envelope = np.zeros(notes.shape, dtype = int)
      velocity = np.zeros(notes.shape, dtype = int)  
      
      # move from one set of features to the next. gls, ups, env, vel
      for voice in np.arange(notes.shape[0]):
            # for every note in the voice
            # logging.debug(f'first note in voice: {voice = } {notes[voice, 0] = }')
            gls_i = 0
            ups_i = 0
            env_i = 0
            vel_i = 0   
            prev_note = notes[voice, 0]
            prev_gls = rng.choice(gls[gls_i], p = gls_p[gls_i])
            prev_ups = rng.choice(ups[ups_i], p = ups_p[ups_i])
            prev_env = rng.choice(env[env_i], p = env_p[env_i])
            prev_vel = rng.choice(vel[vel_i], p = vel_p[vel_i])
            for note in np.arange(notes.shape[1]):
                  if notes[voice, note] != prev_note:
                        # logging.debug(f'new note: {voice = }, {note = }, {notes[voice, note] = }, {gls_i = }')
                        gliss[voice, note] = rng.choice(gls[gls_i], p = gls_p[gls_i])
                        upsample[voice, note] = rng.choice(ups[ups_i], p = ups_p[ups_i])
                        envelope[voice, note] = rng.choice(env[env_i], p = env_p[env_i])
                        velocity[voice, note] = rng.choice(vel[vel_i], p = vel_p[vel_i])
                        prev_note = notes[voice, note]
                        prev_gls = gliss[voice, note]
                        prev_ups = upsample[voice, note]
                        prev_env = envelope[voice, note]
                        prev_vel = velocity[voice, note]
                  else:
                        # logging.debug(f'{notes[voice, note] = }')
                        gliss[voice, note] = prev_gls
                        upsample[voice, note] = prev_ups
                        envelope[voice, note] = prev_env
                        velocity[voice, note] = prev_vel

                  if note % break_point == 0 and note > 0:
                        # logging.debug(f'{note = }, {note % break_point = }, {env_i = } {env[env_i]}')
                        gls_i = np.min((gls.shape[0] - 1, gls_i + 1))
                        ups_i = np.min((ups.shape[0] - 1, ups_i + 1))
                        env_i = np.min((env.shape[0] - 1, env_i + 1))
                        vel_i = np.min((vel.shape[0] - 1, vel_i + 1))
                        # logging.debug(f'increased indices: {env_i = } {env[env_i]}')
              
      return np.stack((notes, octaves, gliss, upsample, envelope, velocity), axis = 0) 

# added 9/1/23 to include the glides for the woodwinds_part.
def add_features_glides(notes_octaves, glides, guev_array):
      gls, gls_p, ups, ups_p, env, env_p, vel, vel_p = np.moveaxis(guev_array, 0, 0)
      logging.debug(f'in add_features_glides. {notes_octaves.shape = }, {glides.shape = }, {guev_array.shape = }')
      # notes_octaves shape = (voices, notes, features (note, octave))
      break_point = notes_octaves.shape[1] // env.shape[0] # # of notes divided by the shape of env
      # split the octaves and notes into different array.
      notes = notes_octaves[:,:,0] # the 0th feature is the note # (4, 256)
      octaves = notes_octaves[:,:,1] # the 1th feature is the octave # (4, 256)
      # logging.info(f'consider simplifying this tuple unpacking here.')
      # notes_x, octaves_x = notes_octaves[:,:]
      # logging.info(f'{notes.shape = }, {octaves.shape = }, {notes_x.shape = }, {octaves_x.shape = }')
      # set the features for each note in the chorale, all voices
      upsample = np.zeros(notes.shape, dtype = int)   
      envelope = np.zeros(notes.shape, dtype = int)
      velocity = np.zeros(notes.shape, dtype = int)  
      
      # move a set of features to the notes based on break points: ups, env, vel
      for voice in np.arange(notes.shape[0]):
            # for every voice in the array
            # logging.debug(f'first note in voice: {voice = } {notes[voice, 0] = }')
            ups_i = 0
            env_i = 0
            vel_i = 0   
            prev_note = notes[voice, 0]
            prev_ups = rng.choice(ups[ups_i], p = ups_p[ups_i])
            prev_env = rng.choice(env[env_i], p = env_p[env_i])
            prev_vel = rng.choice(vel[vel_i], p = vel_p[vel_i])
            for note in np.arange(notes.shape[1]):
                  # for every note in the voice
                  if notes[voice, note] != prev_note:
                        upsample[voice, note] = rng.choice(ups[ups_i], p = ups_p[ups_i])
                        envelope[voice, note] = rng.choice(env[env_i], p = env_p[env_i])
                        velocity[voice, note] = rng.choice(vel[vel_i], p = vel_p[vel_i])
                        prev_note = notes[voice, note]
                        prev_ups = upsample[voice, note]
                        prev_env = envelope[voice, note]
                        prev_vel = velocity[voice, note]
                  else:
                        upsample[voice, note] = prev_ups
                        envelope[voice, note] = prev_env
                        velocity[voice, note] = prev_vel

                  if note % break_point == 0 and note > 0:
                        ups_i = np.min((ups.shape[0] - 1, ups_i + 1))
                        env_i = np.min((env.shape[0] - 1, env_i + 1))
                        vel_i = np.min((vel.shape[0] - 1, vel_i + 1))
              
      return np.stack((notes, octaves, glides, upsample, envelope, velocity), axis = 0) 

def build_glides_report(chorale_in_cents_slides, glides,  stored_gliss): # chorale_in_cents_slides.shape = (4, 258, 2), glides.shape = (4, 258), stored_gliss.shape = (5, 9)
      print(f'glides report') 
      print(f'{chorale_in_cents_slides.shape = }, {glides.shape = }, {stored_gliss.shape = }')
      max_glide = 0
      min_glide = 0
      print(f'List of the slides generated')
      print(f'glide#\tdecimal\tcents\tratio')
      for gl in stored_gliss:
            # glide num is 1500 and up, glide value is the ratio of the glide
            print(f'{int(gl[0])}\t{round(gl[8],4)}\t{int(dmu.ratio_to_cents(gl[8]))}\t{stringify(gl[8])}')
      print(f' # \tinst\tstart\tgls    \tdec  \tslide\tend\tslide')
      print(f'chrd\tvoice\tcents\t #\tratio\tcents\tcents\tratio')
      total_slides = 0
      for inx, glide_chord in zip(count(0,1), glides.T):
            if glide_chord.any():
                  for inx2, glide in zip(count(0,1),glide_chord):
                        if glide != 0: 
                              gliss_index = np.where(stored_gliss == glide)[0]
                              # print(f'{gliss_index = }, {glide = }')
                              gliss_ratio = stored_gliss[gliss_index, 8][0]
                              # print(f'{gliss_factor = }')
                              gliss_cents = int(dmu.ratio_to_cents(gliss_ratio))
                              print(f'{inx}\t{inx2}\t{chorale_in_cents_slides[inx2,inx,0]}\t{glide}\t{round(gliss_ratio,4)}\t{gliss_cents}\t{gliss_cents + chorale_in_cents_slides[inx2,inx,0]}\t{stringify(gliss_ratio)}')
                              max_glide = np.max([max_glide, gliss_cents])
                              min_glide = np.min([min_glide, gliss_cents])
                              total_slides += 1
      logging.info(f'{total_slides = }, {max_glide = }, {min_glide = }') 

# This function converts a corpus into a numpy array of start, midi, duration, then into a chorale of 4-part notes
# this replaces the previous version that required a conversion to the mido library. This one only uses music21
def stream_to_midi_array(corpus, save_midi_file = False):
      """Converts a music21 chorpus to a NumPy array of MIDI information."""
      stream = m21.corpus.parse(corpus) # Create the strem from the corpus
      key = stream.analyze('key')
      root = key.tonic.midi % 12
      mode = key.mode
      my_part = stream.parts[0]
      ts_str = str(my_part[m21.meter.TimeSignature][0])
      time_sig = ts_str[ts_str.find(' '):-1]
      time_sig = time_sig[1:]

      logging.debug(f'{time_sig =}')
      notes = stream.flatten().notes # Extract the notes from the Stream
      midi_notes = []  # Create an empty list to store the MIDI note numbers
      for n in notes: # Loop through each note in the Stream
            midi_note = n.pitch.midi # Get the MIDI note number
            start_time = n.offset * 4 # get the note starting time
            duration = n.quarterLength * 4 # Get the duration (in quarter notes) of the note
            note_tuple = (start_time, midi_note, duration) # Create a tuple of the MIDI number, start time, duration
            midi_notes.append(note_tuple) # Add the current note information list    
      midi_array = np.array(midi_notes).astype(int) # Convert the list of MIDI notes to a NumPy array

      # now convert this midi_array of 3 features into a four part chorale with chords for each time step.
      prev_start = -1
      current_voice = 0
      chr_inx = np.zeros([4],dtype = int)
      trimmed_chorale = np.zeros([4,512],dtype = int) # we will trim this to the right shape at the end of the function
      for note_num, note in zip(count(0,1),midi_array): # for every row of note information in the array
            start, midi, dur = note # assign them to local variables
            current_voice = np.argmin(chr_inx) # put the next arriving note in the voice that has the fewest notes.
            if start > prev_start: # you have a note you need to save in a new row on trimmed_chorale
                  trimmed_chorale[current_voice,chr_inx[current_voice]:chr_inx[current_voice] + dur] = midi 
                  prev_start = start
                  chr_inx[current_voice] += dur
            elif start == prev_start:
                  trimmed_chorale[current_voice,chr_inx[current_voice]:chr_inx[current_voice] + dur] = midi 
                  chr_inx[current_voice] += dur
            if current_voice > 3: current_voice = 0
      if save_midi_file: 
            result = stream.write('midi', fp = corpus + '.mid')
            print(f'Wrote out a midi file named {result = }')
      # s.write('midi', fp='fileout.mid')
      # stream1.write("midi", "blah.mid")
      return trimmed_chorale[:,:np.max(chr_inx)], root, mode, time_sig, stream



# report the results in text form
def print_interval_cent_report(chorale_in_cents, chorale, top_notes, tonal_diamond, keys, ratio_factor, limit_denominator = 42, print_intervals = True, end_chord = 999):
    max_score_reported = 0
    max_score_chord_num = 0
    sum_scores = 0
    count_scores = 0
    current_score = np.zeros(chorale_in_cents.shape[1], dtype = int)
    print(f'report the chords used, with chord scores')
    if print_intervals: print(f'#\t\tnames of the notes\tcents of notes\t\tintervals between notes, the cents and ratios of the intervals\t\tchord score')
    else: print(f'#\tnames of the notes\tcents of notes\t\toctaves\t\tchord score')
    previous_chord = np.zeros((4,), dtype = int)
    previous_chord_12 = np.zeros((4,), dtype = int)  
#       +-- current chord number 
#       |          +-- cents of current chord
#       |          |           +-- octave of current chord
#       |          |           |       +-- original midi value
    for chord_num, chord_1200, octave, midi_12 in \
            zip(count(0,1), chorale_in_cents[:,:end_chord,0].T, chorale_in_cents[:,:end_chord,1].T, chorale.T):
        #                                                 |                                   |     +--midi value
        #                                                 |                                   +--octave
        #                                                 +--cent value
        
        # convert the cent value back into the original MIDI scale degree 0-12
        chord_12 = np.array([note % 12 for note in midi_12])
        if np.array_equal(chord_12, previous_chord_12):
      #   if np.array_equal(chord_1200, previous_chord):    
            pass
        else:
            current_score[chord_num] = score_chord_cents_v2(chord_1200, tonal_diamond) 
            if current_score[chord_num] > max_score_reported:
                  max_score_reported = current_score[chord_num]
                  max_score_chord_num = chord_num
            sum_scores += current_score[chord_num]
            count_scores += 1
            print(chord_num, end = '\t') # chord_12_rounded % 12, 
            print([keys[int(round(note, 0) % 12)] for note in chord_12], end = '\t') # print the note midi 
            # print the cent values in the array right aligned. 
            print(np.array2string(chord_1200, formatter={'int': lambda x: '%+4s' % x}),end='\t')
            # print each of the six intervals in a 4-note chord. Group consists of relative note #1, note #2, delta cents, delta ratio for each of the six intervals.
            if print_intervals:
                  print([(inx1, inx2, \
                  np.array2string(abs(chord_1200[inx1] - chord_1200[inx2]), formatter={'int': lambda x: '%+4s' % x}), \
                        dmu.cents_to_ratio(abs(chord_1200[inx1] - chord_1200[inx2]),limit_denominator = limit_denominator).center(5)) \
                        for inx1, inx2 in combinations(np.arange(4),2)], end = '\t\t')
            # show with the score of the chord
            print(f'{octave}',end='\t')
            print(f'{current_score[chord_num]}')   
            
        previous_chord_12 = np.copy(chord_12) # save the 12TET midi value 0-12
      #   previous_chord = np.copy(chord_1200) # save the cent value. no longer used. 12/21/24 
    
    if count_scores > 0: 
          print(f'{ratio_factor = }')
          print(f'Max score: {max_score_reported}, at chord # {max_score_chord_num}')  
          print(f'Total score: {sum_scores}, Average score: {round(sum_scores / count_scores,1)}, {count_scores = }') 
    print(f'{tonal_diamond.shape = }')
    logging.debug(f'Maximum score was: {max_score_reported}, @ chord # {max_score_chord_num}')  
    logging.debug(f'Total score was {sum_scores}, {count_scores = }') 
    if count_scores > 0: logging.debug(f'Average score was: {round(sum_scores / count_scores,1)}')
    print('top notes:')
    print(*[note for note in top_notes[0]], sep = '\t')
    print(*[keys[note] for note in top_notes[0]], sep = '\t')
    print(*[cent_value for cent_value in top_notes[1]], sep = '\t')
    value, counts = np.unique(chorale_in_cents[:,:,0].T, return_counts = True)
    print(f'Most common cent values, midi note, counts of this particular cent value, with the most common at the top:')
    count_and_values = np.array([(v, int(round(v / 100,0)), c) for v,c in zip(value[np.argsort(counts)[::-1]], counts[np.argsort(counts)[::-1]])])
    print(f'Top 15\ncents, midi#, counts:\n{count_and_values[:15,:]}')
    value = np.unique(chorale_in_cents[:,:,0].T)
    # print the top scoring chords.
    print(f'{current_score.shape = }')
    version = 'bwv261'
    np.save(version  + '_scores', current_score)
    return max_score_reported, sum_scores, count_scores, len(value), current_score, counts, value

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

def assign_chorale(version, save_midi_file = False):        #, quantization = 4):
# this is the new version that doesn't require mido, only music21. 
      chorale, root, mode, time_sig, s = stream_to_midi_array(version, save_midi_file = save_midi_file)
      scale = _get_scale(root, mode.lower())
      accidentals, flats = get_keysig(root, mode)
      keys = set_accidentals(flats)
      logging.info(f'{version = }, {chorale.shape = }, {root = }, {keys[root] = }, {mode = }, {time_sig = }')
      #     print(f'{top_notes_dictionary[version] = }')
      return chorale, root, mode, time_sig, s, keys
# this function is designed to load a chorale, convert it to cents by loading a numpy array of top_notes values, returning the chorale_in_cents and top_notes array.
# this cell also proves that we have previously saved valid top_notes numpy arrays for all these wedding chorales by Bach, that all the chorales have valid notes in midi format, and that they can be converted to cent values by assigning the available top noted in the loaded array. There are no midi notes in each chorale that don't have corresponding values in the top_notes array for that chorale
def load_chorale_in_cents(version, numpy_dir, save_midi_file=False, save_top_notes=True):
      
      chorale, root, mode, time_sig, s, keys = assign_chorale(version, save_midi_file = save_midi_file)
      logging.info(f'{version = }, {chorale.shape = }, {keys[root] = }, {mode = }')
      file_name = numpy_dir + "/" + version + 'top-notes.npy'
      logging.debug(f'In load_chorale_in_cents. About to load top_notes from {file_name = }')
      try:
            top_notes = np.load(file_name)
            logging.debug(f'Loading data from {file_name = }')
            logging.debug(f'loading data from {file_name}')
      except OSError:
            logging.debug(f'top_notes_dictionary file not there, Initializing the array to [[{root}],[{root * 100}]]')
            top_notes = np.array([[root],[root * 100]])
            logging.debug(f'Could not find {file_name = }. Initialized {top_notes = }')
      if top_notes.shape[1] < 12:
            number_of_notes = top_notes.shape[1]
            new_array = top_notes
            logging.debug(f'{new_array.shape = }, {new_array = }')
            for inx in np.arange(12):
                  if inx in top_notes[0]:
                        pass
                        # print(f'found a value for {inx = } in the dictionary')
                        # new_array[inx] = top_notes_dictionary[version][inx]
                  else:
                        logging.debug(f'could not find note {inx} in the dictionary')
                        number_of_notes += 1
                        new_array = np.column_stack((new_array, np.array([inx, inx * 100])))
                        logging.debug(f'{new_array.shape = }')
            top_notes = new_array
            if save_top_notes: np.save(file_name, new_array)
      logging.debug(f'In load_chorale_in_cents. {top_notes.shape = }')
      logging.debug(f'{[(keys[top_note[0]], top_note[1]) for top_note in top_notes.T]}')
      logging.debug(f'{chorale.T.shape = }')
      chorale_in_cents = np.array([[top_notes[1][np.where(top_notes[0] == note % 12)] for note in chord] for chord in chorale.T]).reshape(chorale.shape[1],4).T
      logging.debug(f'{chorale_in_cents.shape = }, ')
      return chorale_in_cents, top_notes, chorale, root, mode, keys

def select_ratios(interval, ratio_factor, tonal_diamond, limit_max=31):
      key = tuple(interval)
      global total_cache_count_sr, non_cached_count_sr, cache_sr
      if key in cache_sr:
            total_cache_count_sr += 1
            if (total_cache_count_sr + non_cached_count_sr) % 100_000 == 0: # just print every 100,000 time this is called 
                  logging.info(f'in select_ratios. cache rate: {round(total_cache_count_sr / (total_cache_count_sr + non_cached_count_sr) * 100, 1)}%, {total_cache_count_sr = }, {non_cached_count_sr = }, ') 
            return cache_sr[key]
      else:
            non_cached_count_sr += 1
    
      num_ratios = limit_max // 3
      dist_factor = 1 / ratio_factor
      delta = interval[0] - interval[1]
      # if the first interval is less than the second then it will return < 0 and make cent_moves = 1
      # conversely, if the first interval is more than the second then it will return a positive value, and return cent_moves = -1
      # this has been hard for me to comprehend. 
      cent_moves = 1 if delta < 0 else -1 
      delta = abs(delta)

      # find the closest ratio to this cent value
      initial_ratio_index = np.searchsorted(tonal_diamond[:,1], delta) 
      # build a list of alternatives
      indices_to_tonal_diamond = np.arange(initial_ratio_index - num_ratios, initial_ratio_index + num_ratios, 1) 
      # limit the list to those outside the range of the tonal_diamond. Some day I may make it wrap. 
      indices_to_tonal_diamond = np.array([inx for inx in indices_to_tonal_diamond if inx < tonal_diamond.shape[0] and inx >= 0])
      # build a list of intervals that would move away from the original MIDI value
      banned_intervals = np.array([int(round((interval[0] + (tonal_diamond[inx,1] * cent_moves)) / 100,0)) == int(round(interval[1] / 100,0)) for inx in indices_to_tonal_diamond])
      # keep only those elements that don't move off the original MIDI value
      indices_to_tonal_diamond = indices_to_tonal_diamond[banned_intervals]
      # sort the indices by weighted average of how close it is to the initial cent value, and the small number ratio value (num_den)
      sorted_indices = indices_to_tonal_diamond[np.argsort(abs(tonal_diamond[indices_to_tonal_diamond,1] - delta) * dist_factor + tonal_diamond[indices_to_tonal_diamond,2] * ratio_factor)]
      # cache the result for future use
      cache_sr[key] = sorted_indices, cent_moves
      return sorted_indices, cent_moves

def score_chord_cents_v2(chord_1200, tonal_diamond_values, tolerance = 1):
      key_np = np.concatenate([chord_1200, tonal_diamond_values.shape])
      key = tuple(key_np)
      logging.debug(f'in score_chord_cents_v2. {key_np = }, {key = }')
      global total_cache_count_sc, non_cached_count_sc, cache_sc
      if key in cache_sc:
            total_cache_count_sc += 1
            if (total_cache_count_sc + non_cached_count_sc) % 100_000 == 0:
                  logging.info(f'in score_chord_cents_v2, cache rate: {round(total_cache_count_sc / (total_cache_count_sc + non_cached_count_sc) * 100, 1)}%, {total_cache_count_sc = }, {non_cached_count_sc = }')
            return cache_sc[key]
      else:
            non_cached_count_sc += 1
      score = 0
      logging.debug(f'{tonal_diamond_values.shape = }')
      for inx, notes in zip(count(0,1), combinations(chord_1200, 2)): # compare every note in the chord to every other note in the chord two at a time, 6 compares for a 4 note chord
      # for notes in permutations(chord_1200,2): # just gives 2x the score from combinations. No new information., 
            distance = abs(notes[0] - notes[1])
            # need to search for this distance in the tonal_diamond_cents array
            logging.debug(f'{inx}: {notes = }, {distance = }')
            found = False
            index_to_limits = 0
            if distance > 0:
                  best_choice = 9_999
                  best_index = 0
                  # for gap in np.array([0, -1 * tolerance, tolerance]): # it checks the distance plus or minus tolerance
                  for gap in np.arange(-1 * tolerance, tolerance + 1, 1):
                        logging.debug(f'{inx}: checking near distances. {gap = }')
                        logging.debug(f'{inx}: {np.searchsorted(tonal_diamond_values[:,1], distance + gap) = }')
                        index_to_limits = np.min([np.searchsorted(tonal_diamond_values[:,1], distance + gap), tonal_diamond_values.shape[0] - 1])
                        logging.debug(f'{inx}: {index_to_limits = }, {distance + gap = }') # gap = 0, distance = 316, index = 56
                        if index_to_limits >= tonal_diamond_values.shape[0]:
                              logging.debug(f'{inx}: {index_to_limits = }, should not exceed {tonal_diamond_values.shape = }')
                        if tonal_diamond_values[index_to_limits, 1] == distance + gap: # example: 316 is in the table
                              found = True
                              interval_score = tonal_diamond_values[index_to_limits][2]
                              if interval_score < best_choice:
                                    best_choice = interval_score
                                    best_index = index_to_limits
                              logging.debug(f'{inx}: found a cent in the table. {limit_format(tonal_diamond_values[best_index])}')
                              # break
                  if not found:
                        score += 1000 # this is a stopgap remedy to prevent moving a note. 
                        logging.debug(f'{inx}: {notes} could not find the interval in the ratio table. {distance = }, closest distance found: {tonal_diamond_values[index_to_limits, 1]}')
                  # logging.debug(f'{tonal_diamond_values[index_to_limits,2] = }')
                  logging.debug(f'{notes[0]}, {notes[1]}, {distance = }, {tonal_diamond_values[best_index, 2]}')
                  score += tonal_diamond_values[best_index, 2] # 2 is num_den for this discovered interval
                  logging.debug(f'{inx}: {best_choice = } num_den: {tonal_diamond_values[best_index, 2]}, {score = }')
      logging.debug(f'in score_chord_cents_v2. {score = }') # 8/19/23 should I make this division? 8/27/23: no, it's not necessary.
      logging.debug(f'at end of score_chord_cents_v2. {key = }')
      cache_sc[key] = round(score,1)
      return round(score,1)

def find_intervals_v2(chord_in_cents, tonal_diamond, ratio_factor = 1.5, limit_max = 47):
      key = tuple(chord_in_cents) # turn it into a tuple, which is cachable, unlike a numpy array, which is not.
      global total_cache_count_fi, non_cached_count_fi, cache_fi
      if key in cache_fi:
            total_cache_count_fi += 1
            if (total_cache_count_fi + non_cached_count_fi) % 100 == 0:
                  logging.info(f'in find_intervals_v2, {total_cache_count_fi = }, {non_cached_count_fi = }, rate: {round(total_cache_count_fi / (total_cache_count_fi + non_cached_count_fi) * 100, 1)}%') 
            return cache_fi[key]
      else:
            non_cached_count_fi += 1
      interval_choice = 0

      logging.debug(f'Before tuning: {chord_in_cents = }, score: {score_chord_cents_v2(chord_in_cents, tonal_diamond)}')
      # for each of the 6 intervals in the chord
      
      for interval in combinations(chord_in_cents,2):
            interval_indices, cent_moves = select_ratios(interval, ratio_factor, tonal_diamond, limit_max = limit_max)
            logging.info(f'in find_intervals_v2. {interval_choice = }, select_ratios returned {interval_indices = }, {cent_moves = }')
            # logging.debug(f'chord cent values: {interval}, interval size: {(interval[1] - interval[0]) * cent_moves}, 1st 5 ratio choices: {[limit_format(tonal_diamond[inx]) for inx in interval_indices[:5]]}')
            # if the best ratio for this interval is the same as the current interval, don't change it
            # if it's different from the one that is there at the moment, consider changing it, unless it makes the chord score worse
            current_score = score_chord_cents_v2(chord_in_cents, tonal_diamond)
            if int(round(interval[0] + tonal_diamond[interval_indices[interval_choice],1] * cent_moves,0)) == interval[1]:
                  break
            else:
                  logging.debug(f'original_note: {interval[1]}, new cent: {int(round(interval[0] + tonal_diamond[interval_indices[interval_choice],1] * cent_moves,0))}')
                  # what would the score for this chord be if we don't make the change
                  prev_score = score_chord_cents_v2(chord_in_cents, tonal_diamond) 
                  original_note = interval[1]
                  new_note = int(round(interval[0] + tonal_diamond[interval_indices[interval_choice],1] * cent_moves,0))
                  # print(f'{new_note = } would replace {interval[1] = }')
                  new_chord = np.copy(chord_in_cents)
                  # change every occurence of original_note in the chord to new_note.
                  new_chord[new_chord == original_note] = new_note 
                  # what would be the chord score if we make the change
                  new_score = score_chord_cents_v2(new_chord, tonal_diamond) 
                  logging.debug(f'{prev_score = }, {new_score = }')
                  # change the chord to the new proposed value if it would improve the score
                  if new_score < prev_score:
                        chord_in_cents = np.copy(new_chord)
                        current_score = score_chord_cents_v2(chord_in_cents, tonal_diamond)
                        logging.debug(f'Change completed. {chord_in_cents = }, score: {current_score}')
                        logging.debug(f'After trying other intervals. {chord_in_cents = }, score: {current_score}')
      cache_fi[key] = chord_in_cents, current_score
      return chord_in_cents, current_score

def find_chord(chord_12, chord_in_cents, tonal_diamond, ratio_factor, chord_num, max_acceptable = 100,\
            interval_choices = 20, chunk_size = 1, use_perm_or_roll=True, max_1st_interval_choices = 5):
      # see if the chord is already in the cache, based on the original 12TET chord and the 1200 cent chord values
      key_np = np.concatenate([chord_12, chord_in_cents])
      key = tuple(key_np)
      global total_cache_count_fc, non_cached_count_fc, cache_fc
      if key in cache_fc:
            total_cache_count_fc += 1
            if (total_cache_count_fc + non_cached_count_fc) % 100 == 0:
                  logging.info(f'in find_chord, {total_cache_count_fc = }, {non_cached_count_fc = }, rate: {round(total_cache_count_fc / (total_cache_count_fc + non_cached_count_fc) * 100, 1)}%') 
            return cache_fc[key]
      else:
            non_cached_count_fc += 1
      
      best_score = 9999 # we should not need this. But it complains that best_score is needed for the line with: if current_score < best_score:
      best_result = np.copy(chord_in_cents) # assume it's the best so far
      if use_perm_or_roll: 
            list_of_intervals = np.array(list(permutations(chord_in_cents)))
      else: 
            list_of_intervals = [np.roll(chord_in_cents,roll_amt) for roll_amt in np.arange(4)]

      for current_chord_in_cents in list_of_intervals: 
            logging.debug(f'{current_chord_in_cents = }')
            result_in_cents, current_score = find_intervals_v2(current_chord_in_cents, tonal_diamond)
            logging.debug(f'Tuned chord: {result_in_cents}, {current_score = }')
            if current_score < best_score:
                  best_result = np.copy(result_in_cents)
                  best_score = current_score
      while best_score > max_acceptable:
            saved_best_score = best_score
            logging.debug(f'Sending this one to hard_problems. {current_score = }, {chord_in_cents}')

            best_result, best_score, iterations = hard_problems_v2(chord_in_cents, tonal_diamond, ratio_factor, chord_num, interval_choices = interval_choices, max_acceptable = max_acceptable, chunk_size = chunk_size, max_1st_interval_choices = max_1st_interval_choices)
            max_acceptable += chunk_size # keep increasing what is acceptable so we can end the madness

            logging.info(f'Back from hard_problems_v2. {chord_num = } {best_result}, {best_score = }')
            if best_score < saved_best_score: logging.info(f'{chord_num = } hard_problems_v2 improved the score from {saved_best_score = } to {best_score = },{iterations = }, {max_acceptable = }')
            else: logging.info(f'{chord_num = } hard_problems_v2 made no improvement to the score from {saved_best_score = }, {best_result = }')
      cache_fc[key] = best_score, best_result
      return best_score, best_result

# this is a function for those chords that are not amenable to normal tuning methods. Try it for the ones with scores over 100 and see what it can do for you. No guarantees. It randomly chooses one of the ratios for each interval, and tends to get pretty good results. Sometimes in the first 6 tries, which is amazing, but also indicative of a bug in the code. Probably a bug. 
def hard_problems_v2(chord_in_cents, tonal_diamond, ratio_factor, chord_num, interval_choices = 20, \
                  max_acceptable = 70, chunk_size = 5, limit_max= 47, max_1st_interval_choices = 5):
      # for each of the 6 intervals in the chord
      iterations = 0
      num_repeated_best_score = 0
      logging.debug(f'in hard_problems. {chord_in_cents = }, current score: {score_chord_cents_v2(chord_in_cents, tonal_diamond)}')
      for cycle_number in np.arange(interval_choices):
            logging.debug(f'{cycle_number = }, {chord_in_cents = }')
            combo_count = 0
            for inx in combinations(np.arange(4),2):
                  iterations += 1
                  combo_count += 1
                  interval = np.array([chord_in_cents[inx[0]], chord_in_cents[inx[1]]])
                  logging.debug(f'seeking a tuning for {interval[0]} to {interval[1]} delta: {np.abs(interval[0] - interval[1])}')
                  interval_indices, cent_moves = select_ratios(interval, ratio_factor, tonal_diamond, limit_max = limit_max)
                  logging.debug(f'{interval_indices = }, {cent_moves = }')
                  # intervals_chosen = np.min([cycle_number, interval_indices.shape[0]]) # make sure you don't try to index outside the bounds. This made no sense
                  intervals_chosen = interval_indices.shape[0]
                  logging.debug(f'{intervals_chosen = }, {interval_indices = }')
                  if intervals_chosen > 1: # there is more than one choice to choose from
                        if combo_count != 1: # less variability in intervals other than the first
                              select_from = np.min([6, intervals_chosen]) # 11/23/24 set the choices to 3 or less to reduce the variability of the intervals other than the first
                              probs = np.geomspace(1, 0.001, select_from) # geometricly less variability and only over half the choices asymptotic to zero
                              probs /= np.sum(probs) # make them sum to 1.0
                              intervals_chosen = np.random.choice(np.arange(select_from), p=probs)
                              logging.debug(f'used geospace {combo_count = }, {intervals_chosen = }, {interval_indices.shape = }, {select_from = }, {inx = }')
                        else: # get more variability in the array for the first combination
                              select_from = np.min([max_1st_interval_choices, intervals_chosen]) # 11/23/24 Choose the smaller of intervals_chosen or max_1st to limit choices for the 1st interval
                              probs = np.linspace(1, 0, select_from) 
                              probs /= np.sum(probs)
                              intervals_chosen = np.random.choice(select_from, p=probs)
                              logging.debug(f'used linspace {combo_count = }, {intervals_chosen = }, {interval_indices.shape = }, {inx = }')
                  else: intervals_chosen = 0 # if there is only one choice, make sure it's at index = 0
                  # intervals_chosen = np.min([intervals_chosen, interval_indices.shape[0] - 1])
                  logging.debug(f'{inx}: interval was: {interval}, interval size: {(interval[1] - interval[0]) * cent_moves}, {cycle_number = }, {limit_format(tonal_diamond[interval_indices[intervals_chosen]])}')
                  original_note = interval[1]
                  new_note = int(round(interval[0] + tonal_diamond[interval_indices[intervals_chosen],1] * cent_moves,0))
                  logging.debug(f'original_note: {original_note} propsed: {new_note}')
                  # what is the score for this chord. If you can't beat it, we won't make a change
                  prev_score = score_chord_cents_v2(chord_in_cents, tonal_diamond) 
                  if new_note != original_note:
                        logging.debug(f'propose replacing {original_note} with {new_note} ')
                        new_chord = np.copy(chord_in_cents) # a temp holding place
                        # change every occurence of original_note in the new_chord to new_note.
                        new_chord[new_chord == original_note] = new_note 
                        # what would be the chord score if we make the change
                        new_score = score_chord_cents_v2(new_chord, tonal_diamond) 
                        logging.debug(f'{prev_score = }, {new_score = }')
                        if new_score >= prev_score:
                              num_repeated_best_score += 1
                        # change the chord to the new proposed value if it would improve the score. What if making this change will result in a better score in the future?                        
                        elif new_score < prev_score:
                              chord_in_cents = np.copy(new_chord) # update the chord_in_cents
                              logging.debug(f'{chord_num = } Change completed. interval {inx}: {chord_in_cents}, {max_acceptable = }, {prev_score = }, {new_score = }, {max_1st_interval_choices = }')
                              prev_score = new_score # <-- just added this on 11/21/24
                              num_repeated_best_score = 0 # <-- 11/23/24 if you found a new best score, reset the counter
                        else: logging.debug(f'replacement would score same or worse. No replacement')
                  else: # new same as original
                        logging.debug(f'No replacement. {new_note} = {original_note}')
                  if prev_score < max_acceptable: # you've done your duty. 
                        logging.debug(f'Finished hard_problems_v2 early. score for the chord: {score_chord_cents_v2(chord_in_cents, tonal_diamond)}, {iterations = }, {cycle_number = }, {max_acceptable = } ')
                        return chord_in_cents, score_chord_cents_v2(chord_in_cents, tonal_diamond), iterations
                  if iterations % 10 == 0: 
                        prev_score = score_chord_cents_v2(chord_in_cents, tonal_diamond)
                        logging.debug(f'iters: {iterations} cycles: {cycle_number} current value of {chord_in_cents = }, {max_acceptable = }, combo: {inx}, interval: {chord_in_cents[[inx[0],inx[1]]]}, {prev_score = }')
                  if num_repeated_best_score > interval_choices: # 11/30/24 this used to be associated with max_acceptable. Changed to interval_choices
                        logging.debug(f'Increasing max_acceptable from {max_acceptable}, {num_repeated_best_score = }, {chunk_size = }')
                        max_acceptable += chunk_size # see if you can meet an easier target
                        num_repeated_best_score //= 2 # cut this in half, but don't reset to zero.
                        logging.debug(f'New values: {num_repeated_best_score = }, {max_acceptable = } ')
            # chord_in_cents = np.roll(chord_in_cents,1) # does this help?
            max_1st_interval_choices -= 1
            max_1st_interval_choices = np.max([1, max_1st_interval_choices]) # don't let max_1st_interval_choices go to zero.
      logging.debug(f'Finished hard_problems_v2 after all cycles. {max_acceptable = }, score for the chord: {score_chord_cents_v2(chord_in_cents, tonal_diamond)}, {iterations = }, {cycle_number = } ')
      return chord_in_cents, score_chord_cents_v2(chord_in_cents, tonal_diamond), iterations

# a set of helper functions used by brute force tuning.
# this was written with the assistance of mistral-nemo
# I use this to generate an array, which is sorted by the sum of the values in each row, so we get the lowest numbers first before moving to the higher numbers


# Define a function to calculate the sum and variance of an array - This is only used to sort the generated list 
# sorted_combinations = sorted(combinations_gen, key=calculate_score)


# print just the necessaries                  
def print_simple_report(best_results, best_scores, tonal_diamond, keys, print_intervals=True, print_to_output=True, worse_count=30):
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
                        print(f'{int(score_chord_cents_v2(chord, tonal_diamond))}')  
                  if print_intervals:
                        print(f'{inx}:\t{[(inx1, inx2, np.array2string(abs(chord[inx1] - chord[inx2]), formatter={'int': lambda x: '%+4s' % x}), \
                        dmu.cents_to_ratio(abs(chord[inx1] - chord[inx2]),limit_denominator = 42).center(5)) \
                        for inx1, inx2 in combinations(np.arange(4),2)]}', end = '\n')
                  chord_num += 1 # only count unique chords in the total and average values
                  prev_chord = chord.copy()
                  score_results.append((best_score, inx))
      # best_score = np.array([score_chord_cents_v2(chord,tonal_diamond) for chord in best_results])
      print(f'{best_results.T.shape = }, {best_scores.shape = }')
      # score_num = 15
      start_value = 0
      chord_numbers = np.arange(best_results.T.shape[1])
      sorted_indices = np.argsort(best_scores)[::-1][:worse_count]
      chorale_in_cents_sorted = best_results.T[:, sorted_indices]
      scores_sorted = best_scores[sorted_indices]
      chord_numbers = chord_numbers[sorted_indices]
      print(f'These are top {worse_count} scores sorted by scores, highest at the top')
      print(f'chord\tnote numbers\tnote names\t\tscores')
      for inx, chord_num, chord, score in zip(count(start_value,1), chord_numbers, chorale_in_cents_sorted.T, scores_sorted):
            if not np.array_equal(chord, prev_chord):
                  chord_12 = np.array([int(round(note / 100,0)) for note in chord])
                  print(f'{inx}: {np.array2string(chord_num, formatter={'int': lambda x: '%+3s' % x})}', end='\t')
                  print([int(round(note, 0) % 12) for note in chord_12], end = '\t') 
                  print([keys[int(round(note, 0) % 12)] for note in chord_12], end = '\t') 
                  print(np.array2string(score, formatter={'float': lambda x: '%003.1f' % x}))
            prev_chord = np.copy(chord)

      print(f'\ninclude_list = np.array([',end='')
      prev_chord = np.zeros(4)
      for chord_num, score, chord in zip(chord_numbers, scores_sorted, chorale_in_cents_sorted.T):
            if not np.array_equal(chord, prev_chord):
                  print(f'{chord_num}', end=',')
            prev_chord = chord.copy()
      print(f'])\nEnd of print_simple_report.')
      return score_results, total_score, chord_num, max_measured_score, max_measured_chord 
      


def query_cache_values():
      global total_cache_count_sr, non_cached_count_sr, cache_sr
      global total_cache_count_fi, non_cached_count_fi, cache_fi
      global total_cache_count_sc, non_cached_count_sc, cache_sc
      global total_cache_count_fc, non_cached_count_fc, cache_fc
      return cache_sr, total_cache_count_sr, non_cached_count_sr, cache_fi, total_cache_count_fi, non_cached_count_fi, cache_sc,total_cache_count_sc, non_cached_count_sc, cache_fc, total_cache_count_fc, non_cached_count_fc

def reset_cache_values():
      global total_cache_count_sr, non_cached_count_sr, cache_sr
      global total_cache_count_fi, non_cached_count_fi, cache_fi
      global total_cache_count_sc, non_cached_count_sc, cache_sc
      global total_cache_count_fc, non_cached_count_fc, cache_fc
      
      cache_sr = {} # cache for select_ratios
      total_cache_count_sr = 0
      non_cached_count_sr = 0
      cache_fi = {} # cache for find_intervals_v2
      total_cache_count_fi = 0
      non_cached_count_fi = 0
      cache_sc = {} # cache for score_chord_cents_v2
      total_cache_count_sc = 0
      non_cached_count_sc = 0
      cache_fc = {} # cache for find_chord, which calls hard_problems_v2
      total_cache_count_fc = 0
      non_cached_count_fc = 0