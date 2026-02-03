<CsoundSynthesizer>
<CsInstruments>
giIndex = 5
sr = 44100
ksmps = 4410

instr 1
kCount    init      0; set kcount to 0 first
kCount    =         kCount + 1; increase at each k-pass
          printk    0, kCount; print the value

iIndex = 0
loop:
    print iIndex, giIndex
    loop_le  iIndex, 1, giIndex, loop

endin

</CsInstruments>
<CsScore>
i 1 0 1
</CsScore>
</CsoundSynthesizer>
;example by joachim heintz 2013