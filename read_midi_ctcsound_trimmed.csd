; Created: 6/5/23
; Function: to read midi notes from a keyboard and send them to a python program that will send them to a tuning function.
; Author: Prent Rodgers
<CsoundSynthesizer>
<CsOptions>
; Select audio/midi flags here according to platform
;+-- realtime audio out with MIDI in
;|    +-- read from midi device 0
;|    |   +-- real time midi through alsa  
;|    |   |             +-- Midi hardware on device 0
;|    |   |             |       +-- message level 7 - warnings, sample problems, and note amplitude messages
;|    |   |             |       |
-odac -M0 -+rtmidi=alsa -M hw:0 -m0

</CsOptions>
<CsInstruments>

sr = 44100
ksmps = 20
nchnls = 2
0dbfs  = 1
massign 1, 1	; set MIDI channel 1 to play instr 1 - may not be needed.

instr   1 ; Read midi notes from the key board and post them to a channel that can be read by ctcsound python module
          
chn_k "iNum", 2 ; set the channel to send data outbound to ctcsound

iNum notnum ;  Get the MIDI byte value (0 - 127) 
if iNum > 0 then
    chnset iNum, "iNum" ; pass the note to the channel so it can be read by ctcsound. Never gets to ctcsound.
endif

endin

instr 2 ; accept notes from python and play them here.
;                             p1,  p2,  p3,  p4  p5
;                            inst start dur midi vel
printf  "csound inst 2. (p1) instrument: '%i' (p2) start: '%f' (p3) dur: '%i' (p4) midi: '%i', (p5) vel: '%i'\n", 1, p1, p2, p3, p4, p5
iNum = p4
    ; Convert MIDI note number to Hz
iHz  = (440.0*exp(log(2.0)*((iNum)-69.0)/12.0))
; print iHz
aosc oscil 0.6, iHz, 1
outs  aosc, aosc
endin

</CsInstruments>

<CsScore>
f 0 20			;play 20 seconds then end.
f 1 0  16384 10 1 1 2 .5 3 .25 4 .12 5 .0625 6 .0312	;add some harmonics
e

</CsScore>
</CsoundSynthesizer>


