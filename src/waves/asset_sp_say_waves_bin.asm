; sp.py asset: lib/gitinit2gameshit/src/speech/sp_say_waves.bin
; symbol: sp_say_waves_bin
; Written by sp.py asset add --no-size. Remove it with: sp.py asset remove sp_say_waves_bin waves
; sp_say_waves_bin is the first byte of lib/gitinit2gameshit/src/speech/sp_say_waves.bin. No length is stored after the data.

SECTION BANK_36

PUBLIC _sp_say_waves_bin

_sp_say_waves_bin:
    BINARY "../../lib/gitinit2gameshit/src/speech/sp_say_waves.bin"
