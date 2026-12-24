; ==============================================================================
; ENGINE/ENEMY.ASM — Enemies (birds) flying from right to left (Players 2 and 3)
; Target: Atari 800XL / 65XE
;
; An enemy belongs to a position in the labyrinth (labyrinths_enemies_*, set in Labirynt
; Studio). It enters from the right when the screen of its position fills the display,
; flies faster than the world scrolls, and so it is gone before the next screen fills the
; display: there is never more than one enemy to show.
; The main loop moves and draws the enemy, the VBI positions it and reads its collisions.
; ==============================================================================

ENEMY_NONE          = 0
ENEMY_FLYING        = 1
ENEMY_HIT           = 2             ; Burnt by the dragon: harmless, fades out

ENEMY_START_X       = 222           ; First color clock right of the visible border
ENEMY_EXIT_X        = 34 - 8        ; The whole enemy is left of the visible border
ENEMY_FADE_FRAMES   = 15            ; Fading runs through the luminances 15..1
ENEMY_NO_POSITION   = $FF
ENEMY_SPEED_MASK    = %00000011     ; Table byte: bits 0-1 speed, bits 2-7 enemy number from 1

HIDDEN_RIGHT_COLS   = 4             ; Columns of the ring buffer right of the display
ENEMY_TAIL_COLS     = 48 - HIDDEN_RIGHT_COLS ; Tail length left when the last screen fills the display

ACTION_LINES        = 11 * 16       ; Scanlines of the action playfield

; Own speed (8.8 color clocks per frame), added to the speed of the scrolling world:
; slow, medium, fast. Below about $00D0 it would not be gone in time at SCROLL_MAX_SPEED.
enemy_speeds_lo     dta <$00E0, <$0140, <$0200
enemy_speeds_hi     dta >$00E0, >$0140, >$0200

enemy_state         dta ENEMY_NONE
enemy_position      dta ENEMY_NO_POSITION ; Position in the labyrinth whose enemy already appeared
enemy_number        dta 0           ; Index into the enemies_* tables
enemy_x_lo          dta 0           ; 8.8 horizontal position
enemy_x_hi          dta 0
enemy_y             dta 0           ; Top scanline (index into the player buffers)
enemy_speed_lo      dta 0
enemy_speed_hi      dta 0
enemy_frame         dta 0
enemy_timer         dta 0           ; Frames left of the animation frame, or of the fading
enemy_burnt         dta 0           ; Latched: missile contacts with Players 2 and 3
enemy_touched       dta 0           ; Latched: dragon contacts with Players 2 and 3

; ==============================================================================
; reset_enemy
; No enemy, and every position of the labyrinth may send its own again.
; The caller clears the player buffers (clear_action_pmg).
; Clobbers: A
; ==============================================================================
.proc reset_enemy
    lda #ENEMY_NONE
    sta enemy_state
    sta enemy_burnt
    sta enemy_touched
    lda #ENEMY_NO_POSITION
    sta enemy_position
    rts
.endp

; ==============================================================================
; update_enemy
; Main loop, once per frame after the world has scrolled.
; Clobbers: A, X, Y, ZP_TMP, PTR_SRC
; ==============================================================================
.proc update_enemy
    ; Which position of the labyrinth fills the display?
    ldx level_tail_cols
    beq @streaming
    cpx #ENEMY_TAIL_COLS + 1
    bcs move_enemy              ; The last screen is still coming in
    ldx lab_total_screens
    bne @position               ; Always taken: a labyrinth has at least one screen
@streaming
    lda incoming_col_idx
    cmp #HIDDEN_RIGHT_COLS
    bcc move_enemy              ; The next screen is not at the display edge yet
    ldx level_screen_pos
@position
    dex
    cpx enemy_position
    beq move_enemy
    stx enemy_position
    jmp spawn_enemy
.endp

; ==============================================================================
; move_enemy
; Moves, animates or fades the current enemy; removes it when it is done.
; Clobbers: A, X, Y, ZP_TMP, PTR_SRC
; ==============================================================================
.proc move_enemy
    lda enemy_state
    beq @done

    ; X -= scroll speed + own speed
    lda enemy_x_lo
    sec
    sbc SCROLL_SPEED
    sta enemy_x_lo
    lda enemy_x_hi
    sbc SCROLL_SPEED+1
    sta enemy_x_hi
    lda enemy_x_lo
    sec
    sbc enemy_speed_lo
    sta enemy_x_lo
    lda enemy_x_hi
    sbc enemy_speed_hi
    sta enemy_x_hi
    cmp #ENEMY_EXIT_X
    bcc remove_enemy

    dec enemy_timer
    lda enemy_state
    cmp #ENEMY_HIT
    beq @fade

    lda enemy_timer
    bne @done
    ldx enemy_number
    lda enemies_frame_duration,x
    sta enemy_timer
    inc enemy_frame
    lda enemy_frame
    cmp enemies_frame_count,x
    bcc @draw
    lda #0
    sta enemy_frame
@draw
    jmp draw_enemy

@fade
    lda enemy_timer
    beq remove_enemy
    sta pal_action_p2           ; White to black
    sta pal_action_p3
