; ==============================================================================
; ZEROPAGE.ASM — Zero Page Equates ($80-$FF)
; User application area on Atari 8-bit XL/XE
; ==============================================================================

PTR_SRC     = $80       ; 16-bit pointer: source address (e.g. text)
PTR_DST     = $82       ; 16-bit pointer: destination address (e.g. VRAM)
ZP_TMP      = $84       ; 8-bit temporary scratchpad
PTR_BLK     = $86       ; 16-bit pointer: collision flags buffer address
PTR_COLL    = $88       ; 16-bit pointer: object collision tiles lookup

; Dragon pixel collision (VBI only; the main loop must not use these)
PTR_GLYPH7  = $8A       ; 16-bit pointer: glyph shown in VRAM column 7
PTR_GLYPH8  = $8C       ; 16-bit pointer: glyph shown in VRAM column 8
PTR_GLYPH9  = $8E       ; 16-bit pointer: glyph shown in VRAM column 9

; Fire colors (DLI only)
FIRE_LINES  = $90       ; Scanlines left in the current part of the flame kernel
