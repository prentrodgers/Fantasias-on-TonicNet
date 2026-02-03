; ball0.csd - minimal Csound template for using the public sample set
; Points to samples in samples/public/<instrument>/<note>.wav

<CsoundSynthesizer>
<CsOptions>
; -odac
-o /home/prent/Music/sflib/ball9.wav -W -G -m2 -3 ; for kubernetes
</CsOptions>
<CsInstruments>
sr = 44100
ksmps = 32
nchnls = 2

instr 1
    ; simple example that plays a table-based sample (wav) using diskin2
    iamp = p4
    ifn = p5
    aout diskin2 ifn, 1, 0, 1
    outs aout * iamp, aout * iamp
endin
</CsInstruments>
<CsScore>
; Example f-tables pointing at generated public samples
; These filenames are repo-relative so users can run this without McGill samples
f1 0 0 1 "samples/public/FingerP/c1.wav" 0 0 0
f2 0 0 1 "samples/public/FingerP/e1.wav" 0 0 0
f3 0 0 1 "samples/public/MARIMBA/c2.wav" 0 0 0
; play a short sequence
i1 0 1 0.4 f1
i1 1 1 0.4 f2
i1 2 1 0.4 f3
e
</CsScore>
</CsoundSynthesizer>