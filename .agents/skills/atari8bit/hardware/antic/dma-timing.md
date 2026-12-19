# Dma Timing

## 3.1  ANTIC Architecture, DMA & Timing

### Clock tree

| item | NTSC | PAL |
|---|---|---|
| Master crystal | 14.318 18 MHz | 14.187 57 MHz |
| Machine clock (CPU) | 14.318 18 ÷ 8 = **1.789 773 MHz** | 14.187 57 ÷ 8 = **1.773 447 MHz** |
| Color clock (pixel unit) | 3.579 545 MHz (= 2 × CPU) | 3.546 894 MHz (= 2 × CPU; the 4.43 MHz PAL subcarrier is generated separately) |
| Cycles / scan line | **114** | **114** |
| Scan lines / frame | 262 (NTSC) | 312 (PAL) |
| Frame rate | 59.922 71 Hz | 49.860 74 Hz |

### Playfield widths (`DMACTL` bits 0–1)

| Width | Color clocks | Bytes/line (text or normal-width bitmap fetch) | Use |
|---|---|---|---|
| Narrow | 128 | 32 | Saves DMA |
| Normal | 160 | 40 | Default |
| Wide | 192 | 48 | Overscan / wide playfield |

### DMA overview

ANTIC steals 6502 bus cycles for several jobs:

- display-list fetches,
- screen-memory fetches,
- character-glyph fetches in character modes,
- player/missile DMA when enabled,
- DRAM refresh.

Practical consequences:

- Character modes are heaviest on the **first scan line of a mode line**, when
  ANTIC must fetch both screen codes and character data.
- Enabling **HSCROL** makes ANTIC fetch one playfield width larger for narrow
  and normal screens to provide the scroll buffer.
- Enabling **player DMA** also consumes the missile-DMA time slot, even if you
  are not using missiles visibly.
- Cycle budgets vary by mode, width, scrolling, and PMG DMA, so for exact
  split timing use `WSYNC` and test on real hardware or a cycle-accurate
  emulator.

### Memory refresh

Classic ANTIC references document **9 DRAM refresh cycles per scan line**.
These refresh slots are part of ANTIC's normal DMA budget and therefore reduce
CPU time available on each line.

### Bus and video landmarks

| Event | Meaning |
|---|---|
| Scan line length | 114 CPU cycles = 228 color clocks |
| `HSCROL` unit | 1 color clock |
| Visible playfield widths | 128 / 160 / 192 color clocks |
| `WSYNC` | CPU pauses until the end of the current scan line |

Display-list instructions cost one DMA fetch per byte. `LMS` and `JMP/JVB`
instructions therefore consume three display-list bytes instead of one.

### Per-scanline CPU budget (what is left for the 6502)

A scan line is 114 CPU cycles, but the CPU only executes in the slots ANTIC does
not steal:

| Job | Bytes / line | Notes |
|---|---|---|
| DRAM refresh | 9 | every scan line |
| PMG (players + missiles) | 5 (1 missile + 4 player bytes) | every scan line when `DMACTL` bits 2-3 are set, in both single- and double-line resolution (missile-only DMA = 1) |
| Display-list fetch | 1..3 | every line; `LMS`/`JMP`/`JVB` cost 3 |
| Playfield fetch | 32 / 40 / 48 (narrow / normal / wide) for 40-byte modes; 16 / 20 / 24 for 20-byte modes; 8 / 10 / 12 for 10-byte modes | only on the mode line's first scanline (HSCROL on narrow/normal fetches one width larger) |
| Character glyph fetch | 40 (40-col) / 20 (20-col) per scanline | text modes; screen codes add the same amount on the first scanline |

Example - Mode D (160x96, 2 scanlines/line), normal width, `SDMCTL = $3E` (PAL):

| Scanline | Stolen | Usable CPU cycles |
|---|---|---|
| Mode-line first scanline (playfield fetch) | 9 + 5 + 40 + 1 = 55 (+2 with LMS) | ~57-59 |
| Mode-line repeat scanline | 9 + 5 = 14 | ~100 |

A DLI that fires on the *last* scanline of its trigger line only gets the
remainder of that scanline: ~70 usable cycles on a DMA-light repeat scanline,
~57 on a DMA-heavy fetch scanline (see `dli-wsync.md` §3.9). Measured on a
Mode D + PMG kernel: a 55-cycle setup phase fits, the same phase grown to 79
cycles slips the whole kernel one scanline.

**Rule:** with playfield + PMG DMA active, keep one DLI phase at <= ~55 CPU
cycles, and verify cycle-sensitive splits on hardware or a cycle-accurate
emulator.
