# Floating Point

## 10.8 Floating-Point Entry

Atari programs normally avoid floating point in inner loops. If FP is required,
use the OS floating-point package entry points rather than copying a large FP
runtime into a skill example. The practical rule is: convert once at the edge,
cache fixed-point values, and keep render/audio/game loops in integer or 8.8
fixed-point arithmetic.

OS floating-point package (Math Pack ROM, `$D800-$DFFF`; numbers are 6-byte BCD
in `FR0 $D4`, `FR1 $E0`; `INBUFF $F3/$F4` points at the ASCII buffer, `CIX $F2`
indexes it). The package uses zero page `$D2-$FF`, so it cannot coexist with code
that keeps data there, and it is gone when the OS ROM is banked out:

| Entry | Address | Function |
|---|---|---|
| `AFP` | `$D800` | ASCII at `(INBUFF),CIX` -> `FR0` |
| `FASC` | `$D8E6` | `FR0` -> ASCII at `(INBUFF)` (last char has bit 7 set) |
| `IFP` | `$D9AA` | 16-bit integer in `FR0/FR0+1` -> FP `FR0` |
| `FPI` | `$D9D2` | `FR0` -> 16-bit integer in `FR0/FR0+1` (C = 1 on error) |
| `ZFR0` | `$DA44` | `FR0 = 0` |
| `FSUB` / `FADD` | `$DA60` / `$DA66` | `FR0 = FR0 -/+ FR1` |
| `FMUL` / `FDIV` | `$DADB` / `$DB28` | `FR0 = FR0 * / FR1` |
| `FLD0R` / `FLD1R` | `$DD89` / `$DD98` | load `FR0`/`FR1` from (X=low, Y=high) |
| `FST0R` | `$DDA7` | store `FR0` to (X=low, Y=high) |
| `FMOVE` | `$DDB6` | `FR1 = FR0` |
| `EXP` / `LOG` | `$DDC0` / `$DECD` | e^FR0 / ln(FR0) |

All routines return with `C = 1` on error. Verify against the OS listing for
unusual OS versions.

---
