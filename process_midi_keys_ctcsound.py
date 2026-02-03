# write code to read the midi keyboard and send the data to another python function
# to be used to control the Csound instrument
import sys
sys.path.insert(0, '/usr/lib64/python3.11/site-packages')
import ctcsound

def main():
    print(f'process_midi_keys_ctcsound.py')
    cs = ctcsound.Csound()
    ret = cs.compileCsd('process_midi_keys.csd')
    if ret == ctcsound.CSOUND_SUCCESS:
        cs.start()
        cs.perform()
        cs.reset()
    return

if __name__ == "__main__":
    main()