@done
    rts
.endp

; ==============================================================================
; remove_enemy
; Clobbers: A, X, Y
; ==============================================================================
.proc remove_enemy
    lda enemy_state
    beq @done
    lda #ENEMY_NONE
    sta enemy_state
    ldx enemy_number
    ldy enemies_height,x
    ldx enemy_y
@clear
    sta P2_ADDR,x
    sta P3_ADDR,x
    inx
    dey
    bne @clear
@done
    rts
.endp

; ==============================================================================
; spawn_enemy
; Starts the enemy of enemy_position, if it has one, at the height of the dragon.
; The enemy then flies straight on: it does not follow the dragon.
; Clobbers: A, X, Y, ZP_TMP, PTR_SRC
; ==============================================================================
.proc spawn_enemy
    jsr remove_enemy

    ldx current_level_idx
    lda labyrinths_enemies_lo,x
    sta PTR_SRC
    lda labyrinths_enemies_hi,x
    sta PTR_SRC+1
    ldy enemy_position
    lda (PTR_SRC),y
    beq @done

    tay
    and #ENEMY_SPEED_MASK
    tax
    lda enemy_speeds_lo,x
    sta enemy_speed_lo
    lda enemy_speeds_hi,x
    sta enemy_speed_hi
    tya
    lsr
    lsr
    tax
    dex
    stx enemy_number

    lda enemies_color_1,x
    sta pal_action_p2
    lda enemies_color_2,x
    sta pal_action_p3
    lda enemies_frame_duration,x
    sta enemy_timer

    lda #0
    sta enemy_frame
    sta enemy_x_lo

    ; Height: centered on the dragon as it is now, kept inside the playfield
    lda enemies_height,x
    lsr
    sta ZP_TMP
    lda #ACTION_TOP_SCANLINE + ACTION_LINES
    sec
    sbc enemies_height,x
    sta enemy_y                 ; Lowest possible top scanline
    lda dragon_y
    clc
    adc #DRAGON_SPRITE_H / 2
    sec
    sbc ZP_TMP
    cmp #ACTION_TOP_SCANLINE
    bcs @not_above
    lda #ACTION_TOP_SCANLINE
@not_above
    cmp enemy_y
    bcs @height_done            ; Too low: stay at the lowest possible top
    sta enemy_y
@height_done

    lda #ENEMY_START_X
    sta enemy_x_hi
    jsr draw_enemy
    lda #ENEMY_FLYING           ; Last: the VBI may come at any time
    sta enemy_state
@done
    rts
.endp

; ==============================================================================
; draw_enemy
; Copies the current animation frame into Players 2 and 3.
; Clobbers: A, X, Y, ZP_TMP, PTR_SRC
; ==============================================================================
.proc draw_enemy
    ldx enemy_number
    lda enemies_height,x
    sta ZP_TMP
    lda enemies_first_frame,x
    clc
    adc enemy_frame
    tay
    lda enemies_frame_lo,y
    sta PTR_SRC
    lda enemies_frame_hi,y
    sta PTR_SRC+1

    ldy #0
    ldx enemy_y
@first
    lda (PTR_SRC),y
    sta P2_ADDR,x
    inx
    iny
    cpy ZP_TMP
    bne @first

    lda PTR_SRC
    clc
    adc ZP_TMP
    sta PTR_SRC
    bcc @no_carry
    inc PTR_SRC+1
@no_carry
    ldy #0
    ldx enemy_y
@second
    lda (PTR_SRC),y
    sta P3_ADDR,x
    inx
    iny
    cpy ZP_TMP
    bne @second
    rts
.endp

; ==============================================================================
; latch_enemy
; First thing in vblank_game: keeps the contacts of the frame just shown (GTIA collects
; them until HITCLR in dli_game_action; the status bars do not add any) and positions the
; enemy for the next frame.
; Clobbers: A
; ==============================================================================
.proc latch_enemy
    lda M0PL
    ora M1PL
    ora M2PL
    ora M3PL
    and #%00001100              ; Players 2 and 3
    sta enemy_burnt
    lda P2PL
    ora P3PL
    and #%00000011              ; Players 0 and 1
    sta enemy_touched

    lda enemy_state
    beq @position               ; ENEMY_NONE = 0: off screen
    lda enemy_x_hi
@position
    sta HPOSP2
    sta HPOSP3
    rts
.endp

; ==============================================================================
; check_enemy_contacts
; VBI during flight: fire burns the enemy (5 points).
; Output: Carry = 1 when the dragon touches a flying enemy
; Clobbers: A, X, Y
; ==============================================================================
.proc check_enemy_contacts
    lda enemy_state
    cmp #ENEMY_FLYING
    bne @no_touch
    lda enemy_burnt
    bne @burn
    lda enemy_touched
    beq @no_touch
    sec
    rts

@burn
    lda #ENEMY_HIT
    sta enemy_state
    lda #ENEMY_FADE_FRAMES
    sta enemy_timer
    lda #SECRET_CLICK_FRAMES
    sta secret_sound_timer
    jsr add_score_5
@no_touch
    clc
    rts
.endp

    icl 'gen/enemy_sprites.asm'
