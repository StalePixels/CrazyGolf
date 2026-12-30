"""The BASIC program of the tape: its lines, its statements and the places of its numbers
and texts. A place is an offset from the start of the program, which is at DATA_AT in the
file."""
TOKENS = ("RND INKEY$ PI FN POINT SCREEN$ ATTR AT TAB VAL$ CODE VAL LEN SIN COS TAN ASN ACS ATN LN EXP INT SQR SGN ABS "
          "PEEK IN USR STR$ CHR$ NOT BIN OR AND <= >= <> LINE THEN TO STEP DEF_FN CAT FORMAT MOVE ERASE OPEN# CLOSE# MERGE "
          "VERIFY BEEP CIRCLE INK PAPER FLASH BRIGHT INVERSE OVER OUT LPRINT LLIST STOP READ DATA RESTORE NEW BORDER CONTINUE "
          "DIM REM FOR GOTO GOSUB INPUT LOAD LIST LET PAUSE NEXT POKE PRINT PLOT RUN SAVE RANDOMIZE IF CLS DRAW CLEAR RETURN "
          "COPY").split()
DATA_AT, PROGRAM, VARS = 70, 13881, 13125       # in the file, its length, where its variables start


def number(b):
    """A number of the ROM in 5 bytes."""
    if b[0] == 0:
        v = b[2] | b[3] << 8
        return v - 65536 if b[1] else v
    m = int.from_bytes(b[1:5], 'big')
    return (-1 if m >> 31 else 1) * (m | 1 << 31) / 2 ** 32 * 2.0 ** (b[0] - 128)


def lines(prog):
    """{line: [statement, ...]}. A statement is a list of (kind, value, place). Kinds: key, a
    word of BASIC; name; num; str, with the place of its first letter; op, a sign."""
    out, i = {}, 0
    while i < VARS:
        n, end = prog[i] << 8 | prog[i + 1], i + 4 + (prog[i + 2] | prog[i + 3] << 8)
        j, st, sts = i + 4, [], []
        while j < end - 1:
            c = prog[j]
            if c == 34:
                k = prog.index(b'"', j + 1)
                st.append(('str', prog[j + 1:k], j + 1))
                j = k + 1
            elif c >= 165:
                st.append(('key', TOKENS[c - 165], j))
                j += 1
            elif c < 128 and (chr(c).isdigit() or c == 46):
                while prog[j] != 14:
                    j += 1
                st.append(('num', number(prog[j + 1:j + 6]), j + 1))
                j += 6
            elif c < 128 and chr(c).isalpha():
                k = j
                while prog[j] < 128 and (chr(prog[j]).isalnum() or prog[j] == 36):
                    j += 1
                st.append(('name', prog[k:j].decode(), k))
            elif c == 58:
                sts.append(st)
                st = []
                j += 1
            elif 16 <= c <= 21:
                j += 2
            else:
                if c != 32:
                    st.append(('op', chr(c), j))
                j += 1
        sts.append(st)
        out[n] = [s for s in sts if s]
        i = end
    return out
