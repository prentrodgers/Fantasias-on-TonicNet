import sys  
sys.path.insert(0, '../Diamond_Music') # you must have already obtained the Diamond_Music repo from github and put it in the right dir.
import diamond_music_utils as dmu
import numpy as np
from fractions import Fraction
rng = np.random.default_rng()
from functools import cache
import os
import threading
import math
import multiprocessing as mp
import music21 as m21
import logging
from collections import defaultdict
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

# this is a dictionary of all the instruments that will be used in the piece. It keeps track of their names, what voice number in the csound input file to use for the instrument, time_tracker_number, which stores the total duration of all the notes added to the instrument so far, volume_factor, which increases the volume of all notes by a fixed amount, the minimum and maximum octaves to limit the octaves used. It has no relationship to the use of sections in the WreckingCrew.ipynb. 

# "time_tracker_number" value is reset at the end of the function to consecutive numbers 0-n
def init_voice_time():
      voice_time = { 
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
            "trmp4": {"full_name": "trumpet4", "start": 0, "csound_voice": 25,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 2, "max_oct": 6},
            "trmb1": {"full_name": "trombone1", "start": 0, "csound_voice": 26,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 1, "max_oct": 5},
            "trmb2": {"full_name": "trombone2", "start": 0, "csound_voice": 26,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 1, "max_oct": 5},
            "tuba1": {"full_name": "tuba1", "start": 0, "csound_voice": 27,"time_tracker_number": 0,  "volume_factor": 1, "min_oct": 1, "max_oct": 4},
            "tuba2": {"full_name": "tuba2", "start": 0, "csound_voice": 27,"time_tracker_number": 0,  "volume_factor": 1, "min_oct": 1, "max_oct": 4},
            
            "bfin3": {"full_name": "bass finger piano 3", "start": 0, "csound_voice": 24,"time_tracker_number": 0,  "volume_factor": 1, "min_oct": 1, "max_oct": 5},
            "bfin4": {"full_name": "bass finger piano 4", "start": 0, "csound_voice": 24,"time_tracker_number": 0,  "volume_factor": 1, "min_oct": 1, "max_oct": 5},
            "celp3": {"full_name": "cello pizzicato3", "start": 0, "csound_voice": 4,"time_tracker_number": 0,  "volume_factor": 1, "min_oct": 1, "max_oct": 5},
            "celp4": {"full_name": "cello pizzicato4", "start": 0, "csound_voice": 4,"time_tracker_number": 0,  "volume_factor": 1, "min_oct": 1, "max_oct": 4},
            "bgui3": {"full_name": "baritone guitar3", "start": 0, "csound_voice": 20,"time_tracker_number": 0,  "volume_factor": 1, "min_oct": 1, "max_oct": 6},
            "bgui2": {"full_name": "baritone guitar2", "start": 0, "csound_voice": 20,"time_tracker_number": 0,  "volume_factor": 1, "min_oct": 1, "max_oct": 6},
            "long2": {"full_name": "long string2", "start": 0, "csound_voice": 22,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 1, "max_oct": 7},
            "long3": {"full_name": "long string3", "start": 0, "csound_voice": 22,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 1, "max_oct": 7},
            
            "flut3": {"full_name": "flute3", "start": 0, "csound_voice": 14,"time_tracker_number": 0,  "volume_factor": 2, "min_oct": 3, "max_oct": 6},
            "mari2": {"full_name": "marimba2", "start": 0, "csound_voice": 5,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 4, "max_oct": 7},
            "oboe3": {"full_name": "oboe3", "start": 0, "csound_voice": 15,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 3, "max_oct": 6},
            "basn4": {"full_name": "bassoon4", "start": 0, "csound_voice": 12,"time_tracker_number": 0,  "volume_factor": 1, "min_oct": 1, "max_oct": 6},
            "trmp5": {"full_name": "trumpet5", "start": 0, "csound_voice": 25,"time_tracker_number": 0,  "volume_factor": 0, "min_oct": 2, "max_oct": 6},
            "frnh3": {"full_name": "french horn3", "start": 0, "csound_voice": 16,"time_tracker_number": 0,  "volume_factor": 1, "min_oct": 1, "max_oct": 5},
            }
      for inx, voice in zip(count(0,1), voice_time):
            # logging.info(voice)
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
                              # logging.info(f'{msg_num = }, {track_num = }: {end_of_track = }')
                  else: # not meta
                        if msg.type == 'note_on': pass
                        elif msg.type == 'note_off':
                              slots = msg.time // slots_per_quarter
                              logging.debug(f'note off: {voice = }, {msg.time = }, note info: {msg.note}, {msg.note // 12}, {slots = }, {chorale_num = }')
                              chorale[voice, chorale_num:chorale_num + slots] = msg.note
                              # logging.info(f'chorale[{voice}, {chorale_num}:{chorale_num + slots}], {chorale[voice, chorale_num:chorale_num + slots] = }')
                              chorale_num += slots
                        elif msg.type == 'pitchwheel': pass
                        elif msg.type == 'program_change': pass
                        else: logging.info(f'{msg_num = }, {voice = }: {msg = }')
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
      # logging.info(f'{len(s) = }')
      music = muspy.from_music21(s, resolution=24) # convert the music21 object to a muspy object
      # logging.info(f'{len(music) = }')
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
    # 12/10/23 changed logging.debug to logging.debug to surface the glides/slides

    for chord_num in np.arange(chorale_in_cents_slides.shape[1]): # some number of chords in every chorale.
        modified_chord = False
        chord_cents = chorale_in_cents_slides[:,chord_num,0] # this is the cent value
        octave = chorale_in_cents_slides[:,chord_num,1] # this is the octave value
        chord_12 = np.array([int(round(note / 100, 0) % 12) for note in chord_cents]) # original midi number
        note_names = np.array([keys[note] for note in chord_12])
        logging.debug(f'chord# {chord_num}, {chord_cents = }, {chord_12 = }, {note_names = }, {octave = }')
        for note_num, note_cents, note_12, prev_note_cents, prev_12 in zip(count(0), chord_cents, chord_12, prev_chord_cents, prev_chord_12):
            if note_12 == prev_12: # if the two notes have the same 12TET note value, then inspect their cent values for differences between adjacent time steps
                if note_cents > 1150: note_cents = note_cents - 1200
                if prev_note_cents > 1150: 
                     temp_prev_note_cents = prev_note_cents - 1200 # how does this affect downstream processing?
                else: temp_prev_note_cents = prev_note_cents
                delta_cents = note_cents - temp_prev_note_cents # calculate the cent value difference # 
            #     if abs(delta_cents) > 1: 
                logging.debug(f'checking slide size. {note_cents = }, {temp_prev_note_cents = }, {abs(delta_cents) = }')
                if 1 < abs(delta_cents) < max_cents_slide: # if it's more than 1 (should this be a larger slop value?) and less than max_cents_slide make the slide
                    modified_chord = True
                    logging.debug(f'starting the slide. voice_num = {note_num}, {note_cents = }, {prev_note_cents = }, {temp_prev_note_cents = }, {delta_cents = }')
                    max_delta_cents = np.max([max_delta_cents, delta_cents])
                    min_delta_cents = np.min([min_delta_cents, delta_cents])
                    logging.debug(f'{min_delta_cents = }, {max_delta_cents = }, {delta_cents = }')
                    logging.debug(f'same 12 TET note, {delta_cents = }, chord# {chord_num}, voice# {note_num}, {keys[prev_12]}, {temp_prev_note_cents = }, {note_cents = }')
                    
                    prev_chord_num = chord_num - 1 # set the lookback index to one prior to the current chord number 
                    while prev_note_cents == chorale_in_cents_slides[note_num, prev_chord_num,0] and prev_chord_num >= 0: # if the cent value is the same, keep going back
                        logging.debug(f'{prev_chord_num = }, chorale_in_cents_slides[{note_num}, {prev_chord_num}, 0]: {chorale_in_cents_slides[note_num,prev_chord_num, 0]}')
                        prev_chord_num -= 1
                    first_chord_num = prev_chord_num + 1 # store the first cent value equal to the one at the change
                    logging.debug(f'found first instance of {prev_note_cents = } at voice {note_num} in chord# {first_chord_num}')
                    next_chord_num = chord_num # start searching for all the time slots that have the second cent value 
                    # while note_cents == chorale_in_cents_slides[note_num, next_chord_num, 0] and next_chord_num < chorale_in_cents_slides.shape[1] - 1: 
                    while next_chord_num < chorale_in_cents_slides.shape[1] and note_cents == chorale_in_cents_slides[note_num, next_chord_num, 0]:
                        logging.debug(f'{next_chord_num = }, chorale_in_cents_slides[{note_num}, {next_chord_num}, 0]{chorale_in_cents_slides[note_num,next_chord_num, 0]}')
                        next_chord_num += 1
                    if next_chord_num == chorale_in_cents_slides.shape[1]: # if you are at the end of the array
                        next_chord_num += 1
                    last_chord_num = next_chord_num # store last one in the set equal to the one after the change
                    logging.debug(f'found last instance of {note_cents = } at voice# {note_num} in chord# {last_chord_num - 1}')
                    slide_array = chorale_in_cents_slides[note_num, first_chord_num:last_chord_num, 0] # a list of cents, some at the initial value, others at the target value
                    u, ind = np.unique(slide_array, return_index=True)
                    slide_unique_order_preserved = u[np.argsort(ind)]
                    logging.debug(f'need a slide from chord: {first_chord_num} to chord {last_chord_num} {slide_array = }, {slide_array.shape = }, {slide_unique_order_preserved = }')
                    ratio = round(np.power(2, delta_cents/1200), 6) # how large to make the slide, convert the cents to a decimal ratio. 6 decimal places is probably too many
                    logging.debug(f'{delta_cents = }, {ratio = }')
                    chorale_in_cents_slides[note_num, first_chord_num:last_chord_num, 0] = prev_note_cents # set the cents in all the identified time slots to the initial cent value 
                    logging.debug(f'about to fix the octaves across the slide. {chorale_in_cents_slides[note_num, first_chord_num:last_chord_num, 1] = }, {prev_note_cents = }')
                    if prev_note_cents > 1150: 
                        chorale_in_cents_slides[note_num, first_chord_num:last_chord_num, 1] = chorale_in_cents_slides[note_num, first_chord_num, 1]
                        logging.debug(f'after the fix octaves across the slide. {chorale_in_cents_slides[note_num, first_chord_num:last_chord_num, 1] = }')
                    logging.debug(f'chorale_in_cents_slides[{note_num}, {first_chord_num}:{last_chord_num}: {chorale_in_cents_slides[note_num, first_chord_num:last_chord_num, 0]}')
                    # smoothest array is this: f1504.0 0 256.0 -6 1 128 0.9860465 128 0.972093  
                    fn_array = np.array([t_num, 0, 256, -6, 1, 128, np.average((1, ratio)), 128, ratio]) # 'cubic64_64_128' segments of cubic polynomials,
                    logging.debug(f'{[round(item,3) for item in fn_array[[0,8]]] = }, {fn_array.shape = }')
                    # look in the table of gliss ftables for one that nearly exactly matches the one required here. Strip off the 0th element, that's the table number
                    found = False
                    if stored_gliss.shape[0] > 0:
                        for look_for_fn in stored_gliss:
                            # if this ftable array is in the stored_gliss array, then use it.
                            if np.allclose(fn_array[1:], look_for_fn[1:], rtol = 1e-4): # relative tolerance level is small: 0.0001
                                found = True
                                logging.debug(f'{found = }. Already stored this fn_array: {[round(item,3) for item in fn_array[[0,8]]] = } as ftable {look_for_fn[0] = }') 
                                logging.debug(f'assigning {look_for_fn[0]} ftable to glides[{note_num}, {first_chord_num}:{last_chord_num}]')
                                glides[note_num, first_chord_num:last_chord_num] = look_for_fn[0] # store the existing fn number in all the chords that need it
                    logging.debug(f'{found = }, {stored_gliss.shape = }')
                    if not found: # if you didn't find the array in the stored_gliss array, then store it there 
                        logging.debug(f'did not find the array in {stored_gliss.shape = }. store this array as glide {t_num} at glides[{note_num}, {first_chord_num}:{last_chord_num}]')
                        logging.debug(f'assigning {t_num} ftable to glides[{note_num}, {first_chord_num}:{last_chord_num}]')
                        glides[note_num, first_chord_num:last_chord_num] = t_num
                        stored_gliss = np.vstack((stored_gliss, fn_array))
                        logging.debug(f'In newly found, after vstack. {[round(item,3) for item in fn_array[[0,8]]] = }, {t_num = }, {stored_gliss.shape = }')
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
                  logging.debug(f'in mismatch_check in adaptive_tuing_util {chord_num= }, {final_12 = }, {original_12 = }')
                  if not np.array_equal(final_12, original_12):
                        logging.debug(f'mismatch between the original MIDI notes {chord_num = }, {original_12 = }, {final_12 =  }')
                        logging.info(f'mismatch between the original MIDI notes {chord_num = }, {original_12  = }, {final_12 =  }')
                        logging.info(f'Original scale degrees: {original_12 % 12 = }\nScale degrees derived from the cent values: {final_12 = }')
                        logging.info(f'{original_12 % 12 = }')
                        mismatch = True
            prev_chord = np.copy(chord_in_midi)
      return mismatch

