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
-odac -M0 -+rtmidi=alsa -M hw:0 -m16

</CsOptions>
<CsInstruments>

sr = 44100
ksmps = 20
nchnls = 2
0dbfs  = 1
;           +--requested table number If ifn is zero, the number is assigned
;           |    +--time of start
;           |    |      +--how big - if negative do not normalize -100 has 100 zeros at initializtion
;           |    |      |      +--type of GEN routine - 2 places arguments into the table, in this case 0
;           |    |      |      |     +-- arguments to GEN routine
; gir ftgen ifn, itime, isize, igen, iarga [, iargb ] [...]
giMidi   ftgen 0,   0,     -100,  2,    0
giIndex = 0 ; make it a global index so multiple calls of the instrument don't reset it to zero
; print giMidi
massign 1, 1	; set MIDI channel 1 to play instr 1 - may not be needed.

instr   1 ; Read midi notes from the key board and post them to a channel that can be read by ctcsound python module
kCount    init      0; set kcount to 0 first
kCount    =         kCount + 1; increase at each k-pass
          
chn_k "iNum", 2 ; set the channel to send data outbound to ctcsound

iNum notnum ;  Get the MIDI byte value (0 - 127) 

if iNum > 0 then
    ; +-- write to the table at i rate
    ; |    +-- signal to be written to the table
    ; |    |     +-- which element of the table indx starts at 0 and continues to loop_lt value
    ; |    |     |        +-- table number to be loaded
    tablew iNum, giIndex, giMidi ; load the current midi value into a table at the current index
    giIndex += 1 ; increment the index
    print giIndex, iNum ; print the index and the midi note number:  giIndex = 1.000  iNum = 60.000
    ftprint giMidi, 1, 0, giIndex ; prints: ftable 101:   0: 60.0000 ; the first value in the table
endif
; store the notes in a function table and then read however many have been stored in one kcycle. 
if kCount > 9 then ; if at the end of the k-cycle
    iIndex = 0 ; set the index to zero
    loop:
    iNum table iIndex, giMidi ; read the note at the iIndex location of the giMidi table into iNum
    print iNum, iIndex, giIndex
    chnset iNum, "iNum" ; pass the note to the channel so it can be read by ctcsound. Never gets to ctcsound.
    loop_lt  iIndex, 1, giIndex, loop
    giIndex = 0 ; reset the index to zero for the next call of this instrument
endif

; +-- print the table from 0 to giIndex
; ftprint  giMidi, 0, 0, giIndex
endin


</CsInstruments>

<CsScore>
f 0 20			;play 20 seconds then end.
f 1 0  16384 10 1 1 2 .5 3 .25 4 .12 5 .0625 6 .0312	;add some harmonics
e

</CsScore>
</CsoundSynthesizer>


