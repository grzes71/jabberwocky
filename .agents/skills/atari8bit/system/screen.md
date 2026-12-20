---
name: atari8bit-crt-editor
description: >-
  Atari 8-bit ATASCII screen-code table, CIO GET/PUT/PRINT via CIOV, key scancodes, number-base on-screen rendering.
---

# 08 — CRT Editor & Screen I/O

> **Scope:** ATASCII screen codes, CIO GET/PUT/PRINT, key scancodes, number-base conversion on screen
> **Key items:** ATASCII $1B/$9B/$7D/$7E/$7F; CIOV $E456; IOCB $0340; KBCODE; hex_lookup table

> **MADS string quoting:** `'ABC'` emits ATASCII, `"ABC"` emits internal (screen) codes.
> Use single quotes for text sent through CIO and double quotes for bytes stored
> directly in screen memory.

## Quick-lookup

| Need | See § |
|---|---|
| ATASCII screen codes table | §8.1 |
| IOCB table + CIO GET/PUT/PRINT boilerplate | §8.2 |
| RAW key scancode read (CH/KBCODE → ATASCII) | §8.3 |
| Binary-to-hex digit lookup | §8.4 |
| 16-bit decimal-to-screen with EOL $9B | §8.4 |

## 8.1 ATASCII Screen Code Table

ATASCII has 128 code points ($00–$7F); the values $80–$FF are the same glyphs in inverse video. The byte stored in screen RAM is an internal (screen) code, not ATASCII — the `E:` handler translates ATASCII on output with the mapping below.

**ATASCII to Screen Code Mapping:**

| ATASCII | Screen Codes |
|---|---|
| `$00..$1F` | `$40..$5F` |
| `$20..$5F` | `$00..$3F` |
| `$60..$7F` | `$60..$7F` |
| `$80..$9F` | `$C0..$DF` |
| `$A0..$DF` | `$80..$BF` |
| `$E0..$FF` | `$E0..$FF` |

**Control Characters (16 codes):**

| Code | Dec | Name | Behaviour |
|------|-----|------|-----------|
| `$1B` | 27 | ESCAPE | Disables interpretation of control characters (except EOL). Next char is printed raw. |
| `$1C` | 28 | CURSOR UP | Move cursor up. Wraps to bottom if at top. |
| `$1D` | 29 | CURSOR DOWN | Move cursor down. Wraps to top if at bottom. |
| `$1E` | 30 | CURSOR LEFT | Move cursor left. Wraps to right if at left edge. |
| `$1F` | 31 | CURSOR RIGHT | Move cursor right. Wraps to left if at right edge. |
| `$7D` | 125 | CLEAR | Clears screen and homes cursor to top-left. |
| `$7E` | 126 | BACKSPACE | Deletes char to the left of cursor and moves cursor left. |
| `$7F` | 127 | TAB | Moves cursor to next tab stop. |
| `$9B` | 155 | END OF LINE | Moves cursor to the start of the next line. |
| `$9C` | 156 | DELETE LINE | Deletes current logical line. Text below moves up. |
| `$9D` | 157 | INSERT LINE | Inserts blank line at cursor. Lines below move down. |
| `$9E` | 158 | CLEAR TAB | Clears tab stop at current cursor position. |
| `$9F` | 159 | SET TAB | Sets tab stop at current cursor position. |
| `$FD` | 253 | BELL | Generates a beep sound. |
| `$FE` | 254 | DELETE CHAR | Deletes char at cursor. Text to the right moves left. |
| `$FF` | 255 | INSERT CHAR | Inserts space at cursor. Text to the right moves right. |

**ANTIC encoding:** In ANTIC modes 2-5 the low 7 bits of the screen byte index a 128-glyph set and bit 7 means inverse (modes 2/3, via `CHACTL`) or selects `COLPF3` instead of `COLPF2` for `11` pixel pairs (modes 4/5). In modes 6/7 only the low 6 bits index a 64-glyph set and the top 2 bits select the colour. GTIA modes and the bitmap modes (Graphics 8/9/+) are different; see ANTIC display processor.

---

## 8.2 Keyboard & CRT Editor I/O (CIO)

CIO channels on XL/XE run through the IOCB table at `$0340` (IOCB0 starts at `$0340`, 16 bytes per channel; IOCB7 ends at `$03BF`). The OS opens `E:` (keyboard + screen editor, i.e. the `K:`/`E:` pair) on IOCB 0 at boot, so IOCB 0 needs no OPEN before reading keys or writing characters.