def _find_limit(ratio_string, penalize_7_11=False, multiply=False):
      if len(ratio_string) == 1: # Fraction returns a '1' for the ratio 1/1. All other Fraction ops return a ratio
            den_str = ratio_string
            num_str = '1'
      else:
            num_str, den_str = ratio_string.split('/')
      
      num = int(num_str)
      den = int(den_str)
      
      if multiply:
            max_num_den = num * den
      else:
            max_num_den = num + den

      if penalize_7_11: # penalize these prime numbers greater than 7 and less than 31: 11, 13, 17, 19, 23, 29
            primes_to_penalize = {'11', '13', '17', '19', '23', '29'}
            if any(p in ratio_string for p in primes_to_penalize):
                  max_num_den *= 3
      return max_num_den  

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
      # Each array has 214 values, assuming limit_value = 31. 66 for limit_max=17
      tonal_diamond_values = np.array([(ratio, cents, num_dem) for ratio, cents, num_dem in zip(tonal_diamond_ratios, tonal_diamond_cents, tonal_diamond_num_den)])
      logging.debug(f'{[var.shape for var in [tonal_diamond_ratios, tonal_diamond_cents, tonal_diamond_num_den, tonal_diamond_values]]}') 
      # for limit_value = 31: this results in [(214,), (214,), (214, 3)]
      # from now on, the arrays are sorted, so you can use np.searchsorted to find where the desired value would go if it existed. 
      logging.info(f'{limit_value = }, {limit_denominator = }, {tonal_diamond_values.shape = }')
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

# generate a sequence of 0, -1, 1, -2, 2, -3, 3 up to the max_value
def sequence_generator(max_value):
      paired_values = max_value 
      yield 0
      for n in range(1, paired_values + 1):
            yield -n
            yield n

# The goal of this function is to find the optimal index into the tonal diamond based on these criteria:
# If you find an interval distance that matches a cent value in the tonal_diamond (ratio, cents, sum(num + den)) or 
# the one that is just below the value of the distance if the distance value were to be inserted. 
# Then, starting at that position search up and down alternatively through the tonal_diamond based on the value of tolerance
# for ratios whose cents value is closest to the distance value. The one that matches distance is considered qualified. 
# It stores the cost of the ratio (sum(num,den)) as min_score and continues to search within the tolerance looking
# for one that has a lower score. The one with the lowest score is returned as min_loc. It's the starting point for 
# the collection of intervals to consider for the target distance. 
# If none exactly match the distance, the ratio slightly smaller than distance is returned. 
def best_ratio_index(distance, tolerance, tonal_diamond):
      logging.debug(f'{distance = }, {tolerance = }, {tonal_diamond.shape = }')
      min_score = 9999
      min_loc = 9999
      distance = np.abs(distance)
      for gap in sequence_generator(tolerance):
            index_to_limits = np.min([np.searchsorted(tonal_diamond[:, 1], distance + gap), tonal_diamond.shape[0] - 1])
            logging.debug(f'in best_ratio_index. {index_to_limits = }, {distance + gap = }, {tonal_diamond[index_to_limits, 1] = }')
            if tonal_diamond[index_to_limits, 1] == distance + gap:  
                  if tonal_diamond[index_to_limits, 2] < min_score:
                        min_score = tonal_diamond[index_to_limits, 2]
                        min_loc = index_to_limits
      if min_loc == 9999: min_loc = index_to_limits # if the tolerance is not sufficient to find a ratio at all
      
      logging.debug(f'{min_loc = }, {min_score = }, {distance = }, {tolerance = }, {tonal_diamond.shape = }')
      return min_loc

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
# def score_chord_cents(chord_1200, tonal_diamond_values, tolerance = 1):
#       score = 0
#       logging.debug(f'in score_chord_cents')
#       for notes in combinations(chord_1200, 2): # compare every note in the chord to every other note in the chord two at a time, 6 compares for a 4 note chord
#       # for notes in permutations(chord_1200,2): # just gives 2x the score from combinations. No new information., 
#             distance = abs(notes[0] - notes[1])
#             # need to search for this distance in the tonal_diamond_cents array
#             logging.debug(f'{notes = }, {distance = }')
#             found = False
#             index_to_limits = 0
#             if distance > 0:
#                   for gap in np.array([0, -1 * tolerance, tolerance]): # it checks the distance plus or minus tolerance
#                         logging.debug(f'checking near distances. {gap = }')
#                         index_to_limits = np.searchsorted(tonal_diamond_values[:,1], distance + gap)
#                         logging.debug(f'{index_to_limits = }, {distance + gap = }') # gap = 0, distance = 316, index = 56
#                         if index_to_limits > tonal_diamond_values.shape[0]:
#                               logging.debug(f'{index_to_limits = }, should not exceed {tonal_diamond_values.shape = }')
#                         if tonal_diamond_values[index_to_limits, 1] == distance + gap: # example: 316 is in the table
#                               found = True
#                               logging.debug(f'found a cent in the table. {limit_format(tonal_diamond_values[index_to_limits])}')
#                               break
#                   if not found:
#                         score += 1000 # this is a stopgap remedy to prevent moving a note. 
#                         logging.debug(f'could not find the interval in the ratio table. {distance = }')
#                   # logging.debug(f'{tonal_diamond_values[index_to_limits,2] = }')
#                   logging.debug(f'{notes[0]}, {notes[1]}, {distance = }, {tonal_diamond_values[index_to_limits, 2]}')
#                   score +=  tonal_diamond_values[index_to_limits, 2] # 2 is max of num_den for this discovered interval
#       logging.debug(f'in score_chord_cents. {round(score,1) = }') # 8/19/23 should I make this division? 8/27/23: no, it's not necessary.
#       return round(score,1)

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

# This routine rearranges the notes in the chord so that they match the original midi note order. It can accept either pitch class or midi value.
def rearrange_notes(chord_in_cents, midi_notes):
      original_midi_12 = midi_notes % 12 # find the 0-11 value of the original midi chord
      final_12 = np.array([int(round(note / 100,0) % 12) for note in chord_in_cents]) # find the 12TET scale (0-11) equivalent of the cent values in chord_in_cents
      # find the permutation of the final_12 that is identical to the original midi chord
      best_voicing = np.array([np.array_equal(original_midi_12, voicing) for voicing in np.array(list(permutations(final_12)))])
      final_result = np.array(list(permutations(chord_in_cents)))[np.argmax(best_voicing)]
      final_12 = np.array([int(round(note / 100,0) % 12) for note in final_result])
      return final_result, final_12

def find_best_top_note(final_result, final_12, top_notes):
      # This function is used help transpose the chord based on the chord_in_cents and the top_notes.
      # It returns the gaps between the top_notes and the final result in one array, and the final_result to the top_notes in the second array.
      # for each of the cent values in the chord and each of the cent value in top_notes
      # In other words how far should you move the chord so that at least one of the notes in the final_result is on the top_note cent value.
      # I also need to check to see if we are dealing with two C♮ notes, one less than 50 cents and the other more that 1150 cents. 
      logging.debug(f'in find_best_top_note. {top_notes.shape = }') #  (2, 12)
      top_note_gap = np.zeros(12, dtype=int)
      final_result_gap = np.zeros(4, dtype=int)
      for inx1, (top_note_midi, top_cent) in zip(count(0,1), top_notes.T): # for each of the cent values in top_notes
            for inx2, cent_value, final_midi in zip(count(0,1), final_result, final_12): # step through all four cent values in final_result
                  if top_note_midi == final_midi:
                        delta = cent_value - top_cent
                        logging.debug(f'{delta = }, {cent_value = }, {top_cent = }')
                        if abs(delta) > 1150:
                              delta = 1200 - delta
                              logging.debug(f'after swapping {top_cent} for {cent_value} new value for {delta = }')
                        top_note_gap[inx1] = delta # the gap for the top_note 
                        final_result_gap[inx2] = delta # the gap for the final_result
      logging.debug(f'{top_note_gap = }, {final_result_gap = }')
      return top_note_gap, final_result_gap
                        
def transpose_top_notes(final_result, top_notes, chord_number, midi_notes):
      # This function is presented with a tuned chord, and an array of top_notes with (12TET value, cent value)
      # First it rearranges the notes so that are back in the right order based on how they were written.
      # This function tranposes the chord so that the cent values will have the same cent value as one of the top_notes cent values. 
      # It starts with the highest priority top_notes and moves down to the least important note in the chord.
      # It finds notes in the chord that are also in the top_notes. The first one found becomes the target for the transposition.
      # If it would change the midi value of any note, we proceed to a lower priority note in the top_notes. 
      # It also now (8/26/25) checks if the transposition would create a large cent gap between a note and the same midi value in the prior note.
      # For example, if C♮ midi value in the previous chord has a cent value of 16, and the C♮ in the current chord has a cent value of 1168,
      # that is a gap of 48 cents, which sounds terrible. 
      # If we can catch it early, there is still a chance to find a tuning that doesn't have this problem
      keys = np.array(['C♮', 'C♯', 'D♮', 'D♯', 'E♮', 'F♮', 'F♯', 'G♮', 'G♯', 'A♮', 'A♯', 'B♮'])
      logging.debug(f'in transpose_top_notes: begin: {midi_notes % 12 = }, {chord_number = }, {final_result = }')
      final_result, final_12 = rearrange_notes(final_result, midi_notes) 
      logging.info(f'in transpose_top_notes: after rearranging notes: {final_result = }, {final_12 = }')
      # generate a list of the gaps for each of the top notes for this particular chord
      top_note_gaps, final_result_gaps = find_best_top_note(final_result, final_12, top_notes)
      logging.info(f'in transpose_top_notes: {top_note_gaps = }, {final_result_gaps = }, {chord_number = }')
      gap_too_big = True
      # Go through these in the order of the top_note_gap array. Highest priority cent values are first in the top_notes array.
      
      for inx, top_note_gap in zip(count(0,1), top_note_gaps): 
            logging.info(f'in transpose_top_notes: looping through the top_note_gaps: {inx}: {top_note_gap = }, {top_notes.shape = }')
            top_note_midi = top_notes[0][inx] # pull the midi value from the top_notes # this fails if we go too far into top_notes array. 
            top_note_cent = top_notes[1][inx] # the ideal cent value from top_notes
            for inx2, gap in zip(count(0,1), final_result_gaps): # step through the gaps between the final_result cent values and those required by top_cent
                  if final_12[inx2] == top_note_midi:
                        logging.info(f'in transpose_top_notes: current and ideal values for --> {final_12[inx2] = }, {final_result[inx2] = }, {top_note_midi = }, {top_note_cent = }')
                        logging.info(f'in transpose_top_notes: These two should match --> {top_note_gap = }, {gap = }')
                        proposed_final_cent = (final_result - gap) % 1200 # see if this gap value will change the midi notes in any way
                        proposed_final_12 = np.array([int(round(note / 100, 0)) % 12 for note in proposed_final_cent])
                        logging.info(f'in transpose_top_notes: {proposed_final_cent = }, {proposed_final_12 = }')
                        if np.array_equal(proposed_final_12, final_12 % 12): # if the proposed midi values are all the same as the original values
                              gap_too_big = False
                              logging.info(f'in transpose_top_notes: made a transposition to the chord. {gap = } {proposed_final_cent = } ')
                              logging.info(f'in transpose_top_notes: end: {gap_too_big = }, {chord_number = }')
                        else:
                              gap_too_big = True
                        # you now have one valid proposed_final_cent chord. But it might not be the best one. A lower priority one may be better for some notes. 
      
      logging.debug(f'in transpose_top_notes: end: {proposed_final_cent, gap_too_big }')
      return final_result, gap, gap_too_big

