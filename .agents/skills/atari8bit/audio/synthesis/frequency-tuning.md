# Frequency Tuning

## 16-Bit Mode

Joined-channel pairs construct a 16-bit divider from two 8-bit registers:

```
N = AUDF_LSB + (AUDF_MSB × 256)      ; AUDF1 (LSB) + AUDF2 (MSB), or AUDF3 + AUDF4
f_out = f_clock / (2 × (N + K))
```

`K` depends on the clock path selected in AUDCTL: 1 for the 64 kHz / 15 kHz base
clocks, 4 for a single channel clocked at 1.79 MHz (AUDCTL bit 6 or 5), and 7 for
a joined pair clocked at 1.79 MHz.

A440 from a 16-bit pair at the 1.789 77 MHz clock (K = 7):

```
N = 1 789 770 / (2 × 440) − 7 = 2 027 = $07EB
AUDF1 (CH1, LSB) = $EB
AUDF2 (CH2, MSB) = $07
```

When channels are joined, the **higher-numbered** channel owns the output: `AUDC2`
(or `AUDC4`) selects distortion and volume, and the lower channel contributes only
its divider value as the low byte — leave its `AUDC` at zero.

---

## Base Clock Reference Values

NTSC:

```
CPU clock         1.789 770 MHz
POKEY base        63.921 kHz   (CPU ÷ 28)
POKEY alt         15.700 kHz   (CPU ÷ 114)
```

PAL:

```
CPU clock         1.773 447 MHz
POKEY base        63.337 kHz
POKEY alt         15.560 kHz
```

For musical pitch it is the 1.789 77 MHz value that matters when paired with 16-bit mode. For typical 8-bit game tones the 63.921 kHz (NTSC) / 63.337 kHz (PAL) base clock is sufficient and AUDF values are portable.

---

## Dual Channel Precision Tuning

A single 8-bit divider quantises pitch: with `N = AUDF + 1` the step between
neighbouring values is `1200 × log2((N+1)/N)` cents — about 7 cents at the bottom
of the range and far worse for high notes. Running the pair as a 16-bit divider at
1.79 MHz shrinks that step by roughly a factor of 256 for the same note, which
keeps the error well below one cent across the musical range, so pre-computed
tables of both `AUDF` bytes are the normal approach.

Remember to set `AUDCTL` for the pair before writing the dividers (`$50` = CH1+CH2
joined at 1.79 MHz, `$28` = CH3+CH4), and remember that both bytes must be written
for a new pitch to take effect.

---

### PDM / PCM Best Practices — Cycle-Constant Timing

Sample output must leave the CPU at exactly the same interval every time: every
path through the output routine needs the same cycle count regardless of which
branches are taken, otherwise the jitter is audible as noise or a metallic ring.

Two-channel output (two POKEY voices in volume-only mode whose levels add) is
best driven from **precomputed tables**, because the two nibbles of one sample
need different processing and recomputing them per sample costs cycles:

```asm
; Cycle-constant two-voice output (NMOS 6502, tables page-aligned,
; ptr page-aligned so (ptr),y never crosses a page inside one run)
;   LDA (ptr),Y     5   packed sample / table index
;   TAX             2
;   LDA vol_a,X     4   precomputed level for voice A, already ORed with $10
;   STA AUDC1       4
;   LDA vol_b,X     4   precomputed level for voice B, already ORed with $10
;   STA AUDC2       4
;   INY             2   (handle the page step on a cycle-balanced path)
```

The two voices have **equal weight** (their volumes simply add, 0..30), so they
do not give an "MSB + LSB" 8-bit DAC; build `vol_a`/`vol_b` from a measured
level table (Altirra/real hardware) if you want more than ~31 levels.

Hardware state for constant latency:

- `DMACTL = 0` (`SDMCTL = 0` with the OS running) — screen and PMG DMA steal cycles
  at line-dependent positions.
- `NMIEN = 0` — no DLI/VBI can delay a sample.
- If samples are clocked by a **POKEY timer IRQ**, do *not* `SEI` (that would block
  the timer IRQ itself); the IRQ entry already masks further IRQs. If samples are
  clocked by a **polling loop** (timer status, `VCOUNT`, or a counted delay), use
  `SEI` so no IRQ steals time.

A single stolen DMA cycle shifts the output edge, producing a comb-filter notch or
phase-skip that is audible as a metallic ping.

---
