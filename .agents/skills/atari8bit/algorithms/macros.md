---
name: atari8bit-macros
description: >-
  Portable 6502/65C02 standard macro library — multi-byte arithmetic, shift, logical, and memory-copy idioms. Covers _CLR16/32, _XFR16/32/32C, _ASL/LSR/ROL/ROR 16/32, _ADD16/32, _SUB16/32, _DIV16, _DIV16X, _MUL16/16X/32, _ABS16, _NOT16, _MEMFWD/_MEMCPY, and 65SC02 conditional STZ variants.
---

# 15 — 6502 Standard Macro Library

> **Scope:** Portable 6502/65C02 multi-byte arithmetic, shift, logical, and memory macros
> **Key items:** _ADD16/_SUB16/_MUL16/_DIV16, _ROL16/_LSR16/_ASL16, _MEMFWD, _XFR16, _ABS16, 65SC02 STZ conditional

This file documents the portable "6502 Standard Macro Library" entry-point macros
originally assembled into a single file. Each macro below is self-contained and
expanded inline at assembly time — no runtime call overhead.

For exact macro bodies and assembler-condition details, load
[`macros/standard-macros.asm`](macros/standard-macros.asm). Keep this overview
as the routing and usage guide; use the source file when copying or auditing a
macro implementation.

---

## 15.1 Clear (zero-fill)

Works on 16-, 24-, or 32-bit locations. The 65SC02 variant uses `STZ` (1
instruction instead of `LDA #0 / STA`).

```asm
_CLR16  MEM   ; MEM+0 = MEM+1 = 0   (STZ/STZ on 65SC02, else LDA #0 + STA/STA)
_CLR24  MEM   ; MEM+0..2 = 0
_CLR32  MEM   ; MEM+0..3 = 0
```

---

## 15.2 Transfer (word-sized copy, overlap-safe)

Copies a word/dword from `SRC` to `DST`. Direction of the byte copy is
chosen at assembly time to avoid corrupting `DST` when `SRC > DST` (the
assembly-time `.IF SRC > DST` / `.IF SRC < DST` guard). `_XFR32C` uses an
iterating loop rather than unrolling, allowing `X` to be reused.

```asm
_XFR16  SRC, DST       ; unrolled 2-byte copy  (MEM+0 then MEM+1, direction by .IF)
_XFR32  SRC, DST       ; unrolled 4-byte copy
_XFR32C SRC, DST       ; looped, X=0..3 then $FF on exit (fails if SRC/DST overlap)
```

---

## 15.3 Bitwise Logical (16-bit and 32-bit)

Operate on 16-bit (`_VLA+0/+1`) or 32-bit (`+0…+3`) memory locations. The
identity-operand case (`VLA == VLB`) collapses to a faster transfer (`_XFR16`,
`_XFR32`).

| Macro | Operation | Clobbers |
|-------|-----------|----------|
| `_NOT16/32` | bitwise NOT | A |
| `_ORA16/32` | bitwise OR  | A |
| `_AND16/32` | bitwise AND | A |
| `_EOR16/32` | bitwise XOR | A |

Iterative C variants (`_NOT32C`, `_ORA32C`, `_AND32C`, `_EOR32C`) use
`LDX #3` / `DEX / BPL` loops; `_ORA16I`, `_AND16I`, `_EOR16I` accept an
immediate constant via `.LO NUM` / `.HI NUM`.

---

## 15.4 Shift and Rotate (16-bit and 32-bit)

When `SRC == RES` the macro emits direct in-memory `ROL`/`ROR`/`ASL`/`LSR`
sequences. Otherwise the accumulator is used as the intermediate.

| Macro | 16 / 32 | Direction |
|-------|---------|-----------|
| `_ASL16` | `ASL + ROL` carry-chain | left |
| `_ASL32` | four carry-chained loops | left |
| `_LSR16` | `LSR + ROR` carry-chain | right |
| `_LSR32` | four carry-chained loops | right |
| `_ROL16` | `ROL` on low, `ROL` on high | left through carry |
| `_ROL32` | four `ROL` carry-chained | left through carry |
| `_ROR16` | `ROR` on high, `ROR` on low | right through carry |
| `_ROR32` | four `ROR` carry-chained | right through carry |
| `_RSHIFT16` | signed arithmetic shift right (sign-extend) | right |