# these are helper functions for transpose_top_notes_v2
# originally written by Edge Copilot, modified by me
def cent_distance_mod_1200(a, b):
    """
    Minimal absolute distance in cents between two pitches a and b,
    measured on a 1200-cent circle (one octave).
    """
    diff = abs(a - b) % 1200
    return min(diff, 1200 - diff)

def signed_delta_mod_1200(current, target):
    """
    Minimal signed shift (in cents) to move `current` to `target` on the 1200-cent circle.
    Range: (-600, 600].LowNumberRatioIntervals
    """
    d = (target - current) % 1200
    if d > 600:
        d -= 1200
    return d

def wrap1200(x):
    return np.mod(x, 1200.0)

def wrap600(x):
    w = np.mod(x, 1200.0)
    return w - 1200.0 if w >= 600.0 else w

def wrap6(x):
    w = np.mod(x, 12)
    return w - 12 if w >= 6 else w

def wrap12(x):
    return np.mod(x, 12)

def pitch_class_from_cents(cents, eps=1e-6):
    """Accepts scalar or array, returns pitch class(es) 0–11."""
    cents = np.asarray(cents, dtype=float)
    pcs = np.round((cents + eps) / 100.0).astype(int) % 12
    return pcs

def cent_value_interval(interval, max_value=1200):
      delta = int(wrap600(interval[0] - interval[1])) # wrap the difference, not the difference between wrapped values
      moves = 1 if delta < 0 else -1
      delta = np.abs(delta)
      target = (interval[0] + (delta * moves)) % max_value
      return delta, moves, target

def pitch_class_interval(interval, max_value=12):
      delta = wrap6(interval[1] - interval[0])  # wrap the difference, not the difference between wrapped values
      moves = 1 if delta >= 0 else -1
      delta = abs(delta)
      target = (interval[0] + moves * delta) % max_value
      return delta, moves, target

def cent_interval_to_pitch_class(c1, c2):
    """Pitch class difference between two cents values."""
    delta, moves, _ = cent_value_interval(np.array([c1, c2]))
    return pitch_class_from_cents(delta * moves)

import numpy as np

def resolve_cent_conflicts_with_pcfunc(cent_values, pitch_class_from_cents):
    """
    Resolve conflicts where multiple cent values map to the same pitch class.
    Keeps the cent value closest to a 100-cent boundary.
    
    Parameters
    ----------
    cent_values : np.ndarray
        Array of cent values (0–1200).
    pitch_class_from_cents : callable
        Function that maps cent values -> pitch classes.
    
    Returns
    -------
    np.ndarray
        Adjusted cent values with conflicts resolved.
    """
    adjusted = cent_values.copy()
    pitch_classes = pitch_class_from_cents(adjusted)
    unique_classes = np.unique(pitch_classes)
    
    for pc in unique_classes:
        idxs = np.where(pitch_classes == pc)[0]
        if len(idxs) > 1:
            # compute distance to nearest 100-cent boundary
            distances = np.abs(adjusted[idxs] - np.round(adjusted[idxs] / 100) * 100)
            # choose the index with the smallest distance
            keep_idx = idxs[np.argmin(distances)]
            keep_value = adjusted[keep_idx]
            # set all others to the chosen value
            adjusted[idxs] = keep_value
    
    return adjusted

def transpose_top_notes_v2(chord, midi_notes, top_notes, prev_chord_cents=None, next_chord_cents=None, max_gap=40):
    """
    Compute and apply a uniform transposition (in cents) so that at least one voice
    aligns to a prioritized list of target cent values (top_notes), WITHOUT changing
    any voice's MIDI pitch-class. Also enforces prev/next chord gap limits using
    minimal wrapped distances (fixes the 1168¢ vs 16¢ = 48¢ issue).

    Args:
        chord_cents: array-like of cents for the current chord (length V).
        midi_notes: array-like of MIDI notes (0–127) for the same voices (length V).
        top_notes: np.array shape (2, N). Row 0 is MIDI pitch-class (0–11),
                   row 1 is target cents for that class. Column order = priority.
        prev_chord_cents, next_chord_cents: optional arrays of cents (length varies).
        max_gap: maximum allowed wrapped distance (in cents) to matching pitch-classes
                 in prev/next chords.

    Returns:
        transposed_cents, chosen_shift, chosen_target
            - transposed_cents: list of cents after applying the chosen shift
            - chosen_shift: the uniform shift in cents applied (signed, (-600, 600])
            - chosen_target: tuple (target_pc, target_cent) that determined the shift

        Returns (None, None, None) if no valid transposition exists
    """
#     chord = np.asarray(chord_cents, dtype=float) % 1200
#     midi_notes = np.asarray(midi_notes, dtype=int)
    gmin = 0
    orig_pc = midi_notes % 12  # use the given MIDI as ground truth for voice classes
    orig_pc = np.array([int(round(note / 100,0)) for note in chord])
    # Prepare prev/next data (if provided)
    prev_arr = None
    prev_pc = None
    if prev_chord_cents is not None:
        prev_arr = np.asarray(prev_chord_cents, dtype=int) % 1200
        prev_pc = pitch_class_from_cents(prev_arr)
    logging.debug(f'{prev_chord_cents = }, {prev_pc = }')
    logging.debug(f'{chord, orig_pc = }')
    next_arr = None
    next_pc = None
    if next_chord_cents is not None:
        next_arr = np.asarray(next_chord_cents, dtype=int) % 1200
        next_pc = pitch_class_from_cents(next_arr)

    # Build candidate uniform shifts from top_notes priorities:
    # For each target (pc, cent), for every matching voice with that pc,
    # propose the minimal signed shift to align that voice’s cent to the target cent.
#     top_notes = np.asarray(top_notes, dtype=float)
    target_pcs = top_notes[0, :].astype(int)
    target_cents = top_notes[1, :].astype(int)
#     logging.debug(f'{target_pcs = }, {target_cents = }')
    candidate_shifts = []
    candidate_targets = []  # (pc, target_cent)

    for k in range(top_notes.shape[1]):
        t_pc = int(target_pcs[k]) % 12
        t_cent = target_cents[k] % 1200
        matches = np.where(orig_pc == t_pc)[0]
      #   logging.debug(f'{matches = }, {t_pc = }, {t_cent = }, {orig_pc = }')
        if matches.size == 0:
            continue
        for v in matches:
            s = signed_delta_mod_1200(chord[v], t_cent)  # shift to move chord[v] to t_cent
            candidate_shifts.append(s)
            candidate_targets.append((t_pc, t_cent))
    logging.debug(f'{candidate_shifts = }, {candidate_targets = }')
    if not candidate_shifts:
        # best.tolist(), float(best_shift), (int(best_target[0]), float(best_target[1])), True  
        logging.info(f'Could not find candidate_shifts for this set of cents. {chord, midi_notes = }')
        return None, None, (None, None), False, gmin

    # Deduplicate near-identical shifts to keep evaluation small
    uniq = {}
    for s, tgt in zip(candidate_shifts, candidate_targets):
        key = round(float(s), 6)
        if key not in uniq:
            uniq[key] = (s, tgt)
    candidate_shifts = [v[0] for v in uniq.values()]
    candidate_targets = [v[1] for v in uniq.values()]
    logging.debug(f'after eliminating duplicates: {candidate_shifts = }, {candidate_targets = }')
    best = None
    best_score = np.inf
    best_shift = None
    best_target = None

    # Scoring weights
    w_shift = 1.0  # prefer smaller absolute shifts
    w_prev = 1.0   # prefer small prev gaps
    w_next = 1.0   # prefer small next gaps # I didn't ask for this, but maybe it's a good idea. 

    for s, tgt in zip(candidate_shifts, candidate_targets):
        proposed = (chord + s) % 1200
        proposed_pc = pitch_class_from_cents(proposed)
        logging.debug(f'first proposed after shift: {proposed = }, midi of proposed {proposed_pc = }, {np.array_equal(proposed_pc, orig_pc) = }')
        # Do not change any voice's MIDI pitch-class
        if not np.array_equal(proposed_pc, orig_pc):
            continue

        # Prev/next constraints using wrapped distances per matching pitch-class
        ok = True
        prev_cost_sum = 0.0
        next_cost_sum = 0.0
        if prev_arr is not None:
            for v in range(len(chord)):
                pm = np.where(prev_pc == orig_pc[v])[0]
                if pm.size:
                    gaps = [cent_distance_mod_1200(proposed[v], prev_arr[j]) for j in pm]
                    gmin = min(gaps)
                    if gmin > max_gap:
                        ok = False
                        break
                    prev_cost_sum += gmin
            logging.debug(f'checking if prev is different from current. {gmin = }')
        if not ok:
            continue

        if next_arr is not None:
            for v in range(len(chord)):
                nm = np.where(next_pc == orig_pc[v])[0]
                if nm.size:
                    gaps = [cent_distance_mod_1200(proposed[v], next_arr[j]) for j in nm]
                    gmin = min(gaps)
                    if gmin > max_gap:
                        ok = False
                        break
                    next_cost_sum += gmin
        if not ok:
            continue
        # I can't make sense of this section. Do I need it?
        # Score: smaller absolute shift + smoother prev/next
      #   shift_cost = abs(s)  # since s is already minimal signed, this is the actual motion per voice
      #   score = w_shift * shift_cost + w_prev * prev_cost_sum + w_next * next_cost_sum
      #   logging.info(f'{shift_cost = }, {score = }')

      #   # Tie-break: prefer smaller max(prev_cost_sum, next_cost_sum), then smaller sum(proposed)
      #   if score < best_score - 1e-9:
      #       best, best_score, best_shift, best_target = proposed, score, s, tgt
      #       logging.debug(f'{best, best_score, best_shift, best_target = }')
      #   elif abs(score - best_score) <= 1e-9 and best is not None:
      #       curr_tight = max(prev_cost_sum, next_cost_sum)
      #       logging.debug(f'{curr_tight = }')
      #       best_tight = 0.0
      #       # recompute best's prev/next tightness for tie-break
      #       if prev_arr is not None:
      #           for v in range(len(chord)):
      #               pm = np.where(prev_pc == orig_pc[v])[0]
      #               if pm.size:
      #                   gmin = min(cent_distance_mod_1200(best[v], prev_arr[j]) for j in pm)
      #                   best_tight = max(best_tight, gmin)
      #       logging.debug(f'after checking for previous chord gaps. {pm = }, {gmin = }, {best_tight = }')
      #       if next_arr is not None:
      #           for v in range(len(chord)):
      #               nm = np.where(next_pc == orig_pc[v])[0]
      #               if nm.size:
      #                   gmin = min(cent_distance_mod_1200(best[v], next_arr[j]) for j in nm)
      #                   best_tight = max(best_tight, gmin)

      #       if curr_tight < best_tight - 1e-9:
      #           best, best_shift, best_target = proposed, s, tgt
      #       elif abs(curr_tight - best_tight) <= 1e-9 and np.sum(proposed) < np.sum(best) - 1e-9:
      #           best, best_shift, best_target = proposed, s, tgt
      #       logging.debug(f'{best, best_shift, best_target = }')
    if best is None:
        # best.tolist(), float(best_shift), (int(best_target[0]), float(best_target[1])), True      
        logging.debug(f'best is None. {candidate_shifts, candidate_targets = }')
        return None, None, (None, None), False, gmin

    return best.tolist(), best_shift, (best_target[0], best_target[1]), True, gmin

