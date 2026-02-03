<CsoundSynthesizer>
<CsOptions>
; Select audio/midi flags here according to platform
;+-- realtime audio out with MIDI in
;|    +-- read from midi device 0
;|    |   +-- real time midi through alsa  
;|    |   |             +-- Midi hardware on device 0
;|    |   |             |       +-- message level 7 - warnings, sample problems, and note amplitude messages
;|    |   |             |       |
-odac -M0 -+rtmidi=alsa -M hw:0 -m128

</CsOptions>
<CsInstruments>

sr = 44100
ksmps = 32
nchnls = 2
0dbfs  = 1

massign 1, 1	; set MIDI channel 1 to play instr 1

instr   1

iNum notnum
ioct = int(iNum / 12)
ivel veloc
     prints " iNum: '%i', ioct: '%i', ivel: '%i'\n", iNum, ioct, ivel
; Convert MIDI note number to Hz
iHz  = (440.0*exp(log(2.0)*((iNum)-69.0)/12.0))
aosc oscil 0.6, iHz, 1
     outs  aosc, aosc

endin

</CsInstruments>

<CsScore>
f 1 0  16384 10 1 1 2 .5 3 .25 4 .12 5 .0625 6 .0312	;add some harmonics
f 0 20			;play 20 seconds
e

</CsScore>
</CsoundSynthesizer>

