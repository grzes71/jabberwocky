; ==============================================================================
; ENGINE/FLAME_COLLISION.ASM — Dragon Fire Object Collision & Destruction
; Target: Atari 800XL / 65XE (MOS 6502, MADS syntax)
;
; Hierarchical Multi-Tier Collision Detection:
;   Tier 1: Hardware GTIA missile collision gatekeeper (flame_m_pf) & fire_state ($O(1)$, < 10 cycles)
;   Tier 2: Flame VRAM AABB bounding box calculation ($O(1)$, ~25 cycles)
;   Tier 3: Active screen resolution & row-pruned object checks (~10 cycles / obj)
;   Tier 4: VRAM erasure of destroyed object instances ($W \times H$ cells set to $00)
; ==============================================================================

FLAME_COL_MIN           = 10            ; Mode 5 char column at dragon_x (64) + 8 color clocks

; Maximum VRAM column reached by flame per fire animation frame (0..7)
flame_col_max_tbl
    dta 11, 12, 13, 15, 16, 17, 18, 18

; Destroyed-object flags (screen_obj_destroyed, allocated in main.asm next to the staging
; buffers): 8 bytes (64 objects) per screen, for up to 64 screens
MAX_WORLD_SCREENS       = 64
SCREEN_DESTROYED_SIZE   = MAX_WORLD_SCREENS * 8