# handle the case where cent values near 1200 screw up the sorting algorithm, assuming they are far from 0, when in fact they round to 1200, which mod 12 is 0. 
def negate_high_cents(cent_values):
    return np.array([note - 1200 if note > 1150 else cent_values[inx] for inx, note in enumerate(cent_values)])

def format_chord(chord_in_cents, num_spaces):
    # Format each value in chord_in_cents to 4-character width
      cents_str = 'none'
      if chord_in_cents.dtype == float:
            chord_in_cents = np.round(chord_in_cents,0).astype(int)
      if num_spaces == 4:
            cents_str = ' '.join(f'{val:4d}' for val in chord_in_cents)
      elif num_spaces == 2:
            cents_str = ' '.join(f'{val:2d}' for val in chord_in_cents)
      return cents_str

def perturb(four_note_chord, spread=7):
      # this function assumes the arrival of a 4-note chord that is tuned to the 12 TET cent values, 100 cents per semi-tone. The adjustment is trimmed to no more than +- 49, 
      # most of the perturbations are near zero with scale=6, but can be close to 49 with scale=15
      # It compresses the chord to the unique values before the perturbations, then decompresses it after, so we don't end up with different cebt values for the same midi value.
      # start by compressing the chord to the unique values, but preserving the index and inverse needed to restore it's order and quantity
      compressed_chord, indices, inverse = np.unique(four_note_chord, axis=0, return_index=True, return_inverse=True)
      order = np.argsort(indices)
      compressed_chord = compressed_chord[order]
      
      remap = np.zeros_like(order)
      remap[order] = np.arange(len(order))
      inverse = remap[inverse]
      
      # do the perturbation
      if spread:
            temp_result = np.array([int(round(np.clip(rng.normal(loc=0, scale=spread), a_min = -49, a_max = 49) + note, 0)) for note in compressed_chord]) 
      else:
            temp_result = compressed_chord
      
      # restore the chord to it's original arrangement. For now we will just send this compressed chord through the tune_chord_sim_anneal
      # temp_result = temp_result[inverse] # restore this if you get in trouble later. 
      return np.array(temp_result % 1200), inverse

def compress_pitch_class(four_note_chord):
      compressed_chord, indices, inverse = np.unique(four_note_chord, axis=0, return_index=True, return_inverse=True)
      order = np.argsort(indices)
      compressed_chord = compressed_chord[order]
      
      remap = np.zeros_like(order)
      remap[order] = np.arange(len(order))
      inverse = remap[inverse]
      return compressed_chord, inverse

# def transpose_top_notes_v4(current_chord, original_12, top_notes, prev_chord,\
#             chord_num, max_gap=40):
      
#       prev_chord_size = prev_chord.shape[0]
#       current_chord_12 = original_12.copy() % 12
#       logging.debug(f'{current_chord_12 = }, {original_12 % 12 = }, {prev_chord = }')
            
#       if chord_num == 0 and np.array_equal(prev_chord, np.zeros(prev_chord_size, dtype=int)):
#             prev_zero = True
#             prev_chord_12 = np.zeros(prev_chord_size, dtype=int)   
#       else: 
#             prev_zero = False
#             prev_chord = negate_high_cents(prev_chord) # turn cent values > 1150 into negative cent_value - 1200. Simplifies gap calc.
#             prev_chord_12 = pitch_class_from_cents(prev_chord)
#       logging.info(f'{chord_num = }, ')
#       current_chord_12 = current_chord_12[np.argsort(current_chord_12)] # sort chord by value
#       current_chord = negate_high_cents(current_chord) # convert cent values > 1150 to negative cent_values - 1200
#       current_chord = current_chord[np.argsort(current_chord)] # sort chord by value
#       logging.debug(f'{current_chord_12 = }, {current_chord = }')
#       midi_in_top_notes = np.array([i in top_notes[0] for i in current_chord_12])
#       logging.debug(f'{midi_in_top_notes.shape = }, {current_chord_12 = }')
#       logging.debug(f'{current_chord[midi_in_top_notes] = }')
#       logging.debug(f'{current_chord_12[midi_in_top_notes] * 100 = }')
#       # print(f'gap between cent_values and top_notes')
#       gap_cents_top_notes = current_chord_12[midi_in_top_notes] * 100 - current_chord[midi_in_top_notes]
#       logging.debug(f'{gap_cents_top_notes = }')
#       # Find the highest priority top_notes value to transpose that doesn't change the midi values
#       changed_midi_value = True
#       proposed_cent_values = current_chord.copy()
#       for top_note_gap in gap_cents_top_notes: # step through the top_notes in order of priority
#             proposed_cent_values = current_chord + top_note_gap 
#             logging.debug(f'Trying a transposition by {top_note_gap = }, {format_chord(proposed_cent_values,4)}')
#             proposed_cent_values_12 = np.array([int(round(note / 100,0)) for note in proposed_cent_values])
#             logging.debug(f'{proposed_cent_values_12 = }, {current_chord_12 = }')
#             if np.array_equal(proposed_cent_values_12, current_chord_12):
#                   logging.info(f'Valid transposition by {top_note_gap = }, {format_chord(proposed_cent_values,4)}, {format_chord(np.array([int(round(note / 100,0)) for note in proposed_cent_values]),2)}')
#                   changed_midi_value = False
#                   break
#             else:
#                   logging.debug(f'Failed transposition by {top_note_gap = } trying another')
#       if changed_midi_value:
#             logging.debug(f'Failed to transpose without changing the midi values. returning original cent values. {format_chord(current_chord,4)}')
#             return current_chord % 1200, 0, 0, False
#       else: logging.info(f'Found a top_notes value. {top_note_gap = } Now check movements of cents with the same pitch class.')
#       # determine if the gap between this chord and the previous chord will be greater than max_gap. 
#       logging.debug(f'Now determine if the gap between notes in this chord and notes in the previous chord will be greater than max_gap.')
#       # compress the array so you have only the unique elements. 
#       logging.debug(f'{prev_chord_12 = }, {prev_chord = }')
#       if not prev_zero:
#             unique_prev_chord_12 = np.unique(prev_chord_12)
#             unique_prev_chord = np.unique(prev_chord)
#             if unique_prev_chord_12.shape[0] != unique_prev_chord.shape[0]:
#                   logging.debug(f'An anomaly with the shape of prev_chord: {chord_num = }, {unique_prev_chord_12 = }, {unique_prev_chord = }')
#                   logging.debug(f'They must have the same shape. Tuning cannot be completed. ')
#                   return proposed_cent_values % 1200, top_note_gap, 0, False
#             unique_current_chord_12 = np.unique(current_chord_12)
#             unique_current_chord = np.unique(current_chord)
#             if unique_current_chord_12.shape[0] != unique_current_chord.shape[0]:
#                   logging.info(f'An anomaly with the shape of current_chord: {chord_num = }, {unique_current_chord_12 = }, {unique_current_chord = }')
#                   logging.info(f'They must have the same shape. Tuning cannot be completed. ')
#                   return proposed_cent_values % 1200, top_note_gap, 0, False
#             logging.debug(f'{prev_chord_12 = }, {unique_prev_chord_12 = }')
#             logging.debug(f'{current_chord_12 = }, {unique_current_chord_12 = }')
#             proposed_cent_values_in_prev_chord_12 = np.nonzero(np.isin(unique_current_chord_12, unique_prev_chord_12))[0]
#             prev_chord_in_proposed_cent_values_12 = np.nonzero(np.isin(unique_prev_chord_12, unique_current_chord_12))[0]

#             logging.debug(f'{unique_prev_chord_12[prev_chord_in_proposed_cent_values_12] = }')
#             logging.debug(f'{unique_current_chord_12[proposed_cent_values_in_prev_chord_12] = }')

#             previous_order_12 = np.argsort(unique_prev_chord_12[prev_chord_in_proposed_cent_values_12])
#             proposed_order_12 = np.argsort(unique_current_chord_12[proposed_cent_values_in_prev_chord_12])

#             logging.debug(f'{previous_order_12 = }')
#             logging.debug(f'{unique_current_chord_12[proposed_cent_values_in_prev_chord_12][proposed_order_12] = }')
#             logging.debug(f'{unique_prev_chord_12[prev_chord_in_proposed_cent_values_12][previous_order_12] = }')
#             logging.debug(f'{proposed_order_12 = }') 
#             logging.debug(f'{unique_current_chord[proposed_cent_values_in_prev_chord_12][proposed_order_12] = }')
#             logging.debug(f'{unique_prev_chord[prev_chord_in_proposed_cent_values_12][previous_order_12] = }')
            
#             deltas = unique_current_chord[proposed_cent_values_in_prev_chord_12][proposed_order_12] - unique_prev_chord[prev_chord_in_proposed_cent_values_12][previous_order_12]
#             logging.debug(f'{deltas = }')
#             if deltas.shape[0] > 0:
#                   max_deltas = np.max(np.abs(deltas))
#                   logging.info(f'{deltas = }, {np.abs(deltas) = }, {np.max(np.abs(deltas)) = }')
#             else:
#                   max_deltas = 0
#             if max_deltas > max_gap:
#                   logging.info(f'transposition failed. ')
#                   success = False
#             else:
#                   logging.info(f'transposition succeeded. ')
#                   success = True
#             # return the proposed values because they are accurate.
#       else:
#             logging.info(f'Previous chord is all zeros. No gap checking required. transposition succeeded. ')
#             max_deltas = 0
#             success = True

#       return proposed_cent_values % 1200, top_note_gap, max_deltas, success