**Signed arithmetic right-shift** (`_RSHIFT16`) preserves sign by copying the
MSB into carry first then rotating: `LDA MSB / ASL / ROR MSB / ROR LSB`.

Accumulator addressing must be written as the bare mnemonic (`ASL`, `LSR`,
`ROL`, `ROR`) or `ASL @`: MADS rejects an explicit accumulator operand with
*Undeclared label A*.

```asm
; ---- 16-bit ASL (accumulator as intermediate) ----
_ASL16  .MACRO VLA,RES
        LDA :VLA+0
        ASL
        STA :RES+0
        LDA :VLA+1
        ROL
        STA :RES+1
        .ENDM

; ---- 16-bit LSR (same pattern, reversed) ----
_LSR16  .MACRO VLA,RES
        LDA :VLA+1
        LSR
        STA :RES+1
        LDA :VLA+0
        ROR
        STA :RES+0
        .ENDM
```

---

## 15.5 Arithmetic — Add, Subtract, Negate

```asm
_ADD16  VLA, VLB, RES    ; RES = VLA + VLB    (CLC; LDA/ADC/STA, then the high byte)
_ADD32  VLA, VLB, RES    ; RES = VLA + VLB    (32-bit carry chain)
_SUB16  VLA, VLB, RES    ; RES = VLA - VLB    (SEC; LDA/SBC/STA + hi byte)
_SUB32  VLA, VLB, RES    ; RES = VLA - VLB    (32-bit)
_NEG16  VLA, RES         ; RES = -VLA         (two's-complement)
_NEG32  VLA, RES         ; RES = -VLA         (two's-complement 32-bit)
_ABS16  VLA, RES         ; RES = |VLA|        (BIT test; negate if negative)
_ABS32  VLA, RES         ; RES = |VLA|        (32-bit)
```

65SC02 `BRA` shortens the `_ABS16` identity branch; on plain 6502 `JMP` must
be used because there is no `BRA`.

**Signed 24/16 add** (`_ADDu24_s16`): high-byte sign-test (`BPL positive /
DEC high + 1`) then standard 16-bit add; zero page toolchain (`_ADD16_8`,
`_ADD24_8`) extend the pattern upward.

---

## 15.6 Multiply (shift-add)

Generic unrolled shift-add multiply. Operand `VLA` is destroyed.

```asm
_MUL16  VLA, VLB, RES   ; 16-bit result:  X=$FF on exit; LDX #15 (16 iterations)
_MUL16X VLA, VLB, RES   ; 32-bit product of two 16-bit values in RES; X=$FF; 16 iterations
_MUL32  VLA, VLB, RES   ; 32-bit result:  X=$FF; LDX #31 (32 iterations)
_MUL16I VLA, NUM, RES   ; multiply VLA by compile-time constant NUM (folded shifts)
```

`_MUL16I` emits only `_XFR16 VLA,RES` for `NUM == 1`; for other constants it
clears `RES` and decomposes `NUM` into power-of-two shifts plus additions at
assembly time. For `NUM == 0`, the recursive helper emits no additions after
the initial clear.

---

## 15.7 Divide (shift-subtract)

```asm
_DIV16  VLA, VLB, QUO, REM   ; 16-bit / 16-bit: QUO=(VLA/VLB), REM=VLA mod VLB
_DIV16X VLA, VLB, QUO, REM   ; 32-bit / 16-bit quotient (same pattern, 32 shifts)
_DIV32  VLA, VLB, QUO, REM   ; 32-bit / 32-bit: QUO=(VLA/VLB), REM=VLA mod VLB
```

All three variants shift the dividend left, tentatively subtract the divisor,
and conditionally commit a quotient bit. VLB (divisor) must be zero page or
absolute; VLA (dividend) is destroyed during the loop.

