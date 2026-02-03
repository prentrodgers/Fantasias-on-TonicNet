<CsoundSynthesizer>
<CsOptions>
; No audio output needed
-odac
</CsOptions>

<CsInstruments>
; Initialize global variables
sr = 44100
ksmps = 32
nchnls = 1
0dbfs = 1

instr 1
    ; Read the audio file
    Sfile = "ball9-t53a_a0.02_w0.01_d11_30_t122.wav"          ; Replace with your WAV file path
    ain   diskin2 Sfile, 1, 0, 1 ; Read at normal speed, looping disabled

    ; Track maximum amplitude
    kmax init 0
    kabs abs ain
    if kabs > kmax then
        kmax = kabs
    endif

    ; At the end of performance, print the maximum amplitude
    if ptime >= p3 then
        printf "Maximum amplitude: %f\n", 1, kmax
    endif
endin
</CsInstruments>

<CsScore>
; Play for the duration of the file
f1 0 0 1 "input.wav" 0 0 0
i1 0 [filelen("ball9-t53a_a0.02_w0.01_d11_30_t122.wav")]
</CsScore>
</CsoundSynthesizer>