# finds all the potential transpositions based on top_notes that can be applied to cent_values_current that won't change the pitch class of the chord
def find_optimum_top_notes(gap_cents_top_notes, cent_value_current, pitch_class_current):
      cent_value_valid_gaps = np.full((4,), 999) # potential gaps that can be applied to cent_value_current without changing the pitch class
      for inx, top_note_gap in zip(count(0,1), gap_cents_top_notes): # step through the top_notes in order of priority
            # check to see if applying this gap would change the pitch class 
            # Shouldn't we include the direction cent_moves here?
            cent_value_proposed = (cent_value_current + top_note_gap) % 1200 # 10/24/25 changed from - to +
            logging.info(f'In find_optimum_top_notes. transposition by {top_note_gap = }, creates chord: {format_chord(cent_value_proposed,4)}')
            pitch_class_proposed = pitch_class_from_cents(cent_value_proposed) 
            logging.debug(f'{pitch_class_proposed = }, {pitch_class_current = }')
            if np.array_equal(pitch_class_proposed, pitch_class_current):
                  logging.info(f'Valid transposition {top_note_gap = }, new cents: {format_chord(cent_value_proposed,4)}, new pitch class: {format_chord(pitch_class_proposed,2)}')
                  cent_value_valid_gaps[inx] = top_note_gap
            else:
                  logging.debug(f'Failed transposition by {top_note_gap = } trying another')
      
      logging.info(f'Leaving find_optimum_top_notes. Returning only those gaps that keep same pitch class {cent_value_valid_gaps = }')
      return cent_value_valid_gaps


# finds the best top_note gap to apply from the choices. Some variables not needed any more: # pitch_class_prev,
def find_best_gap(cent_value_valid_gaps, cent_value_current, pitch_class_current, \
            chord_num, top_notes, pitch_class_current_in_top_notes):
      # apply the gaps based on top_notes in priority order. Try each to see if it would cause a gap between cent values of the same pitch class to exceed max_gap. If it does, try the next. The earlier you pick, that means you will reinforce the higher priority notes staying in one place. 
      logging.debug(f'{chord_num = }: {cent_value_valid_gaps = }, {cent_value_current = }, {pitch_class_current = }, ')
      top_note_gap = 0

      cent_value_gaps = cent_value_valid_gaps[cent_value_valid_gaps != 999] # remove the invalid values caused by missing top_notes, changed pitch class.
      logging.info(f'In find_best_gap. valid gaps to try in priority order: {cent_value_gaps = }')

      gap_map = defaultdict(list)
      for pc, gap in zip(pitch_class_current[pitch_class_current_in_top_notes], cent_value_valid_gaps):
            gap_map[pc].append(gap)
      logging.info(f'gap_map constructed: {gap_map = }')

      # Now walk through top_notes in order
      ordered_gaps = []
      for pc in top_notes[0]:
            if pc in gap_map:
                  ordered_gaps.extend(gap_map[pc])  # keep all gaps for that pitch class
                  
      logging.info(f'{gap_map = }, {ordered_gaps = }')

      for inx, top_note_gap in zip(count(0,1), ordered_gaps): # try the valid gaps in priority order 
            logging.info(f'looping on top_note_gap. {inx}: {top_note_gap = }')
            if np.array_equal(pitch_class_current, pitch_class_from_cents((cent_value_current + top_note_gap) % 1200)):
                  break

      logging.info(f'leaving find_best_gap. {top_note_gap = }')
      return top_note_gap # the first value is the gap required by top_notes, the second it the deltas between the previous chord and the current chord, not including the top_note_gap, the third is that none of the changes would alter the pitch class. 
      
# routine to log the current contents of top_notes
def log_top_notes(top_notes,function_name=logging.info):
      function_name('Current top_notes:')
      keys = set_accidentals(False) # get the keys with sharps 
      line = ' '.join(f'{inx:>4}' for inx in np.arange(12))
      function_name(line)
      line = ' '.join(f'{note:>4}' for note in keys[top_notes[0]])
      function_name(line)
      line = ' '.join(f'{note:>4}' for note in top_notes[0])
      function_name(line)
      line = ' '.join(f'{note:>4}' for note in top_notes[1])
      function_name(line)      
      
def chord_from_top_notes(cent_values, top_notes, pitch_class_from_cents=pitch_class_from_cents):
    """
    Map a chord's cent values to canonical cent values from top_notes.
    
    Parameters
    ----------
    cent_values : array-like
        The chord in cents (e.g. [200, 902, 400, 902]).
    top_notes : np.ndarray
        2 x N array: first row = pitch classes, second row = canonical cent values.
    pitch_class_from_cents : callable
        Function that maps cent values -> pitch class (0–11).
    
    Returns
    -------
    np.ndarray
        New chord with cent values pulled from top_notes.
    """
    pcs = [pitch_class_from_cents(c) for c in cent_values]
    chord = []
    for pc in pcs:
        # find the index of this pitch class in top_notes
        idx = np.where(top_notes[0] == pc)[0]
        if len(idx) == 0:
            raise ValueError(f"Pitch class {pc} not found in top_notes")
        chord.append(top_notes[1, idx[0]])
    return np.array(chord)

def transpose_chord_by_top_notes(cent_value_current, pitch_class_current, top_notes, chord_num):
      logging.info(f'In transpose_chord_by_top_notes. {chord_num = }') # pitch_class_current
      if chord_num // 10 == 0: 
            log_top_notes(top_notes, logging.info)
            
      pitch_class_current = pitch_class_current[np.argsort(pitch_class_current)] # sort chord pitch class by value
      logging.debug(f'{chord_num = }, {cent_value_current = }, {pitch_class_current = }')
      cent_value_current = negate_high_cents(cent_value_current) # convert cent values > 1150 to negative cent_values - 1200
      cent_value_current = cent_value_current[np.argsort(cent_value_current)] # sort chord cent value by value
      logging.info(f'{pitch_class_current = }, {cent_value_current = }')
      pitch_class_current_in_top_notes = np.array([i in top_notes[0] for i in pitch_class_current])
      logging.info(f'{pitch_class_current_in_top_notes.shape = }')
      logging.info(f'{cent_value_current[pitch_class_current_in_top_notes] = }')
      logging.info(f'{pitch_class_current[pitch_class_current_in_top_notes] * 100 = }') 
      # build a hypothetical chord made from all top_notes. Use this to compare with the current cent chord and notice the differences. 
      top_notes_cent_value_chord = chord_from_top_notes(cent_value_current, top_notes) 
      logging.info(f'In transpose_chord_v5. built top_notes_cent_value_chord: {format_chord(top_notes_cent_value_chord,4)}')
      gap_cents_top_notes = top_notes_cent_value_chord - cent_value_current[pitch_class_current_in_top_notes]
      logging.info(f'In transpose_chord_v5. {format_chord(gap_cents_top_notes,4) = }')
      cent_value_valid_gaps = find_optimum_top_notes(gap_cents_top_notes, cent_value_current, pitch_class_current)
      logging.info(f'In transpose_chord_v5. back from find_optimum_top_notes {cent_value_valid_gaps = }')
      gap = find_best_gap(cent_value_valid_gaps, cent_value_current, pitch_class_current, chord_num, top_notes, pitch_class_current_in_top_notes)
      logging.info(f'In transpose_chord_v5. back from find_best_gap {gap = }')
      proposed_cent_value_chord = (cent_value_current + gap) % 1200
      success = np.array_equal(pitch_class_current, pitch_class_from_cents(proposed_cent_value_chord))
      if success:
            return (cent_value_current + gap) % 1200, gap, success
      else:
            return (cent_value_current, gap, success)

# This function clips all the notes in the notes_features_15 array to the min and max octaves and volumes for the voice
def clip_note_features(notes_features_15, voice_time): 
      for inx in np.arange(notes_features_15.shape[0]): # once for every note with all its features.
            short_name, _ = dmu.show_voice_time_short_name(notes_features_15[inx,[6]], voice_time) # returns short_name only from the voice_time array 'fing1'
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
# This is to prevent polution of the scores for a chord that includes 0, since 0 mean\ns it's silent, not the note C.
# zeros in midi numbers mean the note is silent. 
def remove_zeros_from_midi(initial_chord):
      saved_values = np.array(np.nonzero(initial_chord)) # save the index to the initial_chord of those values that are not zero
      zeros = 0
      # logging.info(f'{saved_values.shape = }')
      if saved_values.shape == (1,0): # if they are all zeros, return an array of zeros
            return np.zeros(4, dtype = int)
      if saved_values.shape[1] < 4: # not all are zeros, but some are. Replace the zeros with the first non-zero value in the chord
            for inx, note in zip(count(0,1), initial_chord):
                  if note == 0:
                        logging.debug(f'in remove_zeros_from_midi. {initial_chord = }, {initial_chord % 12} {zeros = }, {note = }, {saved_values = }')
                        initial_chord[inx] = initial_chord[saved_values[0, zeros % saved_values.shape[1]]]
                        zeros +=1
      return initial_chord

#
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
def build_octave_alteration_mask(repeats, voices, chorale, octave_stretch = 4, octave_reduce = 2, stay = 7):
      
      octave_alteration_mask = np.empty(0, dtype = int)
      done = False
      mu = 6 # mean of the initial distribution - pick a higher number so you don't end up with negative probabilities
      sd = 2 # standard deviation

      while not done: # build up copies that extend to the end of the chorale, then trim to fit.
            p1 = rng.normal(mu, sd, octave_stretch)
            p1 = np.where(p1 >= 0, p1, np.zeros_like(p1)) # replace negative number with zero
            p1 = p1 / np.sum(p1)
            p2 = rng.normal(mu, sd, stay)
            p2 = np.where(p2 >= 0, p2, np.zeros_like(p2)) 
            p2 = p2 / np.sum(p2)
            # returns a single number 0,1,2,3,4,5 - 2 = -2,-1,0,1,2,3 rarely hitting the largest and smallest values
            some_octave_change = rng.choice(octave_stretch, p = p1) - octave_reduce
            some_repeat_value = (1 + rng.choice(stay, p = p2)) * repeats
            repeated_octave_change = np.repeat(some_octave_change, some_repeat_value, axis = 0)
            octave_alteration_mask = np.concatenate((octave_alteration_mask, repeated_octave_change), axis = 0) 
            done = octave_alteration_mask.shape[0] > chorale.shape[1] 
      octave_alteration_mask = octave_alteration_mask[:chorale.shape[1]] # cut off the excess array elements
      final_result = np.array([np.roll(octave_alteration_mask, iteration * repeats, axis = 0) for iteration in np.arange(voices)])
      logging.debug(f'End of build_octave_alteration_mask. {final_result.shape = }')
      return final_result

# the following is designed to build a mask that sets long strings of zeros and ones.
# the result is an octave mask that has long held notes followed by long rests, at least as long as the repeats value
# This is used in the woodwind_part to create the long held notes. It does not spread the octaves out
def build_long_mask(repeats, voices, chorale, p1 = [.5, .5], stay = 7, p2 =  [.1, .1, .2, .2, .2, .1, .1]):
      octave_alteration_mask = np.empty(0, dtype = int)
      done = False
      while not done:
            some_octave_change = rng.choice(2, p = p1)  # returns a zero or one, mostly zero
            #                                   
            some_repeat_value = (1 + rng.choice(stay, p = p2)) * repeats # pick a number 1-6 times the repeat value
            repeated_octave_mask = np.repeat(some_octave_change, some_repeat_value, axis = 0)
            octave_alteration_mask = np.concatenate((octave_alteration_mask, repeated_octave_mask), axis = 0) # build up the mask unti it is larger than needed
            done = octave_alteration_mask.shape[0] > chorale.shape[1] 
      octave_alteration_mask = octave_alteration_mask[:chorale.shape[1]] # cut off the excess array elements
      octave_alteration_mask = np.array([np.roll(octave_alteration_mask, iteration * repeats, axis = 0) for iteration in np.arange(voices)])
      return octave_alteration_mask

