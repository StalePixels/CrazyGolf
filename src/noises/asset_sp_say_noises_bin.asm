; sp.py asset: lib/gitinit2gameshit/src/speech/sp_say_noises.bin
; symbol: sp_say_noises_bin
; Written by sp.py asset add --no-size. Remove it with: sp.py asset remove sp_say_noises_bin noises
; sp_say_noises_bin is the first byte of lib/gitinit2gameshit/src/speech/sp_say_noises.bin. No length is stored after the data.

SECTION BANK_37

PUBLIC _sp_say_noises_bin

_sp_say_noises_bin:
    BINARY "../../lib/gitinit2gameshit/src/speech/sp_say_noises.bin"