```asm
; --- CIO GET — read one character (E: is already open on IOCB #0) ---
        ldx    #$00               ; IOCB #0 = E: (keyboard/screen editor)
        lda    #$07               ; $07 = CIO GET CHARACTERS
        sta    $0342,x            ; ICCOM — command byte
        lda    #<char
        sta    $0344,x            ; ICBAL — buffer address low
        lda    #>char
        sta    $0345,x            ; ICBAH
        lda    #1
        sta    $0348,x            ; ICBLL — buffer length (1 byte)
        lda    #0
        sta    $0349,x            ; ICBLH
        jsr    CIOV               ; $E456 (XL/XE)
        bmi    ?err               ; negative = error
        lda    char               ; A = key in ATASCII

; --- CIO PUT — write one character to the screen (IOCB #0) ---
        lda    #$0B               ; $0B = CIO PUT CHARACTERS
        sta    $0342,x
        lda    #<char
        sta    $0344,x
        lda    #>char
        sta    $0345,x
        lda    #1
        sta    $0348,x
        lda    #0
        sta    $0349,x
        jsr    CIOV

; --- CIO PRINT — write a whole string plus EOL to the screen (IOCB #0) ---
        lda    #$0B               ; $0B = CIO PUT CHARACTERS
        sta    $0342,x
        lda    #<msg
        sta    $0344,x
        lda    #>msg
        sta    $0345,x
        lda    #<(msg_end-msg)    ; string length including the EOL
        sta    $0348,x            ; (MADS: < and > bind tighter than -)
        lda    #>(msg_end-msg)
        sta    $0349,x
        jsr    CIOV
        ...
msg     .byte  'HELLO WORLD!',$9B   ; single quotes = ATASCII

msg_end
```

**IOCB table (offsets from base `$0340 + N*16`):**

| Offset | Field | Notes |
|--------|-------|-------|
| `+0` | ICHID — handler index | `$FF` = channel free/closed |
| `+1` | ICDNO — device/unit number | e.g. unit 1 for D1: |
| `+2` | ICCOM — command | Write the verb here before CIOV |
| `+3` | ICSTA — status | Status of the last operation |
| `+4`/`+5` | ICBAL/ICBAH — buffer address | Where the character / data is stored |
| `+6`/`+7` | ICPTL/ICPTH | Handler's put-byte vector (set up by CIO) |
| `+8`/`+9` | ICBLL/ICBLH — buffer length | Byte count for GET/PUT |
| `+$A` | ICAX1 | Auxiliary 1 (the OPEN mode) |
| `+$B` | ICAX2 | Auxiliary 2 |

`CIOV` at `$E456` dispatches the command in `ICCOM` (`IOCB+2`): GET RECORD `$05` reads up to the next EOL into the buffer, GET CHARACTERS `$07` reads exactly the requested byte count.

---

## 8.3 Key Scancodes

POKEY latches the keyboard-matrix scan code from `KBCODE` ($D209), and the OS keyboard IRQ copies it to `CH` ($02FC) — that copy is what the `K:`/`E:` handlers translate into ATASCII via the key table. Raw scan codes are therefore only needed when bypassing CIO (full table in `system/input.md`):

```asm
        ; Raw key-code decode (no CIO)
        lda CH                  ; $02FC — scan code copied from KBCODE by the IRQ
        cmp #$FF                ; $FF = no key pending
        beq @no_key
        ldx #$FF
        stx CH                  ; consume the key, or it is seen again
        and #$3F                ; strip modifiers (bit 6 = SHIFT, bit 7 = CTRL)
        ; now A = base scancode 0-63; translate via the OS key table
```

---

## 8.4 Number Base On Screen

### Binary-to-hex digit

Convert the low nibble in A to a hex ATASCII digit. For direct screen-RAM writes subtract `$20` to get the internal code (`'A'` = $41 ATASCII → $21 internal); for output through CIO PUT use the ATASCII value as it is:

```asm
hex_lookup
        .byte  '0123456789ABCDEF'   ; ATASCII ("..." would give internal codes)
to_ascii_hex
        and    #$0F             ; isolate nibble
        tax
        lda    hex_lookup,x     ; A = ATASCII '0'-'F'
        rts
```

### Decimal to screen (16-bit unsigned, right-aligned)

Result written to a 6-byte RAM buffer (5 right-aligned digits + EOL ATASCII `$9B`) that is then handed to CIO PUT. The divide-by-10 step is inlined (16/8 restoring division), so the routine is self-contained (verified in an emulator for values across `0..65535`):

```asm
; in : num (zero-page word) = 16-bit unsigned value (destroyed)
; out: buffer = 5 right-aligned ATASCII digits (leading spaces) + EOL ($9B)
; uses: A, X, Y
dec_to_screen
        ldx #4                  ; least significant digit position
?digit  lda #0                  ; A = running remainder
        ldy #16
?bit    asl num                 ; num = num / 10, A = num % 10
        rol num+1
        rol
        cmp #10
        bcc ?skip
        sbc #10                 ; C = 1 here
        inc num                 ; set quotient bit (bit 0 is 0 after ASL)
?skip   dey
        bne ?bit
        ora #'0'                ; digit -> ATASCII
        sta buffer,x
        dex
        bmi ?done
        lda num
        ora num+1
        bne ?digit              ; more significant digits left
        lda #' '
?pad    sta buffer,x            ; leading spaces
        dex
        bpl ?pad
?done   lda #$9B                ; EOL
        sta buffer+5
        rts

buffer  .ds 6                   ; 5 digits + EOL, printed through CIO PUT
```

### Routine reference

Other division routines (8/8 restoring division, constant `/3`, `/5`, `/10`): `algorithms/math/division.md`.

---

*Earlier coverage in this file:*
*ATASCII table §8.1; CIO GET/PUT/PRINT §8.2; scancodes §8.3; number base conversion §8.4.*