def build_long_mask_v2(repeats, voices, chorale, p1 = [.5, .5], stay = 7, p2 =  [.1, .1, .2, .2, .2, .1, .1], variability=.5):
      octave_alteration_mask = np.empty(0, dtype = int)
      done = False
      sigma = p1[1] # p1 is close to [0.9, 0.1]. This adds variety to the probabilities for each section
      while not done:
            p1_val = p1[0] + sigma * (np.random.rand() - 0.5) * 2  # generate a new p1 value close to the original one. It adds a random value, positive or negative to the p1[0] value
            if p1_val < 0: p1_val = -p1_val # can't handle negative probabilities
            p1_new = np.array([p1_val, 1 - p1_val])
            some_octave_change = rng.choice(2, p = p1_new)  # returns a zero or one, mostly zero. probability varies over the length of the piece
            some_repeat_value = (1 + rng.choice(stay, p = p2)) * repeats # pick a number 1-6 times the repeat value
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
      logging.debug(f'glides report') 
      logging.debug(f'{chorale_in_cents_slides.shape = }, {glides.shape = }, {stored_gliss.shape = }')
      max_glide = 0
      min_glide = 0
      logging.debug(f'List of the slides generated')
      logging.debug(f'glide#\tdecimal\tcents\tratio')
      for gl in stored_gliss:
            # glide num is 1500 and up, glide value is the ratio of the glide
            logging.debug(f'{int(gl[0])}\t{round(gl[8],4)}\t{int(dmu.ratio_to_cents(gl[8]))}\t{stringify(gl[8])}')
      logging.debug(f' # \tinst\tstart\tgls    \tdec  \tslide\tend\tslide')
      logging.debug(f'chrd\tvoice\tcents\t #\tratio\tcents\tcents\tratio')
      total_slides = 0
      for inx, glide_chord in zip(count(0,1), glides.T):
            if glide_chord.any():
                  for inx2, glide in zip(count(0,1),glide_chord):
                        if glide != 0: 
                              gliss_index = np.where(stored_gliss == glide)[0]
                              # logging.info(f'{gliss_index = }, {glide = }')
                              gliss_ratio = stored_gliss[gliss_index, 8][0]
                              # logging.info(f'{gliss_factor = }')
                              gliss_cents = int(dmu.ratio_to_cents(gliss_ratio))
                              logging.info(f'{inx}\t{inx2}\t{chorale_in_cents_slides[inx2,inx,0]}\t{glide}\t{round(gliss_ratio,4)}\t{gliss_cents}\t{gliss_cents + chorale_in_cents_slides[inx2,inx,0]}\t{stringify(gliss_ratio)}')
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
      logging.info(f'{save_midi_file = }, ')
      if save_midi_file: 
            result = stream.write('midi', fp = corpus + '.mid')
            logging.info(f'Wrote out a midi file named {result = }')
      # s.write('midi', fp='fileout.mid')
      return trimmed_chorale[:,:np.max(chr_inx)], root, mode, time_sig, stream

# this is obsolete and should be removed. 
def print_interval_cent_report(chorale_in_cents, chorale, top_notes, tonal_diamond, keys,\
      ratio_factor, limit_denominator = 42, print_intervals = True, end_chord = 999, tolerance=1):
      chord_scorer = ChordScorer(tonal_diamond) 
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
            # convert the cent value back into the original MIDI scale degree 0-12
            chord_12 = np.array([note % 12 for note in midi_12])
            if not np.array_equal(chord_12, previous_chord_12):
                  current_score[chord_num] = chord_scorer.score_chord(chord_1200, tolerance) 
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

      if count_scores > 0: 
            print(f'{ratio_factor = }')
            print(f'Max score: {max_score_reported}, at chord # {max_score_chord_num}')  
            # Total score: 3390, Average score: 53.0, count_scores = 64 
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
                  #         ['C♮','C♯','D♮','D♯','E♮','F♮','F♯','G♮','G♯','A♮','A♯','B♮']
      major_keys = np.array([ [0,   0,   2,   0,   4,   0,   6,   1,   0,   3,   0,   5 ],  # sharps
                              [0,   5,   0,   3,   0,   1,   6,   0,   4,   0,   2,   0 ]])  # flats
      minor_keys = np.array([ [0,   4,   0,   6,   1,   0,   3,   0,   5,   0,   0,   2 ],  # sharps
                              [3,   0,   1,   6,   0,   4,   0,   2,   0,   0,   5,   0 ]])  # flats
      if mode == 'major':
            accidentals = np.array([major_keys[0][root],major_keys[1][root]])
      elif mode == 'minor':
            accidentals = np.array([minor_keys[0][root],minor_keys[1][root]])
      return np.max(accidentals), np.argmax(accidentals) # how many sharps or flats, flats set to true if it should be flats instead of sharps

def assign_chorale(version, save_midi_file = False):        #, quantization = 4):
# this is the new version that doesn't require mido, only music21. 
      if len(version) > 8:
            version = version[:6]
      chorale, root, mode, time_sig, s = stream_to_midi_array(version, save_midi_file = save_midi_file)
      scale = _get_scale(root, mode.lower())
      accidentals, flats = get_keysig(root, mode)
      keys = set_accidentals(flats)
      logging.info(f'{version = }, {chorale.shape = }, {root = }, {keys[root] = }, {mode = }, {time_sig = }')
      #     logging.info(f'{top_notes_dictionary[version] = }')
      return chorale, root, mode, time_sig, s, keys
# this function is designed to load a chorale, convert it to cents by loading a numpy array of top_notes values, returning the chorale_in_cents and top_notes array.
# this cell also proves that we have previously saved valid top_notes numpy arrays for all these wedding chorales by Bach, that all the chorales have valid notes in midi format, and that they can be converted to cent values by assigning the available top noted in the loaded array. There are no midi notes in each chorale that don't have corresponding values in the top_notes array for that chorale
def load_chorale_in_cents(version, numpy_dir, save_midi_file=False, save_top_notes=True, werck_top_notes=False):
      chorale, root, mode, time_sig, s, keys = assign_chorale(version, save_midi_file = save_midi_file)
      if len(version) > 8:
            version = version[:6]
      file_name = os.path.join(numpy_dir, f'{version}top-notes.npy')
      if werck_top_notes: 
            file_name = os.path.join(numpy_dir, f'{version}-w-top_notes.npy') # bwv260-w-top_notes
      logging.info(f'In load_chorale_in_cents. About to load top_notes from {file_name = }')
      try:
            top_notes = np.load(file_name)
            # print(f'loaded data from {file_name}')
      except OSError:
            logging.info(f'top_notes_dictionary file not there, Initializing the array to [[{root}],[{root * 100}]]')
            top_notes = np.array([[root],[root * 100]])
            logging.debug(f'Could not find {file_name = }. Initialized {top_notes = }')
      if top_notes.shape[1] < 12:
            number_of_notes = top_notes.shape[1]
            new_array = top_notes
            logging.debug(f'{new_array.shape = }, {new_array = }')
            for inx in np.arange(12):
                  if inx in top_notes[0]:
                        pass
                        # logging.info(f'found a value for {inx = } in the dictionary')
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
      # load chorale_in_cents to the top_notes cent values for each note. I wrote a function to do this. What was it called?
      # chord_from_top_notes(cent_values, top_notes, pitch_class_from_cents=pitch_class_from_cents):
      cent_values = chorale * 100
      chorale_in_cents = np.array([[top_notes[1][np.where(top_notes[0] == (note % 12))[0][0]] for note in chord] for chord in chorale])
      logging.info(f'{chorale_in_cents.shape = }, {chorale.shape = }')
      return chorale_in_cents, top_notes, chorale, root, mode, keys

# retrieve a list of valid indices to tonal_diamond from which to choose the best interval. 
class LowNumberRatioIntervals():
      def __init__(self, tonal_diamond):      
            self.tonal_diamond = tonal_diamond
            self.cache = {}  
            self.hits = 0
            self.misses = 0
      
      def _select_ratios(self, interval, tolerance):
            # midi_note = np.zeros(2, dtype=int)
            num_ratios = 15 // 2 # this is to limit the number of ratios returned. This will return 15 ratios
            
            cent_value_delta, cent_value_moves, cent_value_target = cent_value_interval(interval)
            pitch_class_int = pitch_class_from_cents(interval)
            pitch_class_delta, pitch_class_moves, _ = pitch_class_interval(pitch_class_int)
            logging.debug(f'In _select_ratios. {interval = }, {cent_value_delta = }, {cent_value_moves = }, {interval = }, {cent_value_target = } {tolerance = }, {self.tonal_diamond.shape = }')
            logging.debug(f'{pitch_class_delta = }, {pitch_class_moves = }')
            # best_ratio_index returns the index to the lowest number ratio within +/- tolerance range in the tonal diamond
            initial_ratio_index = best_ratio_index(cent_value_delta, tolerance, self.tonal_diamond) 
            logging.debug(f'in _select_ratios. {initial_ratio_index = }, {cent_value_delta = }') # initial_ratio_index=2, delta=139
            # build a staggered list e.g 0, 1, -1, -2, 2, -3, 3 etc. of valid intervals close to the delta of the interval
            indices_to_tonal_diamond = np.array(list(sequence_generator(num_ratios))) 
            # increment the list of 0,-1, 1, -2, 2 to the target index into tonal_diamond
            indices_to_tonal_diamond += initial_ratio_index 
            logging.debug(f'in _select_ratios. after recentering: {indices_to_tonal_diamond = }')
            # set all legitimate choices to True, and ones that would change the 12 TET value to False
            # clip indices_to_tonal_diamond to one less than tonal_diamond.shape[0] so you don't use a non-existing ratio
            # indices_to_tonal_diamond = np.clip(indices_to_tonal_diamond, 0, self.tonal_diamond.shape[0] -  1)
            indices_to_tonal_diamond = indices_to_tonal_diamond[(indices_to_tonal_diamond >= 0) & (indices_to_tonal_diamond < 65)]  
            logging.debug(f'in _select_ratios. after clipping: {indices_to_tonal_diamond = }')
            # create a list of booleans indicating valid ratios based on keeping the same midi values.
            # we need to offset this by the cents up or down that all four midi notes dictate based on the top_notes. 
            logging.debug(f'in _select_ratios: before creating list of banned intervals: {pitch_class_delta = }, {[limit_format(inx) for inx in self.tonal_diamond[indices_to_tonal_diamond]]}')
            # if pitch_class_moves == 1:
                  # banned_intervals = np.array([cent_interval_to_pitch_class(interval[0], interval[0] + (self.tonal_diamond[inx,1] * pitch_class_moves)) == pitch_class_delta for inx in indices_to_tonal_diamond])
            # elif pitch_class_moves == -1:
            banned_intervals = np.array([cent_interval_to_pitch_class(interval[0], interval[0] + (self.tonal_diamond[inx,1] * pitch_class_moves)) == (pitch_class_delta * pitch_class_moves) % 12 for inx in indices_to_tonal_diamond])
            logging.debug(f'in _select_ratios. {banned_intervals = }')
            indices_to_tonal_diamond = indices_to_tonal_diamond[banned_intervals]
            logging.debug(f'in _select_ratios. after removing banned intervals: {indices_to_tonal_diamond = }')
            sorted_indices = indices_to_tonal_diamond[np.argsort(self.tonal_diamond[indices_to_tonal_diamond, 2])]
            logging.debug(f'in _select_ratios: {sorted_indices = }, {cent_value_moves = }')
            logging.debug(f'in _select_ratios: valid intervals: {[limit_format(inx) for inx in self.tonal_diamond[sorted_indices]]}')
            return sorted_indices, cent_value_moves

      def select_ratios(self, interval, tolerance): # We already passed tonal_diamond when we constructed the object. 
            
            key = tuple(interval)
            if key in self.cache:
                  self.hits += 1
                  return self.cache[key]
            else:
                  self.misses += 1
                  result = self._select_ratios(interval, tolerance)
                  self.cache[key] = result
                  return result
      
      def reset_cache(self):
            self.cache = {}
            
      def return_cache_results(self):
            return self.hits, self.misses