; Byte offset of a screen's flags within its 256-byte page (page 0: screens 0..31, page 1: 32..63)
screen_destroyed_offsets
    :MAX_WORLD_SCREENS dta <(# * 8)

; Single-bit bitmask lookup table (0..7)
fc_bit_mask_tbl
    dta $01, $02, $04, $08, $10, $20, $40, $80

; VRAM Mode 5 row start address lookup table (11 rows of 96 bytes each for mirror ring buffer)
vram_row_offsets_lo
    dta <(GAME_ACTION_VRAM + 0 * 96)
    dta <(GAME_ACTION_VRAM + 1 * 96)
    dta <(GAME_ACTION_VRAM + 2 * 96)
    dta <(GAME_ACTION_VRAM + 3 * 96)
    dta <(GAME_ACTION_VRAM + 4 * 96)
    dta <(GAME_ACTION_VRAM + 5 * 96)
    dta <(GAME_ACTION_VRAM + 6 * 96)
    dta <(GAME_ACTION_VRAM + 7 * 96)
    dta <(GAME_ACTION_VRAM + 8 * 96)
    dta <(GAME_ACTION_VRAM + 9 * 96)
    dta <(GAME_ACTION_VRAM + 10 * 96)

vram_row_offsets_hi
    dta >(GAME_ACTION_VRAM + 0 * 96)
    dta >(GAME_ACTION_VRAM + 1 * 96)
    dta >(GAME_ACTION_VRAM + 2 * 96)
    dta >(GAME_ACTION_VRAM + 3 * 96)
    dta >(GAME_ACTION_VRAM + 4 * 96)
    dta >(GAME_ACTION_VRAM + 5 * 96)
    dta >(GAME_ACTION_VRAM + 6 * 96)
    dta >(GAME_ACTION_VRAM + 7 * 96)
    dta >(GAME_ACTION_VRAM + 8 * 96)
    dta >(GAME_ACTION_VRAM + 9 * 96)
    dta >(GAME_ACTION_VRAM + 10 * 96)

; Screen 40-column row start offset lookup table (11 rows of 40 bytes each)
screen40_row_offsets_lo
    dta <(0 * 40), <(1 * 40), <(2 * 40), <(3 * 40), <(4 * 40), <(5 * 40)
    dta <(6 * 40), <(7 * 40), <(8 * 40), <(9 * 40), <(10 * 40)

screen40_row_offsets_hi
    dta >(0 * 40), >(1 * 40), >(2 * 40), >(3 * 40), >(4 * 40), >(5 * 40)
    dta >(6 * 40), >(7 * 40), >(8 * 40), >(9 * 40), >(10 * 40)

; ==============================================================================
; DATA STORAGE (High RAM)
; ==============================================================================
flame_m_pf              dta 0           ; Latched M0PF..M3PF from DLI 3 (action area)

; Spatial grid for dragon collision: 11 rows of flags per VRAM column. Must stay contiguous.
; Column 6 is the column that has just scrolled off column 7 (see dc_shown_coarse).
blocking_col6           :11 dta 0       ; Mode 5 blocking flags for VRAM col 6 (11 rows)
blocking_col7           :11 dta 0       ; Mode 5 blocking flags for VRAM col 7 (11 rows)
blocking_col8           :11 dta 0       ; Mode 5 blocking flags for VRAM col 8 (11 rows)
blocking_col9           :11 dta 0       ; Mode 5 blocking flags for VRAM col 9 (11 rows)

dragon_stream_screen    dta 0           ; Screen index currently feeding dragon stream
dragon_stream_col       dta 0           ; Next column in screen to stream into blocking_col9
dragon_stream_ptr       dta a(0)        ; Pointer to blocking buffer of current screen

; Local calculation variables
fc_flame_row_min        dta 0
fc_flame_row_max        dta 0
fc_flame_row_max_p1     dta 0
fc_flame_col_max        dta 0
fc_flame_col_max_p1     dta 0

dc_dragon_row_min       dta 0
dc_dragon_row_max_p1    dta 0
dc_shown_hscrol         dta 0           ; HSCROL of the frame that latched dragon_p0pf
dc_shown_coarse         dta 0           ; 1 = that frame was still one column behind the VRAM ring
dc_shown_ring           dta 0           ; Ring column offset of that frame
dc_row                  dta 0           ; Row being pixel-tested
dc_cell                 dta 0           ; Index of that row in blocking_col6 (or col 7 if not behind)
dc_scanline             dta 0           ; Player 0 buffer index of the current glyph line
dc_mask_hi              dta 0           ; Sprite pixels over columns 7 (bits 7..4) and 8 (3..0)
dc_mask_lo              dta 0           ; Sprite pixels over column 9 (bits 7..4)

fc_screen_id            dta 0
fc_vram_col0            dta 0
fc_obj_total            dta 0
fc_obj_idx              dta 0
fc_cur_packed_xy        dta 0
fc_cur_obj_x            dta 0
fc_cur_obj_y            dta 0
fc_cur_obj_w            dta 0
fc_cur_obj_h            dta 0
fc_cur_vram_x           dta 0

fc_erase_r              dta 0
fc_erase_c              dta 0
fc_sec_idx              dta 0
fc_tile_offset          dta 0
fc_base_ptr             dta a(0)
fc_buf_vram             dta a(0)
fc_buf_blk              dta a(0)
fc_cur_obj_flags        dta 0
fc_cur_obj_code         dta 0
fc_cur_dy               dta 0
fc_cur_r                dta 0
fc_dx7                  dta 0
fc_dx8                  dta 0
fc_dx9                  dta 0
fc_has_col7             dta 0
fc_has_col8             dta 0
fc_has_col9             dta 0
fc_secret_collected     dta 0
fc_cur_row_idx          dta 0
fc_chk_r                dta 0
fc_chk_r_end            dta 0
fc_chk_c                dta 0
fc_chk_c_start          dta 0
fc_chk_c_end            dta 0
fc_erase_row_idx        dta 0
fc_energy_cnt           dta 0

; ==============================================================================
; fc_calc_tile_offset
; Computes tile offset: Y = dy * fc_cur_obj_w + dx
; Input:
;   A = dy (0..10)
;   X = dx (0..39)
;   fc_cur_obj_w (1..40)
; Output:
;   Y = dy * width + dx
; Clobbers:
;   A, Y
; ==============================================================================
.proc fc_calc_tile_offset
    tay
    txa
    cpy #0
    beq @done
@mul_loop
    clc
    adc fc_cur_obj_w
    dey
    bne @mul_loop
@done
    tay
    rts
.endp

; ==============================================================================
; init_flame_collision
; Clears hardware latches and all destroyed object bitmasks
; ==============================================================================
.proc init_flame_collision
    lda #0
    sta flame_m_pf
    ldx #0
@clr_loop
    sta screen_obj_destroyed,x
    sta screen_obj_destroyed + 256,x
    inx
    bne @clr_loop
    rts
.endp

; ==============================================================================
; locate_obj_destroyed_bit
; Input:  X = screen index (0..63), A = object index (0..63)
; Output: X = byte offset within page, Y = bit index (0..7),
;         Carry = page of screen_obj_destroyed (0 or 1)
; Uses registers only: called from both the main loop (bake_screen) and the VBI.
; ==============================================================================
.proc locate_obj_destroyed_bit
    pha
    lsr
    lsr
    lsr
    clc
    adc screen_destroyed_offsets,x
    cpx #32                     ; Carry SET for screens 32..63
    tax
    pla
    and #$07
    tay
    rts
.endp

; ==============================================================================
; is_obj_destroyed
; Input:  X = screen index, A = object index
; Output: Z clear (BNE) = object destroyed / collected, Z set (BEQ) = object alive
; Clobbers: A, X, Y
; ==============================================================================
.proc is_obj_destroyed
    jsr locate_obj_destroyed_bit
    lda fc_bit_mask_tbl,y
    bcs @page1
    and screen_obj_destroyed,x
    rts
@page1
    and screen_obj_destroyed + 256,x
    rts
.endp

; ==============================================================================
; mark_obj_destroyed
; Sets the destroyed flag of object fc_obj_idx on screen fc_screen_id.
; Clobbers: A, X, Y
; ==============================================================================
.proc mark_obj_destroyed
    ldx fc_screen_id
    lda fc_obj_idx
    jsr locate_obj_destroyed_bit
    lda fc_bit_mask_tbl,y
    bcs @page1
    ora screen_obj_destroyed,x
    sta screen_obj_destroyed,x
    rts
@page1
    ora screen_obj_destroyed + 256,x
    sta screen_obj_destroyed + 256,x
    rts
.endp

; ==============================================================================
; check_flame_object_collision
; Primary frame entry point. Called from vblank_game.
; ==============================================================================
.proc check_flame_object_collision
    ; --------------------------------------------------------------------------
    ; TIER 1: Hardware & State Gatekeeper ($O(1)$, ~10 cycles)
    ; --------------------------------------------------------------------------
    lda fire_state
    bne @fire_is_on
    lda #0
    sta flame_m_pf
    rts

@fire_is_on
    lda flame_m_pf
    bne @got_hardware_hit
    rts

@got_hardware_hit
    ; Reset latch now that we are processing it
    lda #0
    sta flame_m_pf

    ; Preserve ZP pointers on stack
    lda PTR_SRC
    pha
    lda PTR_SRC+1
    pha
    lda PTR_DST
    pha
    lda PTR_DST+1
    pha
    lda PTR_BLK
    pha
    lda PTR_BLK+1
    pha
    lda PTR_COLL
    pha
    lda PTR_COLL+1
    pha

    ; --------------------------------------------------------------------------
    ; TIER 2: Calculate Flame Bounding Box in VRAM Coordinates
    ; --------------------------------------------------------------------------
    ; Flame columns: min = 10, max = flame_col_max_tbl[fire_frame]
    ldx fire_frame
    cpx #8
    bcc @frame_ok
    ldx #7
@frame_ok
    lda flame_col_max_tbl,x
    sta fc_flame_col_max
    clc
    adc #1
    sta fc_flame_col_max_p1

    ; Flame rows:
    ; Flame covers scanlines dragon_y + 10 .. dragon_y + 16 (7 scanlines).
    ; rel_start = dragon_y + 10 - ACTION_TOP_SCANLINE
    ; rel_end   = dragon_y + 16 - ACTION_TOP_SCANLINE
    ; row = rel / 16 (4 right shifts)
    lda dragon_y
    sec
    sbc #ACTION_TOP_SCANLINE - 10
    bcs @rel_start_pos
    lda #0
@rel_start_pos
    lsr
    lsr
    lsr
    lsr
    sta fc_flame_row_min

    lda dragon_y
    sec
    sbc #ACTION_TOP_SCANLINE - 16
    bcs @rel_end_pos
    lda #0
@rel_end_pos
    lsr
    lsr
    lsr
    lsr
    cmp #11
    bcc @row_max_ok
    lda #10
@row_max_ok
    sta fc_flame_row_max
    clc
    adc #1
    sta fc_flame_row_max_p1

    ; --------------------------------------------------------------------------
    ; TIER 3: Check Active Screens
    ; --------------------------------------------------------------------------
    ; Fetch labyrinth screen list pointer for current_level_idx
    ldx current_level_idx
    lda labyrinths_screens_lo,x
    sta PTR_SRC
    lda labyrinths_screens_hi,x
    sta PTR_SRC+1

    ; 1. Left Screen: exists if level_screen_pos > 0
    lda level_screen_pos
    beq @skip_left_screen

    lda level_tail_cols
    beq @normal_flame_left

    ; Tail mode: screen level_screen_pos - 1 scrolls through tail (48..0)
    ; Rightmost col 39 passes flame (col 10) when level_tail_cols < 11
    cmp #11
    bcc @skip_left_screen
    sec
    sbc #40
    sta fc_vram_col0
    jmp @flame_left_screen_ready

@normal_flame_left
    ; If incoming_col_idx >= 38, left screen has scrolled completely past flame (col 9 < 10)
    lda incoming_col_idx
    cmp #38
    bcs @skip_left_screen

    ; Left screen col 0 in VRAM: 8 - incoming_col_idx
    lda #8
    sec
    sbc incoming_col_idx
    sta fc_vram_col0

@flame_left_screen_ready
    ; Left screen index = level_screen_pos - 1
    lda level_screen_pos
    sec
    sbc #1
    tay
    lda (PTR_SRC),y
    sta fc_screen_id

    jsr check_single_screen_flame

@skip_left_screen
    ; 2. Incoming Screen: exists if level_tail_cols == 0 and level_screen_pos < lab_total_screens
    lda level_tail_cols
    bne @done_collision

    lda level_screen_pos
    cmp lab_total_screens
    bcs @done_collision

    ; Incoming screen can only reach col 18 if incoming_col_idx >= 30 (48 - 30 = 18)
    lda incoming_col_idx
    cmp #30
    bcc @done_collision

    ; Re-fetch pointer in case PTR_SRC was clobbered
    ldx current_level_idx
    lda labyrinths_screens_lo,x
    sta PTR_SRC
    lda labyrinths_screens_hi,x
    sta PTR_SRC+1

    ldy level_screen_pos
    lda (PTR_SRC),y
    sta fc_screen_id

    ; Incoming screen col 0 in VRAM: 48 - incoming_col_idx
    lda #48
    sec
    sbc incoming_col_idx
    sta fc_vram_col0

    jsr check_single_screen_flame

@done_collision
    ; Restore ZP pointers
    pla
    sta PTR_COLL+1
    pla
    sta PTR_COLL
    pla
    sta PTR_BLK+1
    pla
    sta PTR_BLK
    pla
    sta PTR_DST+1
    pla
    sta PTR_DST
    pla
    sta PTR_SRC+1
    pla
    sta PTR_SRC
    rts
.endp

; ==============================================================================
; check_single_screen_flame
; Checks all objects on fc_screen_id with VRAM offset fc_vram_col0
; ==============================================================================
.proc check_single_screen_flame
    ldx fc_screen_id
    cpx #WORLD_SCREENS_COUNT
    bcc @valid_screen
    rts

@valid_screen
    lda screens_obj_count,x
    sta fc_obj_total
    bne @has_objs
    rts

@has_objs
    ; Self-modifying operand setup: set absolute base addresses for LDA abs,Y
    lda screens_codes_lo,x
    sta @fetch_code + 1
    lda screens_codes_hi,x
    sta @fetch_code + 2

    lda screens_coords_lo,x
    sta @fetch_coords + 1
    lda screens_coords_hi,x
    sta @fetch_coords + 2

    lda #0
    sta fc_obj_idx

@obj_loop
    ; --- Check if already destroyed ---
    ldx fc_screen_id
    lda fc_obj_idx
    jsr is_obj_destroyed
    beq @not_destroyed
    jmp @next_obj               ; Already destroyed -> skip!

@not_destroyed
    ; --- Fetch packed coordinates and object code (4 cycles each!) ---
    ldy fc_obj_idx
@fetch_coords
    lda $FFFF,y                 ; Target address modified above
    sta fc_cur_packed_xy

    ; Unpack Y: ((packed_xy >> 5) & 7) * 2 = (packed_xy >> 4) & $0E
    lsr
    lsr
    lsr
    lsr
    and #$0E
    sta fc_cur_obj_y

    ; Fetch code & size
@fetch_code
    lda $FFFF,y                 ; Target address modified above
    sta fc_cur_obj_code
    tax

    ; Only objects with blocking=true (bit 0) can be destroyed by fire
    lda obj_type_flags,x
    sta fc_cur_obj_flags
    and #$01
    beq @skip_to_next

    lda obj_type_width,x
    sta fc_cur_obj_w
    lda obj_type_height,x
    sta fc_cur_obj_h

    ; If width or height is 0, skip
    lda fc_cur_obj_w
    beq @skip_to_next
    lda fc_cur_obj_h
    bne @check_vert

@skip_to_next
    jmp @next_obj

@check_vert
    ; --- Fast Vertical Overlap Test ---
    ; Condition: fc_cur_obj_y <= fc_flame_row_max AND fc_cur_obj_y + fc_cur_obj_h > fc_flame_row_min
    lda fc_cur_obj_y
    cmp fc_flame_row_max_p1
    bcs @skip_to_next           ; Top edge below flame bottom -> no overlap

    clc
    adc fc_cur_obj_h
    cmp fc_flame_row_min
    bcc @skip_to_next           ; Bottom edge above flame top -> no overlap
    beq @skip_to_next

    ; --- Horizontal Overlap Test ---
    ; Unpack X: (packed_xy & $1F) * 2
    lda fc_cur_packed_xy
    and #$1F
    asl
    sta fc_cur_obj_x

    ; Signed addition: cur_vram_x = cur_vram_col0 + cur_obj_x
    clc
    adc fc_vram_col0
    sta fc_cur_vram_x

    ; Check if cur_vram_x is positive or negative
    bpl @x_positive

    ; cur_vram_x is negative (-31..-1)
    ; Since cur_vram_x < 0 <= flame_col_max, it passes left bound test automatically.
    ; Test right edge: cur_vram_x + cur_obj_w > FLAME_COL_MIN (10)
    clc
    adc fc_cur_obj_w
    bmi @skip_to_next           ; Right edge still off-screen to left -> no overlap
    cmp #FLAME_COL_MIN
    bcc @skip_to_next
    beq @skip_to_next
    jmp @check_flame_tiles

@x_positive
    ; cur_vram_x is positive (0..47)
    ; Test left bound: cur_vram_x <= fc_flame_col_max
    cmp fc_flame_col_max_p1
    bcs @skip_to_next           ; Object too far to the right -> no overlap

    ; Test right edge: cur_vram_x + cur_obj_w > FLAME_COL_MIN (10)
    clc
    adc fc_cur_obj_w
    cmp #FLAME_COL_MIN
    bcc @skip_to_next
    beq @skip_to_next

@check_flame_tiles
    ; If object has no empty tiles (bit 7 = 0), any bounding-box overlap is a guaranteed hit!
    lda fc_cur_obj_flags
    bmi @flame_has_empty_tiles
    jmp @object_hit

@flame_has_empty_tiles
    ; Object has empty tiles -> check intersection with flame bounding box
    ldx fc_cur_obj_code
    lda obj_type_tiles_lo,x
    sta PTR_COLL
    lda obj_type_tiles_hi,x
    sta PTR_COLL+1

    ; Determine row range:
    ; r_start = max(fc_flame_row_min, fc_cur_obj_y)
    lda fc_flame_row_min
    cmp fc_cur_obj_y
    bcs @r_start_flame
    lda fc_cur_obj_y
@r_start_flame
    sta fc_chk_r

    ; r_end = min(fc_flame_row_max, fc_cur_obj_y + fc_cur_obj_h - 1)
    lda fc_cur_obj_y
    clc
    adc fc_cur_obj_h
    sec
    sbc #1
    cmp fc_flame_row_max
    bcc @r_end_obj
    lda fc_flame_row_max
@r_end_obj
    sta fc_chk_r_end

    ; Determine col range:
    ; c_start = max(10, fc_cur_vram_x)
    lda fc_cur_vram_x
    bmi @c_start_min            ; negative vram_x -> start at FLAME_COL_MIN (10)
    cmp #FLAME_COL_MIN          ; 10
    bcs @c_start_obj
@c_start_min
    lda #FLAME_COL_MIN
@c_start_obj
    sta fc_chk_c_start

    ; c_end = min(fc_flame_col_max, fc_cur_vram_x + fc_cur_obj_w - 1)
    lda fc_cur_vram_x
    clc
    adc fc_cur_obj_w
    sec
    sbc #1
    cmp fc_flame_col_max
    bcc @c_end_obj
    lda fc_flame_col_max
@c_end_obj
    sta fc_chk_c_end

    lda fc_chk_r
    sta fc_cur_r

@flame_row_loop
    lda fc_cur_r
    sec
    sbc fc_cur_obj_y
    sta fc_cur_dy

    lda fc_chk_c_start
    sta fc_chk_c

@flame_col_loop
    lda fc_chk_c
    sec
    sbc fc_cur_vram_x
    tax
    lda fc_cur_dy
    jsr fc_calc_tile_offset
    lda (PTR_COLL),y
    bne @object_hit             ; Hit non-zero tile!

    lda fc_chk_c
    cmp fc_chk_c_end
    bcs @next_flame_row
    inc fc_chk_c
    jmp @flame_col_loop

@next_flame_row
    lda fc_cur_r
    cmp fc_chk_r_end
    bcs @no_flame_hit
    inc fc_cur_r
    jmp @flame_row_loop

@no_flame_hit
    jmp @next_obj

@object_hit
    ; --------------------------------------------------------------------------
    ; TIER 4: Destroy Object Instance
    ; --------------------------------------------------------------------------
    ; 1. Mark as destroyed in bitmask
    jsr mark_obj_destroyed

    ; 2. Erase from GAME_ACTION_VRAM and the active collision columns
    jsr erase_cur_object

    ; 3. Erase from the staging buffers: columns that have not reached the dragon yet
    ;    are streamed from there and would become invisible obstacles
    jsr erase_object_from_source_buffers

@next_obj
    inc fc_obj_idx
    lda fc_obj_idx
    cmp fc_obj_total
    bcc @obj_loop_jmp

    rts

@obj_loop_jmp
    jmp @obj_loop
.endp

; ==============================================================================
; erase_cur_object
; Clears fc_cur_obj_w * fc_cur_obj_h cells in GAME_ACTION_VRAM to $00
; ==============================================================================
.proc erase_cur_object
    ; If object has empty tiles, prepare PTR_COLL
    lda fc_cur_obj_flags
    bpl @flags_solid
    ldx fc_cur_obj_code
    lda obj_type_tiles_lo,x
    sta PTR_COLL
    lda obj_type_tiles_hi,x
    sta PTR_COLL+1
@flags_solid
    lda #0
    sta fc_erase_r

@row_loop
    lda fc_cur_obj_y
    clc
    adc fc_erase_r
    cmp #11
    bcc @row_valid
    jmp @erase_done             ; Beyond row 10
@row_valid
    tax                         ; X = row (0..10)
    stx fc_erase_row_idx

    lda vram_row_offsets_lo,x
    sta PTR_DST
    lda vram_row_offsets_hi,x
    sta PTR_DST+1

    lda #0
    sta fc_erase_c

@col_loop
    lda fc_cur_obj_flags
    bpl @do_erase_cell

    ; Check if tile at (fc_erase_c, fc_erase_r) is non-zero
    ldx fc_erase_c
    lda fc_erase_r
    jsr fc_calc_tile_offset
    lda (PTR_COLL),y
    beq @skip_cell              ; If tile == 0, leave background cell alone!

@do_erase_cell
    lda fc_cur_vram_x
    clc
    adc fc_erase_c
    bmi @skip_cell              ; < 0
    cmp #48
    bcs @skip_cell              ; >= 48
    sta ZP_TMP                  ; ZP_TMP = screen column (0..47)

    ; Calculate ring column: ring_c = (screen_col + ring_col_offset) % 48
    clc
    adc ring_col_offset
    cmp #48
    bcc @ring_col_ok
    sbc #48
@ring_col_ok
    tay                         ; Y = ring_c (0..47)
    lda #0
    sta (PTR_DST),y             ; Clear primary ring cell to $00
    tya
    clc
    adc #48
    tay                         ; Y = ring_c + 48
    lda #0
    sta (PTR_DST),y             ; Clear mirror ring cell to $00

    lda ZP_TMP                  ; Restore screen column (0..47)
    cmp #7
    bne @chk_col8
    ldx fc_erase_row_idx
    lda #0
    sta blocking_col7,x
    jmp @skip_cell
@chk_col8
    cmp #8
    bne @chk_col9
    ldx fc_erase_row_idx
    lda #0
    sta blocking_col8,x
    jmp @skip_cell
@chk_col9
    cmp #9
    bne @skip_cell
    ldx fc_erase_row_idx
    lda #0
    sta blocking_col9,x

@skip_cell
    inc fc_erase_c
    lda fc_erase_c
    cmp fc_cur_obj_w
    bcc @col_loop

    inc fc_erase_r
    lda fc_erase_r
    cmp fc_cur_obj_h
    bcs @erase_done
    jmp @row_loop

@erase_done
    rts
.endp

; ==============================================================================
; BLOCKING COLUMN MANAGEMENT & STREAMING (High RAM)
; Dragon is horizontally locked at dragon_x = 64 (VRAM columns 8 and 9).
; Instead of shifting a 528-byte buffer (which took >5,000 cycles and caused stutter),
; we only maintain the 2 active columns (22 bytes total: blocking_col8 & col9).
; Coarse scroll step updates these columns in ~200 cycles (96% faster!).
; ==============================================================================

; init_blocking_cols
; Initializes blocking_col8 (from Screen 0, col 4) and blocking_col9 (from Screen 0, col 5).
; Primes dragon_stream_col = 6, dragon_stream_screen = 0.
.proc init_blocking_cols
    ; Point dragon_stream_ptr to cur_left_blk_ptr (Screen 0 blocking buffer)
    lda cur_left_blk_ptr
    sta dragon_stream_ptr
    sta PTR_SRC
    lda cur_left_blk_ptr+1
    sta dragon_stream_ptr+1
    sta PTR_SRC+1

    ; Dragon at start is over col 4 (col 8 in VRAM) and col 5 (col 9 in VRAM)
    ; Next column to stream into col 9 is col 6!
    lda #0
    sta dragon_stream_screen
    lda #6
    sta dragon_stream_col

    ; Copy column 3 into blocking_col7, column 4 into blocking_col8 and column 5 into blocking_col9 for all 11 rows
    ldx #0
@row_loop
    ldy #3
    lda (PTR_SRC),y
    sta blocking_col7,x
    ldy #4
    lda (PTR_SRC),y
    sta blocking_col8,x
    ldy #5
    lda (PTR_SRC),y
    sta blocking_col9,x

    lda PTR_SRC
    clc
    adc #40
    sta PTR_SRC
    bcc @no_c
    inc PTR_SRC+1
@no_c
    inx
    cpx #11
    bcc @row_loop
    rts
.endp

; shift_blocking_cols
; Shifts col 9 into col 8, and streams 11 rows of column dragon_stream_col into col 9.
; Total execution time: ~200 cycles (< 2 scanlines!).
.proc shift_blocking_cols
    ; 1. Shift cols 7, 8 and 9 into cols 6, 7 and 8 (11 rows)
    ldx #10
@shift_loop
    lda blocking_col7,x
    sta blocking_col6,x
    lda blocking_col8,x
    sta blocking_col7,x
    lda blocking_col9,x
    sta blocking_col8,x
    dex
    bpl @shift_loop

    ; 2. Check if end of labyrinth reached
    lda dragon_stream_screen
    cmp lab_total_screens
    bcc @do_stream
    jmp @stream_blank

@do_stream

    ; 3. Stream 11 rows of column dragon_stream_col into blocking_col9
    lda dragon_stream_ptr
    sta PTR_SRC
    lda dragon_stream_ptr+1
    sta PTR_SRC+1

    ldy dragon_stream_col
    lda (PTR_SRC),y
    sta blocking_col9 + 0
    tya
    clc
    adc #40
    tay
    lda (PTR_SRC),y
    sta blocking_col9 + 1
    tya
    clc
    adc #40
    tay
    lda (PTR_SRC),y
    sta blocking_col9 + 2
    tya
    clc
    adc #40
    tay
    lda (PTR_SRC),y
    sta blocking_col9 + 3
    tya
    clc
    adc #40
    tay
    lda (PTR_SRC),y
    sta blocking_col9 + 4
    tya
    clc
    adc #40
    tay
    lda (PTR_SRC),y
    sta blocking_col9 + 5

    ; Advance PTR_SRC by 240 (6 * 40)
    lda PTR_SRC
    clc
    adc #240
    sta PTR_SRC
    bcc @ptr_no_c
    inc PTR_SRC+1
@ptr_no_c
    ldy dragon_stream_col
    lda (PTR_SRC),y
    sta blocking_col9 + 6
    tya
    clc
    adc #40
    tay
    lda (PTR_SRC),y
    sta blocking_col9 + 7
    tya
    clc
    adc #40
    tay
    lda (PTR_SRC),y
    sta blocking_col9 + 8
    tya
    clc
    adc #40
    tay
    lda (PTR_SRC),y
    sta blocking_col9 + 9
    tya
    clc
    adc #40
    tay
    lda (PTR_SRC),y
    sta blocking_col9 + 10

    ; 4. Advance column index
    inc dragon_stream_col
    lda dragon_stream_col
    cmp #40
    bcc @done

    ; Reached 40 -> advance to next screen
    lda #0
    sta dragon_stream_col
    inc dragon_stream_screen
    lda dragon_stream_screen
    cmp lab_total_screens
    bcs @done

    ; Update dragon_stream_ptr to incoming staging buffer
    lda incoming_screen_blk_ptr
    sta dragon_stream_ptr
    lda incoming_screen_blk_ptr+1
    sta dragon_stream_ptr+1
    rts

@stream_blank
    lda #0
    ldx #10
@blank_loop
    sta blocking_col9,x
    dex
    bpl @blank_loop

@done
    rts
.endp

; Compatibility equates
init_blocking_vram          = init_blocking_cols
shift_blocking_vram_left    = shift_blocking_cols

; ==============================================================================
; calc_dragon_rows
; Playfield rows covered by the current animation frame of the dragon.
; Dragon spans scanlines (dragon_y + min_y) .. (dragon_y + max_y).
; Output: dc_dragon_row_min, dc_dragon_row_max_p1
; Clobbers: A, X
; ==============================================================================
.proc calc_dragon_rows
    lda ANIM_PHASE+1
    and #$07
    tax

    lda dragon_y
    clc
    adc dragon_frame_min_y,x
    sec
    sbc #ACTION_TOP_SCANLINE
    bcs @rel_start_pos
    lda #0
@rel_start_pos
    lsr
    lsr
    lsr
    lsr
    sta dc_dragon_row_min

    lda dragon_y
    clc
    adc dragon_frame_max_y,x
    sec
    sbc #ACTION_TOP_SCANLINE
    bcs @rel_end_pos
    lda #0
@rel_end_pos
    lsr
    lsr
    lsr
    lsr
    cmp #11
    bcc @row_max_ok
    lda #10
@row_max_ok
    clc
    adc #1
    sta dc_dragon_row_max_p1
    rts
.endp

; ==============================================================================
; check_dragon_blocking_collision
; Pixel-exact test of the dragon (Player 0 buffer) against blocking tiles.
; Player 0 (color clocks 64..71) lies over VRAM columns 7..9: column c covers color
; clocks 32 + 4*c + HSCROL .. +3, so column 7 is reached only when HSCROL > 0.
; For every row under the dragon holding a blocking cell, both scanlines of each glyph
; line are merged, split into one 4-pixel mask per column and ANDed with the glyphs.
; The VBI has already committed the next scroll position, while Player 0 and dragon_p0pf
; still belong to the frame just shown, so the test uses the dc_shown_* position.
; Returns:
;   Carry SET (SEC)   = visible pixel of a blocking tile under the dragon
;   Carry CLEAR (CLC) = decoration, empty glyph pixels or clear air
; Cycle budget (VBI): ~150 with no blocking cell nearby, below 3500 worst case.
; Clobbers: A, X, Y, PTR_GLYPH7..9 (VBI-only pointers)
; ==============================================================================
.proc check_dragon_blocking_collision
    ; If dragon is breathing fire (fire_state != 0), dragon is invincible to blocking obstacles
    lda fire_state
    beq @not_fire_invincible
    clc
    rts

@not_fire_invincible
    jsr calc_dragon_rows
    lda ring_col_offset
    sec
    sbc dc_shown_coarse         ; May wrap to $FF: the 8-bit sum with column 7..9 is still right
    sta dc_shown_ring

    lda dc_dragon_row_min
    sta dc_row
    ldx dc_shown_coarse
    bne @cell_ok                ; One column behind: columns 6..8 of the grid were on screen
    clc
    adc #11
@cell_ok
    sta dc_cell

@row_loop
    ldx dc_cell
    lda blocking_col6,x
    ora blocking_col6 + 11,x
    ora blocking_col6 + 22,x
    and #$01                    ; ONLY bit 0 is blocking wall/obstacle
    beq @next_row
    jsr check_row_pixels
    bcs @done
@next_row
    inc dc_cell
    inc dc_row
    lda dc_row
    cmp dc_dragon_row_max_p1
    bcc @row_loop
    clc
@done
    rts
.endp

; ------------------------------------------------------------------------------
; check_row_pixels — Pixel test of one playfield row (dc_row) for the routine above.
; Returns Carry SET when a blocking glyph pixel lies under a dragon pixel.
; ------------------------------------------------------------------------------
.proc check_row_pixels
    ; Glyph pointers of the three columns; non-blocking cells use an empty glyph
    lda blocking_col6,x
    ldy #7
    jsr fetch_glyph_ptr
    sta PTR_GLYPH7
    sty PTR_GLYPH7+1
    ldx dc_cell
    lda blocking_col6 + 11,x
    ldy #8
    jsr fetch_glyph_ptr
    sta PTR_GLYPH8
    sty PTR_GLYPH8+1
    ldx dc_cell
    lda blocking_col6 + 22,x
    ldy #9
    jsr fetch_glyph_ptr
    sta PTR_GLYPH9
    sty PTR_GLYPH9+1

    ; Player 0 buffer index of the row's first scanline
    lda dc_row
    asl
    asl
    asl
    asl
    clc
    adc #ACTION_TOP_SCANLINE
    sta dc_scanline

    ldy #0                      ; Glyph line 0..7 (two scanlines each)
@line_loop
    ldx dc_scanline
    lda P0_ADDR,x
    ora P0_ADDR+1,x
    beq @next_line

    ; Align sprite pixels to columns: (shape:00) >> (4 - HSCROL) gives
    ; high byte = [col 7 | col 8], low byte = [col 9 | ....]
    sta dc_mask_hi
    lda #0
    sta dc_mask_lo
    lda #4
    sec
    sbc dc_shown_hscrol
    tax
@align
    lsr dc_mask_hi
    ror dc_mask_lo
    dex
    bne @align

    lda dc_mask_hi
    lsr
    lsr
    lsr
    lsr
    tax
    lda dc_pixel_mask_tbl,x
    and (PTR_GLYPH7),y
    bne @hit
    lda dc_mask_hi
    and #$0F
    tax
    lda dc_pixel_mask_tbl,x
    and (PTR_GLYPH8),y
    bne @hit
    lda dc_mask_lo
    lsr
    lsr
    lsr
    lsr
    tax
    lda dc_pixel_mask_tbl,x
    and (PTR_GLYPH9),y
    bne @hit

@next_line
    inc dc_scanline
    inc dc_scanline
    iny
    cpy #8
    bcc @line_loop
    clc
    rts

@hit
    sec
    rts
.endp

; ------------------------------------------------------------------------------
; fetch_glyph_ptr — Address of the glyph displayed in one collision cell.
; Input:  A = collision flags of the cell, Y = displayed column (7..9)
; Output: A = glyph address low byte, Y = high byte (empty glyph if not blocking)
; Clobbers: A, X, Y, PTR_GLYPH9 (always filled last by the caller)
; ------------------------------------------------------------------------------
.proc fetch_glyph_ptr
    and #$01
    beq @empty
    tya
    clc
    adc dc_shown_ring           ; Mirror half makes a modulo unnecessary (max 9 + 47)
    tay
    ldx dc_row
    lda vram_row_offsets_lo,x
    sta PTR_GLYPH9
    lda vram_row_offsets_hi,x
    sta PTR_GLYPH9+1
    lda (PTR_GLYPH9),y
    and #$7F                    ; Bit 7 selects PF3 instead of PF2, not the glyph
    beq @empty
    ldx #0
    stx PTR_GLYPH9+1
    asl                         ; Glyph address = GAME_FONT_ADDR + character * 8
    asl
    rol PTR_GLYPH9+1
    asl
    rol PTR_GLYPH9+1
    pha
    lda PTR_GLYPH9+1
    clc
    adc #>GAME_FONT_ADDR
    tay
    pla
    rts
@empty
    lda #<dc_empty_glyph
    ldy #>dc_empty_glyph
    rts
.endp

dc_empty_glyph          :8 dta 0

; 4 sprite pixels -> mask of the matching 2-bit glyph pixels
dc_pixel_mask_tbl
    dta $00, $03, $0C, $0F, $30, $33, $3C, $3F
    dta $C0, $C3, $CC, $CF, $F0, $F3, $FC, $FF

; ==============================================================================
; check_dragon_secret_collision
; Ultra-fast check of blocking_col8 and blocking_col9 for secret flag ($04).
; Dragon spans scanlines (dragon_y + min_y) .. (dragon_y + max_y) at VRAM cols 8..9.
; If secret object hit: erases object, increments score, plays chime.
; Returns:
;   Carry SET (SEC)   = Secret object hit and collected
;   Carry CLEAR (CLC) = No secret collision
; Clobbers: A, X
; ==============================================================================
.proc check_dragon_secret_collision
    lda #0
    sta fc_secret_collected

    jsr calc_dragon_rows

    ldx dc_dragon_row_min
@chk_row
    lda blocking_col8,x
    ora blocking_col9,x
    ora blocking_col7,x
    and #$06                    ; Bit 1 ($02: interactive) or Bit 2 ($04: secret)
    bne @found_secret
    inx
    cpx dc_dragon_row_max_p1
    bcc @chk_row

    clc
    rts

@found_secret
    ; Preserve ZP pointers on stack
    lda PTR_SRC
    pha
    lda PTR_SRC+1
    pha
    lda PTR_DST
    pha
    lda PTR_DST+1
    pha
    lda PTR_BLK
    pha
    lda PTR_BLK+1
    pha
    lda PTR_COLL
    pha
    lda PTR_COLL+1
    pha

    ; Fetch labyrinth screen list pointer for current_level_idx
    ldx current_level_idx
    lda labyrinths_screens_lo,x
    sta PTR_SRC
    lda labyrinths_screens_hi,x
    sta PTR_SRC+1

    ; 1. Left Screen: exists if level_screen_pos > 0
    lda level_screen_pos
    beq @skip_left_screen

    lda level_tail_cols
    beq @normal_secret_left

    ; Tail mode: screen level_screen_pos - 1 scrolls through tail (48..0)
    ; Rightmost col 39 passes dragon (col 8) when level_tail_cols < 9
    cmp #9
    bcc @skip_left_screen
    sec
    sbc #40
    sta fc_vram_col0
    jmp @secret_left_screen_ready

@normal_secret_left
    ; If incoming_col_idx >= 40, left screen has scrolled past column 8
    lda incoming_col_idx
    cmp #40
    bcs @skip_left_screen

    lda #8
    sec
    sbc incoming_col_idx
    sta fc_vram_col0

@secret_left_screen_ready
    lda level_screen_pos
    sec
    sbc #1
    tay
    lda (PTR_SRC),y
    sta fc_screen_id

    jsr check_single_screen_secret

@skip_left_screen
    ; 2. Incoming Screen: exists if level_tail_cols == 0 and level_screen_pos < lab_total_screens
    lda level_tail_cols
    bne @done_secret

    lda level_screen_pos
    cmp lab_total_screens
    bcs @done_secret

    ; Incoming screen reaches col 9 if incoming_col_idx >= 39 (48 - 39 = 9)
    lda incoming_col_idx
    cmp #39
    bcc @done_secret

    ; Re-fetch pointer
    ldx current_level_idx
    lda labyrinths_screens_lo,x
    sta PTR_SRC
    lda labyrinths_screens_hi,x
    sta PTR_SRC+1

    ldy level_screen_pos
    lda (PTR_SRC),y
    sta fc_screen_id

    lda #48
    sec
    sbc incoming_col_idx
    sta fc_vram_col0

    jsr check_single_screen_secret

@done_secret
    pla
    sta PTR_COLL+1
    pla
    sta PTR_COLL
    pla
    sta PTR_BLK+1
    pla
    sta PTR_BLK
    pla
    sta PTR_DST+1
    pla
    sta PTR_DST
    pla
    sta PTR_SRC+1
    pla
    sta PTR_SRC

    lda fc_secret_collected
    beq @no_secret_hit
    sec
    rts
@no_secret_hit
    clc
    rts
.endp

; ==============================================================================
; check_single_screen_secret
; Checks secret objects on fc_screen_id for collision with dragon.
; ==============================================================================
.proc check_single_screen_secret
    ldx fc_screen_id
    cpx #WORLD_SCREENS_COUNT
    bcc @valid_screen
    rts

@valid_screen
    lda screens_obj_count,x
    sta fc_obj_total
    bne @has_objs
    rts

@has_objs
    lda screens_codes_lo,x
    sta @fetch_code + 1
    lda screens_codes_hi,x
    sta @fetch_code + 2

    lda screens_coords_lo,x
    sta @fetch_coords + 1
    lda screens_coords_hi,x
    sta @fetch_coords + 2

    lda #0
    sta fc_obj_idx

@obj_loop
    ; --- Check if already destroyed / collected ---
    ldx fc_screen_id
    lda fc_obj_idx
    jsr is_obj_destroyed
    beq @not_destroyed
    jmp @next_obj

@not_destroyed
    ldy fc_obj_idx
@fetch_coords
    lda $FFFF,y
    sta fc_cur_packed_xy

    lsr
    lsr
    lsr
    lsr
    and #$0E
    sta fc_cur_obj_y

@fetch_code
    lda $FFFF,y
    sta fc_cur_obj_code
    tax
    lda obj_type_flags,x
    sta fc_cur_obj_flags
    and #$06                    ; Check if object has interactive (bit 1) or secret (bit 2)
    beq @skip_to_next

    lda obj_type_width,x
    sta fc_cur_obj_w
    lda obj_type_height,x
    sta fc_cur_obj_h

    lda fc_cur_obj_w
    beq @skip_to_next
    lda fc_cur_obj_h
    bne @check_vert

@skip_to_next
    jmp @next_obj

@check_vert
    ; Fast vertical overlap with dragon (dc_dragon_row_min .. dc_dragon_row_max_p1 - 1)
    lda fc_cur_obj_y
    cmp dc_dragon_row_max_p1
    bcs @skip_to_next

    clc
    adc fc_cur_obj_h
    cmp dc_dragon_row_min
    bcc @skip_to_next
    beq @skip_to_next

    ; Horizontal overlap with dragon (cols 8 and 9):
    ; Unpack X: (packed_xy & $1F) * 2
    lda fc_cur_packed_xy
    and #$1F
    asl
    sta fc_cur_obj_x

    clc
    adc fc_vram_col0
    sta fc_cur_vram_x

    bpl @x_positive

    ; cur_vram_x is negative (-31..-1)
    ; Check right edge: cur_vram_x + cur_obj_w > 8
    clc
    adc fc_cur_obj_w
    bmi @skip_to_next
    cmp #8
    bcc @skip_to_next
    beq @skip_to_next
    jmp @check_secret_tiles

@x_positive
    ; cur_vram_x is positive (0..47)
    ; Dragon spans cols 7..9. Left edge must be <= 9 (i.e. < 10)
    cmp #10
    bcs @skip_to_next

    ; Right edge of object must reach at least col 8 (cur_vram_x + cur_obj_w >= 8)
    clc
    adc fc_cur_obj_w
    cmp #8
    bcc @skip_to_next

@check_secret_tiles
    ; If object has no empty tiles (bit 7 = 0), any bounding-box overlap is a guaranteed hit!
    lda fc_cur_obj_flags
    bmi @secret_has_empty_tiles
    jmp @secret_hit

@secret_has_empty_tiles
    ; Object has empty tiles -> check intersecting cells with dragon
    ldx fc_cur_obj_code
    lda obj_type_tiles_lo,x
    sta PTR_COLL
    lda obj_type_tiles_hi,x
    sta PTR_COLL+1

    ; Check column 7 overlap
    lda #7
    sec
    sbc fc_cur_vram_x
    bmi @col7_out
    cmp fc_cur_obj_w
    bcs @col7_out
    sta fc_dx7
    lda #1
    sta fc_has_col7
    bne @check_col8
@col7_out
    lda #0
    sta fc_has_col7

    ; Check column 8 overlap
@check_col8
    lda #8
    sec
    sbc fc_cur_vram_x
    bmi @col8_out
    cmp fc_cur_obj_w
    bcs @col8_out
    sta fc_dx8
    lda #1
    sta fc_has_col8
    bne @check_col9
@col8_out
    lda #0
    sta fc_has_col8

@check_col9
    ; Check column 9 overlap
    lda #9
    sec
    sbc fc_cur_vram_x
    bmi @col9_out
    cmp fc_cur_obj_w
    bcs @col9_out
    sta fc_dx9
    lda #1
    sta fc_has_col9
    bne @cols_checked
@col9_out
    lda #0
    sta fc_has_col9

@cols_checked
    lda fc_has_col7
    ora fc_has_col8
    ora fc_has_col9
    beq @no_tile_hit            ; None of the columns overlap

    ; Loop over dragon rows (dc_dragon_row_min .. dc_dragon_row_max_p1 - 1)
    lda dc_dragon_row_min
    sta fc_cur_row_idx

@row_chk_loop
    lda fc_cur_row_idx
    ; Check if row is within object: fc_cur_obj_y <= row < fc_cur_obj_y + fc_cur_obj_h
    cmp fc_cur_obj_y
    bcc @advance_row
    sec
    sbc fc_cur_obj_y            ; A = dy
    cmp fc_cur_obj_h
    bcs @advance_row
    sta fc_cur_dy

    ; If col 7 overlaps AND blocking_col7[row] & $06 != 0:
    lda fc_has_col7
    beq @test_col8_cell
    ldx fc_cur_row_idx
    lda blocking_col7,x
    and #$06
    beq @test_col8_cell

    ; Test tile at (dx7, dy)
    ldx fc_dx7
    lda fc_cur_dy
    jsr fc_calc_tile_offset
    lda (PTR_COLL),y
    bne @secret_hit             ; Solid tile hit!

@test_col8_cell
    ; If col 8 overlaps AND blocking_col8[row] & $06 != 0:
    lda fc_has_col8
    beq @test_col9_cell
    ldx fc_cur_row_idx
    lda blocking_col8,x
    and #$06
    beq @test_col9_cell

    ; Test tile at (dx8, dy)
    ldx fc_dx8
    lda fc_cur_dy
    jsr fc_calc_tile_offset
    lda (PTR_COLL),y
    bne @secret_hit             ; Solid tile hit!

@test_col9_cell
    lda fc_has_col9
    beq @advance_row
    ldx fc_cur_row_idx
    lda blocking_col9,x
    and #$06
    beq @advance_row

    ; Test tile at (dx9, dy)
    ldx fc_dx9
    lda fc_cur_dy
    jsr fc_calc_tile_offset
    lda (PTR_COLL),y
    bne @secret_hit             ; Solid tile hit!

@advance_row
    inc fc_cur_row_idx
    lda fc_cur_row_idx
    cmp dc_dragon_row_max_p1
    bcc @row_chk_loop

@no_tile_hit
    jmp @next_obj

@secret_hit
    lda #1
    sta fc_secret_collected

    ; 1. Mark as destroyed in bitmask
    jsr mark_obj_destroyed

    ; 2. Erase from GAME_ACTION_VRAM & blocking_col8/9
    jsr erase_cur_object

    ; 3. Erase from source buffers (screens_vram and screens_blocking) for run persistence
    jsr erase_object_from_source_buffers

    ; 4. Check flags and award points / energy / shots / lives
    lda fc_cur_obj_flags
    and #$06
    cmp #$06                    ; Both Secret ($04) and Interactive ($02)?
    beq @award_both
    cmp #$02                    ; Only Interactive ($02)?
    beq @award_interactive

    ; Default: Secret only ($04) -> SCORE + 1, ENERGY + 10
    jsr add_score_1
    jsr increase_energy_10
    jmp @play_sound

@award_interactive
    ; Interactive: SCORE + 5, ENERGY + 40, LIVES + 1
    jsr add_score_5
    jsr increase_energy_40
    jsr add_life_1
    jmp @play_sound

@award_both
    ; Both: SCORE + 10, ENERGY + 80, SHOTS + 1
    jsr add_score_10
    jsr increase_energy_80
    jsr add_shot_1

@play_sound
    ; 5. Start pickup sound chime
    lda #SECRET_CLICK_FRAMES
    sta secret_sound_timer

@next_obj
    inc fc_obj_idx
    lda fc_obj_idx
    cmp fc_obj_total
    bcc @obj_loop_jmp
    rts

@obj_loop_jmp
    jmp @obj_loop
.endp

; ==============================================================================
; erase_object_from_source_buffers
; Erases the collected secret object from screens_vram and screens_blocking
; in High RAM so it does not reappear when respawning.
; Input:
;   fc_screen_id, fc_cur_obj_x, fc_cur_obj_y, fc_cur_obj_w, fc_cur_obj_h
; Clobbers: A, X, Y, PTR_DST, PTR_BLK
; ==============================================================================
.proc erase_object_from_source_buffers
    ; Determine if fc_screen_id matches cur_left or incoming staging buffer
    ldx fc_screen_id
    cpx cur_left_screen_id
    beq @target_cur_left
    cpx incoming_screen_id
    beq @target_incoming
    ; Screen is not in either staging buffer, nothing in RAM to erase
    rts

@target_cur_left
    lda cur_left_vram_ptr
    sta fc_buf_vram
    lda cur_left_vram_ptr+1
    sta fc_buf_vram+1
    lda cur_left_blk_ptr
    sta fc_buf_blk
    lda cur_left_blk_ptr+1
    sta fc_buf_blk+1
    jmp @do_erase

@target_incoming
    lda incoming_screen_vram_ptr
    sta fc_buf_vram
    lda incoming_screen_vram_ptr+1
    sta fc_buf_vram+1
    lda incoming_screen_blk_ptr
    sta fc_buf_blk
    lda incoming_screen_blk_ptr+1
    sta fc_buf_blk+1

@do_erase
    ; If object has empty tiles, prepare PTR_COLL
    lda fc_cur_obj_flags
    bpl @flags_solid
    ldx fc_cur_obj_code
    lda obj_type_tiles_lo,x
    sta PTR_COLL
    lda obj_type_tiles_hi,x
    sta PTR_COLL+1
@flags_solid
    lda #0
    sta fc_erase_r

@row_loop
    lda fc_cur_obj_y
    clc
    adc fc_erase_r
    cmp #11
    bcs @done                   ; Beyond row 10
    tax                         ; X = row index (0..10)

    ; Calculate row pointer for target VRAM buffer + screen40_row_offsets[X]
    lda fc_buf_vram
    clc
    adc screen40_row_offsets_lo,x
    sta PTR_DST
    lda fc_buf_vram+1
    adc screen40_row_offsets_hi,x
    sta PTR_DST+1

    ; Calculate row pointer for target BLK buffer + screen40_row_offsets[X]
    lda fc_buf_blk
    clc
    adc screen40_row_offsets_lo,x
    sta PTR_BLK
    lda fc_buf_blk+1
    adc screen40_row_offsets_hi,x
    sta PTR_BLK+1

    lda #0
    sta fc_erase_c

@col_loop
    lda fc_cur_obj_flags
    bpl @do_erase_src_cell

    ; Check if tile at (fc_erase_c, fc_erase_r) is non-zero
    ldx fc_erase_c
    lda fc_erase_r
    jsr fc_calc_tile_offset
    lda (PTR_COLL),y
    beq @skip_col

@do_erase_src_cell
    lda fc_cur_obj_x
    clc
    adc fc_erase_c
    cmp #40
    bcs @skip_col
    tay
    lda #0
    sta (PTR_DST),y             ; Clear VRAM tile
    sta (PTR_BLK),y             ; Clear blocking / secret mask

@skip_col
    inc fc_erase_c
    lda fc_erase_c
    cmp fc_cur_obj_w
    bcc @col_loop

    inc fc_erase_r
    lda fc_erase_r
    cmp fc_cur_obj_h
    bcc @row_loop

@done
    rts
.endp

; ==============================================================================
; add_score_1
; Increments 4-digit decimal SCORE by 1 (BCD with carry propagation)
; and updates the bottom status bar display.
; Clobbers: A, X, Y
; ==============================================================================
.proc add_score_1
    inc SCORE+3
    lda SCORE+3
    cmp #10
    bcc @done
    lda #0
    sta SCORE+3

    inc SCORE+2
    lda SCORE+2
    cmp #10
    bcc @done
    lda #0
    sta SCORE+2

    inc SCORE+1
    lda SCORE+1
    cmp #10
    bcc @done
    lda #0
    sta SCORE+1

    inc SCORE+0
    lda SCORE+0
    cmp #10
    bcc @done
    ; Cap at 9999
    lda #9
    sta SCORE+0
    sta SCORE+1
    sta SCORE+2
    sta SCORE+3

@done
    jsr update_bottom_status
    rts
.endp

; ==============================================================================
; add_score_5
; Increments 4-digit decimal SCORE by 5 (BCD with carry propagation)
; and updates the bottom status bar display.
; Clobbers: A, X, Y
; ==============================================================================
.proc add_score_5
    lda SCORE+3
    clc
    adc #5
    sta SCORE+3
    cmp #10
    bcc @done
    sec
    sbc #10
    sta SCORE+3

    inc SCORE+2
    lda SCORE+2
    cmp #10
    bcc @done
    lda #0
    sta SCORE+2

    inc SCORE+1
    lda SCORE+1
    cmp #10
    bcc @done
    lda #0
    sta SCORE+1

    inc SCORE+0
    lda SCORE+0
    cmp #10
    bcc @done
    ; Cap at 9999
    lda #9
    sta SCORE+0
    sta SCORE+1
    sta SCORE+2
    sta SCORE+3

@done
    jsr update_bottom_status
    rts
.endp

; ==============================================================================
; add_score_8
; Increments 4-digit decimal SCORE by 8 (BCD with carry propagation)
; and updates the bottom status bar display.
; Clobbers: A, X, Y
; ==============================================================================
.proc add_score_8
    lda SCORE+3
    clc
    adc #8
    sta SCORE+3
    cmp #10
    bcc @done
    sec
    sbc #10
    sta SCORE+3

    inc SCORE+2
    lda SCORE+2
    cmp #10
    bcc @done
    lda #0
    sta SCORE+2

    inc SCORE+1
    lda SCORE+1
    cmp #10
    bcc @done
    lda #0
    sta SCORE+1

    inc SCORE+0
    lda SCORE+0
    cmp #10
    bcc @done
    ; Cap at 9999
    lda #9
    sta SCORE+0
    sta SCORE+1
    sta SCORE+2
    sta SCORE+3

@done
    jsr update_bottom_status
    rts
.endp

; ==============================================================================
; add_score_10
; Increments 4-digit decimal SCORE by 10 (BCD with carry propagation)
; and updates the bottom status bar display.
; Clobbers: A, X, Y
; ==============================================================================
.proc add_score_10
    inc SCORE+2
    lda SCORE+2
    cmp #10
    bcc @done
    lda #0
    sta SCORE+2

    inc SCORE+1
    lda SCORE+1
    cmp #10
    bcc @done
    lda #0
    sta SCORE+1

    inc SCORE+0
    lda SCORE+0
    cmp #10
    bcc @done
    ; Cap at 9999
    lda #9
    sta SCORE+0
    sta SCORE+1
    sta SCORE+2
    sta SCORE+3

@done
    jsr update_bottom_status
    rts
.endp

; ==============================================================================
; increase_energy_n
; Increases dragon energy by A units/sub-steps (calls increase_energy_bar A times).
; Clobbers: A, X
; ==============================================================================
.proc increase_energy_n
    sta fc_energy_cnt
    beq @done
@loop
    jsr increase_energy_bar
    dec fc_energy_cnt
    bne @loop
@done
    rts
.endp

increase_energy_10
    lda #10
    jmp increase_energy_n

increase_energy_40
    lda #40
    jmp increase_energy_n

increase_energy_80
    lda #80
    jmp increase_energy_n

increase_energy_100
    lda #100
    jmp increase_energy_n

increase_energy_25 = increase_energy_100
increase_energy_5  = increase_energy_10

; ==============================================================================
; add_life_1
; Increases remaining dragon lives by 1 (capped at 99)
; and updates the bottom status bar display.
; Clobbers: A, X, Y
; ==============================================================================
.proc add_life_1
    lda LIVES
    cmp #99
    bcs @done
    inc LIVES
    jsr update_bottom_status
@done
    rts
.endp

; ==============================================================================
; add_shot_1
; Increases dragon available fire shots by 1 (capped at 99)
; and updates the bottom status bar display.
; Clobbers: A, X, Y
; ==============================================================================
.proc add_shot_1
    lda SHOTS
    cmp #99
    bcs @done
    inc SHOTS
    jsr update_bottom_status
@done
    rts
.endp

check_dragon_item_collision = check_dragon_secret_collision
restore_all_collectibles   = restore_all_secrets

; ==============================================================================
; restore_all_secrets
; Restores all secret objects back into screens_vram and screens_blocking
; from secret_objs_backup tables on new game init.
; Clobbers: A, X, Y, PTR_SRC, PTR_DST, PTR_BLK, ZP_TMP
; ==============================================================================
.proc restore_all_secrets
    rts
.endp