**Range limits (verified in a 6502 emulator):** `_DIV16` and `_DIV32` gave
correct results for all tested operands (including divisors with the top bit
set). `_DIV16X` (32/16) keeps only a 16-bit remainder and drops the bit shifted
out of it, so it is correct only when the divisor is `< $8000` **and** the
quotient fits in 16 bits — with divisors `>= $8000` most results were wrong.
Division by zero is not trapped (`_DIV16` returns quotient `$FFFF`, remainder =
dividend).

---

## 15.8 Comparison

```asm
_CMP16  VLA, VLB    ; MSB-first byte compare; N/Z set as for CMP, early exit on mismatch
_CMP32  VLA, VLB    ; four-byte MSB-to-LSB compare
```

`_CMP16` is used internally by `_MEMCPY` to decide copy direction.

---

## 15.9 Memory Block Copy

```asm
_MEMFWD  SRC, DST, LEN    ; forward copy  SRC,DST,LEN destroyed
_MEMCPY  SRC, DST, LEN    ; direction chosen by _CMP16: forward if SRC<DST, reverse if SRC>=DST
```

`_MEMFWD` handles multi-page blocks by comparing `LEN+1` against zero (page
count), then zero-indexing the inner byte loop with `(SRC),Y`. `_MEMCPY`
tests `_CMP16 SRC,DST` and copies forward while `SRC < DST`; otherwise it uses
the backward `_MEMREV` variant, so overlapping blocks stay intact.

`SRC` and `DST` must be zero-page locations holding the source/destination
pointers (`(SRC),Y` is the only indexed-indirect mode), and `LEN` is a 16-bit
memory location.

---

## 15.10 Constant Set (CONST)

```asm
_SET16I  NUM, DST    ; DST = NUM  (zero for NUM=0 uses _CLR16, otherwise two STA bytes)
```

For `NUM == 0`, `_SET16I` delegates to `_CLR16`; on 65SC02 that uses `STZ`
instead of `LDA #0` / `STA`.

---

---

## 15.11 Range Clamp and Animation Helpers

The standard macro library does not require a separate interpolation primitive:
build fixed-point lerp from `_SUB16`, `_MUL16I` or an 8×8 table multiply, shift
right by the fractional width, then `_ADD16` the base value. Keep that sequence
local to the caller because temp-register and table choices dominate speed.

### Clamp 16-bit (local pattern, not part of the library)

```
val < min  ->  min
val > max  ->  max
otherwise  ->  val
```

There is no `_CLAMP16` in `standard-macros.asm`; if you need one, use the
version below (unsigned; requires `VLMIN <= VLMAX`; `RES` may equal `VLA`).
Inline macros must use local labels (`\?` in this library) and must not
contain `RTS`. Verified with MADS + a 6502 emulator on 3000 random cases,
including the bounds and bound±1:

```asm
_CLAMP16 .MACRO VLA,VLMIN,VLMAX,RES
       LDA :VLA              ; C = (VLA >= VLMAX), 16-bit unsigned
       CMP :VLMAX
       LDA :VLA+1
       SBC :VLMAX+1
       BCC _BELOW\?
       _XFR16 :VLMAX,:RES    ; VLA >= VLMAX -> VLMAX
       JMP _DONE\?
_BELOW\? LDA :VLA              ; C = (VLA >= VLMIN)
       CMP :VLMIN
       LDA :VLA+1
       SBC :VLMIN+1
       BCS _KEEP\?
       _XFR16 :VLMIN,:RES    ; VLA < VLMIN -> VLMIN
       JMP _DONE\?
_KEEP\? _XFR16 :VLA,:RES
_DONE\? EQU *
       .ENDM
```

For sine/cosine table generation and squared-distance helpers, use
`algorithms/math.md`; keep those tables outside this generic macro library.

---


## See also

- [`macros/standard-macros.asm`](macros/standard-macros.asm) for the complete source library, including helper macros such as `__MUL16I`.
- `.STRUCT/.PROC` macros in the MADS assembler skill — higher-level grouping built on the same `.MACRO/.ENDM` construct
- The math-routines skill for `_MUL16` / `_DIV16` notes (signed variants and self-modifying optimisations)
- `algorithms/optimization.md` and `algorithms/bit-ops.md` for synthetic-instruction idioms worth wrapping as local macros.