class ChordScorer():
      def __init__(self, tonal_diamond):
            self.tonal_diamond = tonal_diamond
            self.cache = {}
            self.hits = 0
            self.misses = 0
      
      # this function takes in an interval and tolerance value
      # it tries to find the lowest scoring interval within the provided tolerance, rather than the exact interval provided.
      # It returns that index value and a boolean indicating if it found that interval within the tolerance of a ratio in the tonal diamond
      # If it doesn't find that a legitimate ratio, returns the result of the searchsorted function and the boolean is set to false. 
      def find_best_interval(self, distance, tolerance):
            distance = abs(distance)

            # Find the absolute difference to every cent value in tonal_diamond
            diffs = np.abs(self.tonal_diamond[:, 1] - distance)

            # Get the index of the closest entry
            best_idx = np.argmin(diffs)
            best_diff = diffs[best_idx]

            if best_diff <= tolerance:
                  # Within tolerance → success
                  _, _, interval_score = self.tonal_diamond[best_idx]
                  logging.debug(f'found an interval within {tolerance = } returning {best_idx = }, with {interval_score = }')
                  return best_idx, True
            else:
                  # Outside tolerance → fail
                  logging.debug(f'closest interval to {distance} was {limit_format(self.tonal_diamond[best_idx])}. but {tolerance} < {best_diff = }')
                  return best_idx, False
            
      def _score_chord(self, cent_values_chord, tolerance=1, method=combinations):
            score = 0
            for notes in method(cent_values_chord, 2):  # this used to be combinations(cent_values_chord, 2):
                  cent_value_interval_pair = np.array([notes[0], notes[1]]) 
                  cent_value_delta, cent_value_moves, cent_value_target = cent_value_interval(cent_value_interval_pair)
                  logging.debug(f'In _score_chord. {cent_value_delta, cent_value_moves, cent_value_target = }')
                  found = False
                  if cent_value_delta > 0:
                        best_index = 0
                        best_index, found = self.find_best_interval(cent_value_delta, tolerance)
                        logging.debug(f'In _score_chord. {best_index = }, {found = }')
                        if found: logging.debug(f'In _score_chord. found cent value for interval: {limit_format(self.tonal_diamond[best_index])}')
                        if not found:
                              score += 1000  
                        score += self.tonal_diamond[best_index, 2]  
            return round(score, 1)
      
      def score_chord(self, cent_values_chord, tolerance=1, method=combinations):
            key = tuple(cent_values_chord)
            # logging.info(f'In score_chord function. {tolerance = }, {cent_values_chord = }')
            if key in self.cache:
                  self.hits += 1
                  return self.cache[key]
            
            else:
                  self.misses += 1
                  result = self._score_chord(cent_values_chord, tolerance=tolerance, method=method)
                  self.cache[key] = result
                  return result
            
      def reset_cache(self):
            self.cache = {}
      
      def return_cache_results(self):
            return self.hits, self.misses
            
      
# this is obsolete and should be removed in favor of the class ChordScorer_v2 above:
def score_chord_cents_v2(chord_1200, tonal_diamond, tolerance = 1):
      score = 0
      logging.debug(f'{tonal_diamond.shape = }')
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
                        logging.debug(f'{inx}: {np.searchsorted(tonal_diamond[:,1], distance + gap) = }')
                        index_to_limits = np.min([np.searchsorted(tonal_diamond[:,1], distance + gap), tonal_diamond.shape[0] - 1])
                        logging.debug(f'{inx}: {index_to_limits = }, {distance + gap = }') # gap = 0, distance = 316, index = 56
                        if index_to_limits >= tonal_diamond.shape[0]:
                              logging.debug(f'{inx}: {index_to_limits = }, should not exceed {tonal_diamond.shape = }')
                        if tonal_diamond[index_to_limits, 1] == distance + gap: # example: 316 is in the table
                              found = True
                              interval_score = tonal_diamond[index_to_limits][2]
                              if interval_score < best_choice:
                                    best_choice = interval_score
                                    best_index = index_to_limits
                              logging.debug(f'{inx}: found a cent in the table. {limit_format(tonal_diamond[best_index])}')
                              # break
                  if not found:
                        score += 1000 # this is a stopgap remedy to prevent moving a note. 
                        logging.debug(f'{inx}: {notes} could not find the interval in the ratio table. {distance = }, closest distance found: {tonal_diamond[index_to_limits, 1]}')
                  logging.debug(f'{notes[0]}, {notes[1]}, {distance = }, {tonal_diamond[best_index, 2]}')
                  score += tonal_diamond[best_index, 2] # 2 is num_den for this discovered interval
                  logging.debug(f'{inx}: {best_choice = } num_den: {tonal_diamond[best_index, 2]}, {score = }')
      logging.debug(f'in score_chord_cents_v2. {score = }') # 8/19/23 should I make this division? 8/27/23: no, it's not necessary.
      logging.debug(f'at end of score_chord_cents_v2.')
      
      return round(score,1)


# def find_intervals_v2(chord_in_cents, tonal_diamond, ratio_factor = 1.5, limit_max = 47):
#       interval_choice = 0

#       logging.debug(f'Before tuning: {chord_in_cents = }, score: {score_chord_cents_v2(chord_in_cents, tonal_diamond)}')
#       # for each of the 6 intervals in the chord
      
#       for interval in combinations(chord_in_cents,2):
#             interval_indices, cent_moves = select_ratios(interval, ratio_factor, tonal_diamond, limit_max = limit_max)
#             logging.debug(f'in find_intervals_v2. {interval_choice = }, select_ratios returned {interval_indices = }, {cent_moves = }')
#             # logging.debug(f'chord cent values: {interval}, interval size: {(interval[1] - interval[0]) * cent_moves}, 1st 5 ratio choices: {[limit_format(tonal_diamond[inx]) for inx in interval_indices[:5]]}')
#             # if the best ratio for this interval is the same as the current interval, don't change it
#             # if it's different from the one that is there at the moment, consider changing it, unless it makes the chord score worse
#             current_score = score_chord_cents_v2(chord_in_cents, tonal_diamond)
#             if int(round(interval[0] + tonal_diamond[interval_indices[interval_choice],1] * cent_moves,0)) == interval[1]:
#                   break
#             else:
#                   logging.debug(f'original_note: {interval[1]}, new cent: {int(round(interval[0] + tonal_diamond[interval_indices[interval_choice],1] * cent_moves,0))}')
#                   # what would the score for this chord be if we don't make the change
#                   prev_score = score_chord_cents_v2(chord_in_cents, tonal_diamond) 
#                   original_note = interval[1]
#                   new_note = int(round(interval[0] + tonal_diamond[interval_indices[interval_choice],1] * cent_moves,0))
#                   # logging.info(f'{new_note = } would replace {interval[1] = }')
#                   new_chord = np.copy(chord_in_cents)
#                   # change every occurence of original_note in the chord to new_note.
#                   new_chord[new_chord == original_note] = new_note 
#                   # what would be the chord score if we make the change
#                   new_score = score_chord_cents_v2(new_chord, tonal_diamond) 
#                   logging.debug(f'{prev_score = }, {new_score = }')
#                   # change the chord to the new proposed value if it would improve the score
#                   if new_score < prev_score:
#                         chord_in_cents = np.copy(new_chord)
#                         current_score = score_chord_cents_v2(chord_in_cents, tonal_diamond)
#                         logging.debug(f'Change completed. {chord_in_cents = }, score: {current_score}')
#                         logging.debug(f'After trying other intervals. {chord_in_cents = }, score: {current_score}')
#       return chord_in_cents, current_score

# def find_chord(chord_12, chord_in_cents, tonal_diamond, ratio_factor, chord_num, max_acceptable = 100,\
#             interval_choices = 20, chunk_size = 1, use_perm_or_roll=True, max_1st_interval_choices = 5):
      
#       best_score = 9999 # we should not need this. But it complains that best_score is needed for the line with: if current_score < best_score:
#       best_result = np.copy(chord_in_cents) # assume it's the best so far
#       if use_perm_or_roll: 
#             list_of_intervals = np.array(list(permutations(chord_in_cents)))
#       else: 
#             list_of_intervals = [np.roll(chord_in_cents,roll_amt) for roll_amt in np.arange(4)]

#       for current_chord_in_cents in list_of_intervals: 
#             logging.debug(f'{current_chord_in_cents = }')
#             result_in_cents, current_score = find_intervals_v2(current_chord_in_cents, tonal_diamond)
#             logging.debug(f'Tuned chord: {result_in_cents}, {current_score = }')
#             if current_score < best_score:
#                   best_result = np.copy(result_in_cents)
#                   best_score = current_score
#       while best_score > max_acceptable:
#             saved_best_score = best_score
#             logging.debug(f'Sending this one to hard_problems. {current_score = }, {chord_in_cents}')

#             best_result, best_score, iterations = hard_problems_v2(chord_in_cents, tonal_diamond, ratio_factor, chord_num, interval_choices = interval_choices, max_acceptable = max_acceptable, chunk_size = chunk_size, max_1st_interval_choices = max_1st_interval_choices)
#             max_acceptable += chunk_size # keep increasing what is acceptable so we can end the madness

#             logging.info(f'Back from hard_problems_v2. {chord_num = } {best_result}, {best_score = }')
#             if best_score < saved_best_score: logging.info(f'{chord_num = } hard_problems_v2 improved the score from {saved_best_score = } to {best_score = },{iterations = }, {max_acceptable = }')
#             else: logging.info(f'{chord_num = } hard_problems_v2 made no improvement to the score from {saved_best_score = }, {best_result = }')
#       return best_score, best_result

# this is a function for those chords that are not amenable to normal tuning methods. Try it for the ones with scores over 100 and see what it can do for you. No guarantees. It randomly chooses one of the ratios for each interval, and tends to get pretty good results. Sometimes in the first 6 tries, which is amazing, but also indicative of a bug in the code. Probably a bug. 
# def hard_problems_v2(chord_in_cents, tonal_diamond, ratio_factor, chord_num, interval_choices = 20, \
#                   max_acceptable = 70, chunk_size = 5, limit_max= 47, max_1st_interval_choices = 5):
#       # for each of the 6 intervals in the chord
#       iterations = 0
#       num_repeated_best_score = 0
#       logging.debug(f'in hard_problems. {chord_in_cents = }, current score: {score_chord_cents_v2(chord_in_cents, tonal_diamond)}')
#       for cycle_number in np.arange(interval_choices):
#             logging.debug(f'{cycle_number = }, {chord_in_cents = }')
#             combo_count = 0
#             for inx in combinations(np.arange(4),2):
#                   iterations += 1
#                   combo_count += 1
#                   interval = np.array([chord_in_cents[inx[0]], chord_in_cents[inx[1]]])
#                   logging.debug(f'seeking a tuning for {interval[0]} to {interval[1]} delta: {np.abs(interval[0] - interval[1])}')
#                   interval_indices, cent_moves = select_ratios(interval, ratio_factor, tonal_diamond, limit_max = limit_max)
#                   logging.debug(f'{interval_indices = }, {cent_moves = }')
#                   # intervals_chosen = np.min([cycle_number, interval_indices.shape[0]]) # make sure you don't try to index outside the bounds. This made no sense
#                   intervals_chosen = interval_indices.shape[0]
#                   logging.debug(f'{intervals_chosen = }, {interval_indices = }')
#                   if intervals_chosen > 1: # there is more than one choice to choose from
#                         if combo_count != 1: # less variability in intervals other than the first
#                               select_from = np.min([6, intervals_chosen]) # 11/23/24 set the choices to 3 or less to reduce the variability of the intervals other than the first
#                               probs = np.geomspace(1, 0.001, select_from) # geometricly less variability and only over half the choices asymptotic to zero
#                               probs /= np.sum(probs) # make them sum to 1.0
#                               intervals_chosen = np.random.choice(np.arange(select_from), p=probs)
#                               logging.debug(f'used geospace {combo_count = }, {intervals_chosen = }, {interval_indices.shape = }, {select_from = }, {inx = }')
#                         else: # get more variability in the array for the first combination
#                               select_from = np.min([max_1st_interval_choices, intervals_chosen]) # 11/23/24 Choose the smaller of intervals_chosen or max_1st to limit choices for the 1st interval
#                               probs = np.linspace(1, 0, select_from) 
#                               probs /= np.sum(probs)
#                               intervals_chosen = np.random.choice(select_from, p=probs)
#                               logging.debug(f'used linspace {combo_count = }, {intervals_chosen = }, {interval_indices.shape = }, {inx = }')
#                   else: intervals_chosen = 0 # if there is only one choice, make sure it's at index = 0
#                   # intervals_chosen = np.min([intervals_chosen, interval_indices.shape[0] - 1])
#                   logging.debug(f'{inx}: interval was: {interval}, interval size: {(interval[1] - interval[0]) * cent_moves}, {cycle_number = }, {limit_format(tonal_diamond[interval_indices[intervals_chosen]])}')
#                   original_note = interval[1]
#                   new_note = int(round(interval[0] + tonal_diamond[interval_indices[intervals_chosen],1] * cent_moves,0))
#                   logging.debug(f'original_note: {original_note} propsed: {new_note}')
#                   # what is the score for this chord. If you can't beat it, we won't make a change
#                   prev_score = score_chord_cents_v2(chord_in_cents, tonal_diamond) 
#                   if new_note != original_note:
#                         logging.debug(f'propose replacing {original_note} with {new_note} ')
#                         new_chord = np.copy(chord_in_cents) # a temp holding place
#                         # change every occurence of original_note in the new_chord to new_note.
#                         new_chord[new_chord == original_note] = new_note 
#                         # what would be the chord score if we make the change
#                         new_score = score_chord_cents_v2(new_chord, tonal_diamond) 
#                         logging.debug(f'{prev_score = }, {new_score = }')
#                         if new_score >= prev_score:
#                               num_repeated_best_score += 1
#                         # change the chord to the new proposed value if it would improve the score. What if making this change will result in a better score in the future?                        
#                         elif new_score < prev_score:
#                               chord_in_cents = np.copy(new_chord) # update the chord_in_cents
#                               logging.debug(f'{chord_num = } Change completed. interval {inx}: {chord_in_cents}, {max_acceptable = }, {prev_score = }, {new_score = }, {max_1st_interval_choices = }')
#                               prev_score = new_score # <-- just added this on 11/21/24
#                               num_repeated_best_score = 0 # <-- 11/23/24 if you found a new best score, reset the counter
#                         else: logging.debug(f'replacement would score same or worse. No replacement')
#                   else: # new same as original
#                         logging.debug(f'No replacement. {new_note} = {original_note}')
#                   if prev_score < max_acceptable: # you've done your duty. 
#                         logging.debug(f'Finished hard_problems_v2 early. score for the chord: {score_chord_cents_v2(chord_in_cents, tonal_diamond)}, {iterations = }, {cycle_number = }, {max_acceptable = } ')
#                         return chord_in_cents, score_chord_cents_v2(chord_in_cents, tonal_diamond), iterations
#                   if iterations % 10 == 0: 
#                         prev_score = score_chord_cents_v2(chord_in_cents, tonal_diamond)
#                         logging.debug(f'iters: {iterations} cycles: {cycle_number} current value of {chord_in_cents = }, {max_acceptable = }, combo: {inx}, interval: {chord_in_cents[[inx[0],inx[1]]]}, {prev_score = }')
#                   if num_repeated_best_score > interval_choices: # 11/30/24 this used to be associated with max_acceptable. Changed to interval_choices
#                         logging.debug(f'Increasing max_acceptable from {max_acceptable}, {num_repeated_best_score = }, {chunk_size = }')
#                         max_acceptable += chunk_size # see if you can meet an easier target
#                         num_repeated_best_score //= 2 # cut this in half, but don't reset to zero.
#                         logging.debug(f'New values: {num_repeated_best_score = }, {max_acceptable = } ')
#             # chord_in_cents = np.roll(chord_in_cents,1) # does this help?
#             max_1st_interval_choices -= 1
#             max_1st_interval_choices = np.max([1, max_1st_interval_choices]) # don't let max_1st_interval_choices go to zero.
#       logging.debug(f'Finished hard_problems_v2 after all cycles. {max_acceptable = }, score for the chord: {score_chord_cents_v2(chord_in_cents, tonal_diamond)}, {iterations = }, {cycle_number = } ')
#       return chord_in_cents, score_chord_cents_v2(chord_in_cents, tonal_diamond), iterations

# a set of helper functions used by brute force tuning.
# this was written with the assistance of mistral-nemo
# I use this to generate an array, which is sorted by the sum of the values in each row, so we get the lowest numbers first before moving to the higher numbers

# Define a function to calculate the sum and variance of an array - This is only used to sort the generated list 
# sorted_combinations = sorted(combinations_gen, key=calculate_score)


# print just the necessaries                  
def print_simple_report(best_results, best_scores, keys, chord_scorer, tonal_diamond, print_intervals=True,\
      print_to_output=0, worse_count=30, tolerance = 0):
      
      prev_chord = np.zeros(4, dtype=int)
      total_score = 0
      chord_num = 0
      max_measured_score = 0
      max_measured_chord = 0
      # limit_denominator = 50
      score_results = []
      logging.info(f'Chord# Midi Notes       Note Names                    Cent Values       Score')
      for inx, chord, best_score in zip(count(0,1), best_results, best_scores):
            if np.array_equal(prev_chord, chord):
                  pass
            else:
                  total_score += best_score
                  max_measured_score = np.max([best_score, max_measured_score])
                  if best_score == max_measured_score: max_measured_chord = inx
                  if print_to_output > 0:
                        logging.info(f'{inx}:\t{[int(round(note/100)) % 12 for note in chord]}\t{[keys[int(round(note/100)) % 12] for note in chord]}\t{np.array2string(chord)}\t{best_score}')
                  print_to_output -= 1
                  if print_intervals:
                        pass
                        # logging.info(f'{inx}:\t{[(inx1, inx2, "{:>4}".format(str(abs(chord[inx1] - chord[inx2]))), str(limit_format(tonal_diamond[chord_scorer.find_best_interval(abs(chord[inx1] - chord[inx2]), tolerance)[0]])[0]).center(5) ) for inx1, inx2 in combinations(np.arange(4),2)][:3]}') # this caused a failure in tonicnet2-d
                        # # SyntaxError: f-string expression part cannot include a backslash11
                        # logging.info(f'{inx}:\t{[(inx1, inx2, "{:>4}".format(str(abs(chord[inx1] - chord[inx2]))), str(limit_format(tonal_diamond[chord_scorer.find_best_interval(abs(chord[inx1] - chord[inx2]), tolerance)[0]])[0]).center(5) )
                        #       for inx1, inx2 in combinations(np.arange(4),2)][3:]}')
                        # combinations(np.arange(4),2)][:3]}')
                  chord_num += 1 # only count unique chords in the total and average values
                  prev_chord = chord.copy()
                  score_results.append((best_score, inx))
      # best_score = np.array([score_chord_cents_v2(chord,tonal_diamond) for chord in best_results])
      logging.debug(f'Chord shape: {best_results.T.shape}, Chord scores: {best_scores.shape}')
      # score_num = 15
      start_value = 0
      chord_numbers = np.arange(best_results.T.shape[1])
      sorted_indices = np.argsort(best_scores)[::-1][:worse_count]
      chorale_in_cents_sorted = best_results.T[:, sorted_indices]
      scores_sorted = best_scores[sorted_indices]
      chord_numbers = chord_numbers[sorted_indices]
      logging.info(f'These are top {worse_count} scores sorted by scores, highest at the top')
      logging.info(f'chord\tnote numbers\t\tnote names\t\t\tscores')
      for inx, chord_num, chord, score in zip(count(start_value,1), chord_numbers, chorale_in_cents_sorted.T, scores_sorted):
            if not np.array_equal(chord, prev_chord):
                  chord_12 = np.array([int(round(note / 100,0)) for note in chord])
                  logging.info(f'{inx}: {np.array2string(chord_num)}\t{[int(round(note, 0) % 12) for note in chord_12]}\t{[keys[int(round(note, 0) % 12)] for note in chord_12]}\t{np.array2string(score)}')
            prev_chord = np.copy(chord)

      prev_chord = np.zeros(4)
      chord_list = []
      for chord_num, score, chord in zip(chord_numbers, scores_sorted, chorale_in_cents_sorted.T):
            if not np.array_equal(chord, prev_chord):
                  chord_list.append(chord_num)
            prev_chord = chord.copy()
      logging.info(f'Here are the worst chords in a list: include_list = np.array({chord_list})')
      logging.info(f'End of print_simple_report.')
      return score_results, total_score, chord_num, max_measured_score, max_measured_chord 
      
# this is all the necessaries.
def compress_chorale(chorale, chorale_in_cents):
    """
    Compress chorale and chorale_in_cents to unique rows,
    preserving the order of first occurrence.

    Parameters
    ----------
    chorale : np.ndarray, shape (N, 4)
        Integer array of chorale rows.
    chorale_in_cents : np.ndarray, shape (N, 4)
        Parallel array aligned with chorale.

    Returns
    -------
    unique_chorale : np.ndarray, shape (M, 4)
        Unique rows of chorale, in order of first appearance.
    unique_cents : np.ndarray, shape (M, 4)
        Corresponding rows from chorale_in_cents.
    inverse : np.ndarray, shape (N,)
        Indices to reconstruct the original arrays from the unique ones.
    """
    unique_chorale, indices, inverse = np.unique(chorale, axis=0, return_index=True, return_inverse=True)

    # Preserve order of first occurrence
    order = np.argsort(indices)
    unique_chorale = unique_chorale[order]
    unique_cents = chorale_in_cents[indices[order]]

    # Remap inverse to match the new ordering
    remap = np.zeros_like(order)
    remap[order] = np.arange(len(order))
    inverse = remap[inverse]

    return unique_chorale, unique_cents, inverse

# This is after we have called the parallelizer routine on the compressed list of chords
def decompress_chorale(unique_cents, inverse, tolerance=1):
      """
      Restore chorale and chorale_in_cents to their original shape.

      Parameters
      ----------
      unique_chorale : np.ndarray, shape (M, 4)
            Unique chorale rows
      unique_cents : np.ndarray, shape (M, 4)
            Processed chorale_in_cents aligned with unique_chorale.
      inverse : np.ndarray, shape (N,)
            Mapping back to the original order.

      Returns
      -------
      chorale_restored : np.ndarray, shape (N, 4)
            Restored chorale.
      cents_restored : np.ndarray, shape (N, 4)
            Restored chorale_in_cents (after processing).
      """
      cents_restored = unique_cents[inverse]
      
      
      return cents_restored
