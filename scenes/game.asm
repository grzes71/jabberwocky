; ==============================================================================
; SCENES/GAME.ASM — Main Gameplay Scene
; Target: 1 line ANTIC Mode 2 (Top Status) + 11 lines ANTIC Mode 5 (Action) + 1 line ANTIC Mode 2 (Bottom Status)
; Sprite: Animated Jabberwocky dragon (Players 0 and 1 overlapped) with 16-bit Phase Accumulator
; ==============================================================================

; --- System & OS Registers ---
.ifndef ATRACT
ATRACT                  = $4D           ; OS Attract Mode timer ($4D)
.endif

; --- Dragon Configuration Constants ---
DRAGON_START_X          = 64            ; Left side of action playfield
DRAGON_START_Y          = 107           ; Centered vertically in ANTIC 5 (32..207)
DRAGON_MIN_Y            = 40            ; Top boundary (first scanline of ANTIC 5, below top status)
DRAGON_MAX_Y            = 190           ; Bottom boundary (above bottom status)
FIRE_LAST_DLI_VCOUNT    = [ACTION_TOP_SCANLINE + 159] / 2 ; VCOUNT of the DLI ending action row 9
FIRE_COLOR_MAX_Y        = ACTION_TOP_SCANLINE + 11 * 16 - 8 ; Lowest flame that ends before the bottom status bar DLI
PRIOR_ACTION            = $31           ; Bit 0: players over playfield, bit 4: 5th player (missiles),
                                        ; bit 5: overlapping players show the OR of their colors
BOTTOM_BAR_P0_X         = 48            ; Left edge of normal playfield text (column 0)
BOTTOM_BAR_M_X          = 120           ; Left edge of score last 2 digits (column 18)
DRAGON_DEATH_TARGET_X   = 48            ; Left edge of visible screen reached on death
DRAGON_DEATH_DURATION   = 100           ; ~2 seconds death sequence (100 frames @ 50Hz)
DEATH_STATE_INACTIVE    = 0             ; Normal gameplay / dragon active
DEATH_STATE_FADING      = 1             ; Fading luminance & moving to left edge
DEATH_STATE_EXPLODING   = 2             ; Explosion sound & effect
DEATH_STATE_CRASH       = 3             ; Wall collision crash sound & effect
EXPLOSION_DURATION      = 24            ; Duration of explosion in frames (~0.5s @ 50Hz)
CRASH_DURATION          = 24            ; Duration of crash sound & sequence (~0.5s @ 50Hz)
DRAGON_GRACE_DISTANCE   = 5             ; Contact with an obstacle forgiven for this scroll distance
                                        ; (color clocks): 5 frames at cruising speed, 2 at maximum

; --- Screen Baking ---
BAKE_STRIP_COLS         = 4             ; Columns of the incoming screen rendered per frame (divides 40)

; --- Dragon Vertical Physics & Inertia (8.8 Fixed-Point) ---
DRAGON_MAX_VEL          = $0180         ; Max vertical velocity (1.5 px/frame)
DRAGON_ACCEL            = $0020         ; Acceleration per frame (smooth buildup)
DRAGON_FRICTION         = $0014         ; Deceleration / coasting drag (inertia)

; --- 16-bit Fixed-Point Animation & Momentum Constants ---
; In 8.8 fixed-point, 1 full frame step = $0100 (256 sub-steps).
; Full 6-frame cycle = 6 * 256 = 1536 ($0600) sub-steps.
; At 50 fps, 30 frames for a hover cycle -> $0600 / 30 = 51.2 = $0033 per tick.
BASE_HOVER_SPEED        = $0033         ; Base hover rate (~5 video frames per animation frame)
MOMENTUM_DIVISOR        = 4             ; Division by 4 for scroll momentum (via 2x LSR)
SCROLL_MAX_SPEED        = $0300         ; Max horizontal scroll velocity (3.0 px/frame)
SCROLL_BASE_SPEED       = $0100         ; Base forward cruising speed (1.0 px/frame)
SCROLL_MIN_SPEED        = $0030         ; Minimum crawl speed when braking
SCROLL_ACCEL            = $0010         ; Scroll acceleration rate when holding Right
SCROLL_BRAKE            = $0024         ; Scroll braking rate when holding Left
SCROLL_DRAG             = $0006         ; Momentum decay towards hover when neutral
SCROLL_COL_THRESHOLD    = $0400         ; 4 color clocks (8 pixels) = 1 Mode 5 column

game_init
    ; Start Gameplay music (Subsong 2, index 1: 04:45)
    lda #MUSIC_GAMEPLAY
    jsr Music_PlaySong

    ; Blank DMA during reconfiguration
    lda #0
    sta SDMCTL
    sta DMACTL

    ; Reset PMG
    jsr disable_pmg

    ; Clear PMG sprite buffers and restore bottom status bar overlay
    jsr clear_action_pmg

    ; Set PMBASE (page $20 = $2000)
    lda #>PM_ADDR
    sta PMBASE

    ; Configure Player 0 and 1 hardware (both layers of the dragon)
    lda #DRAGON_START_X
    sta HPOSP0
    sta HPOSP1
    lda #0
    sta SIZEP0              ; Normal width (8 color clocks)
    sta SIZEP1
    lda pal_action_dragon
    sta PCOLR0
    sta COLPM0

    ; Priority: dragon in front of ALL playfield colors, 5th player mode for missiles, color mixing
    ; Bit 0 ($01): P0..3 > PF0..3 > BAK (dragon is always top foreground, covering all playfield colors)
    ; Bit 4 ($10): 5th player enable (missiles grouped with color from COLPF3)
    ; Bit 5 ($20): where Players 0 and 1 overlap, GTIA shows COLPM0 OR COLPM1 (third dragon color)
    lda #PRIOR_ACTION
    sta GPRIOR
    sta PRIOR

    ; Enable player and missile display in GTIA (bit 0=missiles, bit 1=players)
    lda #3
    sta GRACTL
    sta HITCLR

    ; Reset missile hardware registers and fire state
    lda #0
    sta HPOSM0
    sta HPOSM1
    sta HPOSM2
    sta HPOSM3
    sta SIZEM
    sta AUDCTL
    sta AUDC1
    sta AUDC2
    sta AUDC3
    sta AUDC4
    sta fire_state
    sta fire_frame
    sta fire_timer
    sta fire_prev_y

    ; Initialize Dragon vertical physics variables
    lda #DRAGON_START_Y
    sta dragon_y
    sta dragon_prev_y
    lda #0
    sta dragon_sub_y
    sta dragon_vel_lo
    sta dragon_vel_hi

    ; Initialize 16-bit Animation & Scroll variables
    sta ANIM_PHASE
    sta ANIM_PHASE+1
    lda #<SCROLL_BASE_SPEED
    sta SCROLL_SPEED
    lda #>SCROLL_BASE_SPEED
    sta SCROLL_SPEED+1
    lda #3
    sta hscrol_fine
    sta hscrol_next
    sta HSCROL

    ; Calculate initial ANIM_SPEED = BASE_HOVER_SPEED + (0 / 4)
    jsr update_anim_speed

    ; Use default text font (FONT_ADDR)
    lda #>FONT_ADDR
    sta CHBASE
    sta CHBAS

    ; Set DLIST pointer to main game display list
    lda #<dlist_game
    sta SDLSTL
    sta DLISTL
    lda #>dlist_game
    sta SDLSTH
    sta DLISTH

    ; Start with level 0 in its own action screen colors
    lda #0
    sta current_level_idx
    jsr set_level_colors

    ; Set fallback player/missile colors
    lda pal_action_dragon2
    sta PCOLR1
    sta COLPM1
    lda pal_action_p2
    sta PCOLR2
    sta COLPM2
    lda pal_action_p3
    sta PCOLR3
    sta COLPM3

    ; Initialize flame collision state (clears destroyed bitmasks)
    jsr init_flame_collision

    ; Initialize world level & screens streaming
    jsr init_level_screens

    ; Clear status bar row 0 with 0 (normal space)
    lda #0
    ldx #39
@   sta GAME_STATUS_VRAM,x
    dex
    bpl @-

    ; Clear status bar row 1 with $80 (inverse space)
    lda #$80
    ldx #39
@   sta GAME_STATUS_VRAM+40,x
    dex
    bpl @-

    ; Enable inverse video in CHACTL
    lda #2
    sta CHACTL

    ; Initialize dragon energy bar (row 0) and counters
    jsr init_energy_bar
    lda #0
    sta GAME_OVER_REASON
    sta dragon_dying
    sta dragon_recharging
    sta dragon_hit_pending
    sta dragon_p0pf
    sta flame_m_pf
    sta death_timer
    sta death_move_timer
    sta HITCLR

    lda #DRAGON_START_X
    sta dragon_x
    lda #DRAGON_START_Y
    sta dragon_y
    lda #DRAGON_COLOR_1
    sta pal_action_dragon
    lda #DRAGON_COLOR_2
    sta pal_action_dragon2

    ; Compute initial dragon energy frames (~30 seconds) based on PAL/NTSC
    jsr calc_energy_frames
    ; Initialize game status values (LEVEL, LIVES, SCORE, SHOTS)
    lda #1
    sta LEVEL
    sta SHOTS                   ; Initial dragon fire shots = 1
    lda #3
    sta LIVES
    lda #LIVES_BLINK_PERIOD
    sta lives_blink_timer
    lda #0
    sta lives_blink_state
    lda #0
    ldx #3                      ; Score is now 4 digits (0..3)
@init_score
    sta SCORE,x
    dex
    bpl @init_score

    ; Draw initial bottom status bar (row 1)
    jsr draw_bottom_status

    ; Initialize charset animations state
    jsr init_charset_animation

    ; Initial render of dragon sprite into Player 0 and 1 buffers
    jsr render_dragon

    ; Set initial DLI vector (points to top status bar handler)
    ; Start game with the centered level name screen (fade in / out)
    jsr show_level_name_screen
    rts

game_run
    ; 1. Check if game over already triggered
    lda GAME_OVER_REASON
    bne @exit_to_game_over

    ; 2. Check START console key to exit to Game Over
    lda CONSOL
    and #$01
    bne @not_start

    lda #REASON_PLAYER_QUIT
    sta GAME_OVER_REASON

@exit_to_game_over
    ; Disable DLI before leaving scene
    lda #$40                    ; VBLANK only, DLI disabled
    sta NMIEN

    ; Restore default deferred VBLANK vector
    ldy #<XITVBV
    ldx #>XITVBV
    lda #7                      ; Deferred VBLANK
    jsr SETVBV

    jsr disable_pmg
    lda #STATE_GAME_OVER
    sta game_state
    rts

@run_level_name
    jsr update_level_name_screen
    rts

@run_bonus_countdown
    jsr update_bonus_countdown
    jsr update_bonus_sound
    jsr render_dragon
    rts

@not_start
    ; Reset OS Attract Mode timer to prevent color shifting during gameplay
    lda #0
    sta ATRACT

    ; Check if currently on level name screen substate
    lda game_substate
    beq @run_level_name
    cmp #SUBSTATE_BONUS_COUNTDOWN
    beq @run_bonus_countdown

    ; Execute any deferred screen bake from previous screen transition
    jsr execute_pending_bake

    ; 3. Check if dragon is in death sequence
    lda dragon_dying
    beq @dragon_controls_active

    ; Dragon is dying: update death sequence (controls disabled)
    jsr update_dragon_death
    lda GAME_OVER_REASON
    bne @exit_to_game_over
    lda game_substate
    beq @death_substate_done
    jmp @render_frame
@death_substate_done
    rts

@dragon_controls_active
    ; 4. Check FIRE button to trigger fire breathing
    lda fire_pressed
    beq @not_fire
    lda #0
    sta fire_pressed
    lda fire_state
    bne @not_fire           ; If already firing, ignore subsequent press
    lda SHOTS
    beq @not_fire           ; If no shots remaining, cannot fire!
    dec SHOTS
    jsr update_bottom_status ; Update shots display immediately
    jsr start_fire

@not_fire

    ; 2. Read Joystick 0 (STICK0) — Vertical movement with acceleration & inertia
    ; Bit 0 = 0: UP pushed -> Accelerate UP (subtract ACCEL from velocity)
    lda STICK0
    and #$01
    bne @check_down

    ; Accelerate UP: vel -= DRAGON_ACCEL
    lda dragon_vel_lo
    sec
    sbc #<DRAGON_ACCEL
    sta dragon_vel_lo
    lda dragon_vel_hi
    sbc #>DRAGON_ACCEL
    sta dragon_vel_hi

    ; Clamp to -DRAGON_MAX_VEL ($FE80 = -$0180)
    lda dragon_vel_hi
    bpl @up_clamp_ok
    cmp #>$FE80
    bne @chk_hi_up
    lda dragon_vel_lo
    cmp #<$FE80
@chk_hi_up
    bcs @up_clamp_ok
    lda #<$FE80
    sta dragon_vel_lo
    lda #>$FE80
    sta dragon_vel_hi
@up_clamp_ok
    jmp @vert_physics_done

@check_down
    ; Bit 1 = 0: DOWN pushed -> Accelerate DOWN (add ACCEL to velocity)
    lda STICK0
    and #$02
    bne @apply_friction

    ; Accelerate DOWN: vel += DRAGON_ACCEL
    lda dragon_vel_lo
    clc
    adc #<DRAGON_ACCEL
    sta dragon_vel_lo
    lda dragon_vel_hi
    adc #>DRAGON_ACCEL
    sta dragon_vel_hi

    ; Clamp to +DRAGON_MAX_VEL ($0180)
    lda dragon_vel_hi
    bmi @dn_clamp_ok
    cmp #>$0180
    bne @chk_hi_dn
    lda dragon_vel_lo
    cmp #<$0180
@chk_hi_dn
    bcc @dn_clamp_ok
    lda #<$0180
    sta dragon_vel_lo
    lda #>$0180
    sta dragon_vel_hi
@dn_clamp_ok
    jmp @vert_physics_done

@apply_friction
    ; Neither UP nor DOWN pushed -> Coasting / Inertia (apply friction towards 0)
    lda dragon_vel_hi
    bne @coast_active
    lda dragon_vel_lo
    beq @vert_physics_done

@coast_active
    lda dragon_vel_hi
    bmi @coast_upward

    ; Moving downward (positive velocity) -> subtract friction
    lda dragon_vel_lo
    sec
    sbc #<DRAGON_FRICTION
    sta dragon_vel_lo
    lda dragon_vel_hi
    sbc #>DRAGON_FRICTION
    sta dragon_vel_hi
    bpl @vert_physics_done
    lda #0
    sta dragon_vel_lo
    sta dragon_vel_hi
    jmp @vert_physics_done

@coast_upward
    ; Moving upward (negative velocity) -> add friction
    lda dragon_vel_lo
    clc
    adc #<DRAGON_FRICTION
    sta dragon_vel_lo
    lda dragon_vel_hi
    adc #>DRAGON_FRICTION
    sta dragon_vel_hi
    bmi @vert_physics_done
    lda #0
    sta dragon_vel_lo
    sta dragon_vel_hi

@vert_physics_done
    ; Apply 16-bit velocity to 8.8 vertical position
    lda dragon_sub_y
    clc
    adc dragon_vel_lo
    sta dragon_sub_y
    lda dragon_y
    adc dragon_vel_hi
    sta dragon_y

    ; Boundary check and clamping:
    lda dragon_y
    cmp #DRAGON_MIN_Y
    bcs @chk_bottom
    lda #DRAGON_MIN_Y
    sta dragon_y
    lda #0
    sta dragon_sub_y
    sta dragon_vel_lo
    sta dragon_vel_hi
    jmp @check_scroll

@chk_bottom
    cmp #DRAGON_MAX_Y
    bcc @check_scroll
    beq @check_scroll
    lda #DRAGON_MAX_Y
    sta dragon_y
    lda #0
    sta dragon_sub_y
    sta dragon_vel_lo
    sta dragon_vel_hi

@check_scroll
    ; 3. Read Joystick 0 (STICK0) — Horizontal momentum & scroll speed control
    ; Bit 3 = 0: RIGHT pushed -> Accelerate forward (increase SCROLL_SPEED)
    lda STICK0
    and #$08
    bne @check_scroll_left

    ; Accelerate scroll speed: SCROLL_SPEED += SCROLL_ACCEL
    lda SCROLL_SPEED
    clc
    adc #<SCROLL_ACCEL
    sta SCROLL_SPEED
    lda SCROLL_SPEED+1
    adc #>SCROLL_ACCEL
    sta SCROLL_SPEED+1

    ; Clamp to SCROLL_MAX_SPEED ($0300 = 3.0 px/frame)
    cmp #>SCROLL_MAX_SPEED
    bne @chk_scr_hi
    lda SCROLL_SPEED
    cmp #<SCROLL_MAX_SPEED
@chk_scr_hi
    bcc @scroll_right_ok
    lda #<SCROLL_MAX_SPEED
    sta SCROLL_SPEED
    lda #>SCROLL_MAX_SPEED
    sta SCROLL_SPEED+1
@scroll_right_ok
    jmp @scroll_updated

@check_scroll_left
    ; Bit 2 = 0: LEFT pushed -> Brake / decelerate (decrease SCROLL_SPEED)
    lda STICK0
    and #$04
    bne @scroll_neutral

    ; Brake scroll speed: SCROLL_SPEED -= SCROLL_BRAKE
    lda SCROLL_SPEED
    sec
    sbc #<SCROLL_BRAKE
    sta SCROLL_SPEED
    lda SCROLL_SPEED+1
    sbc #>SCROLL_BRAKE
    sta SCROLL_SPEED+1

    ; Clamp to minimum speed SCROLL_MIN_SPEED
    lda SCROLL_SPEED+1
    bmi @clamp_min_speed
    bne @scroll_updated
    lda SCROLL_SPEED
    cmp #<SCROLL_MIN_SPEED
    bcs @scroll_updated
@clamp_min_speed
    lda #<SCROLL_MIN_SPEED
    sta SCROLL_SPEED
    lda #>SCROLL_MIN_SPEED
    sta SCROLL_SPEED+1
    jmp @scroll_updated

@scroll_neutral
    ; Neither Left nor Right held -> Coasting / momentum decay towards SCROLL_BASE_SPEED
    lda SCROLL_SPEED+1
    cmp #>SCROLL_BASE_SPEED
    bne @cmp_neutral_hi
    lda SCROLL_SPEED
    cmp #<SCROLL_BASE_SPEED
@cmp_neutral_hi
    beq @scroll_updated             ; Exactly at base speed
    bcs @drag_down                  ; Faster than base speed -> decelerate

    ; Slower than base speed -> gently accelerate towards base speed
    lda SCROLL_SPEED
    clc
    adc #<SCROLL_DRAG
    sta SCROLL_SPEED
    lda SCROLL_SPEED+1
    adc #>SCROLL_DRAG
    sta SCROLL_SPEED+1
    ; Don't overshoot
    lda SCROLL_SPEED+1
    cmp #>SCROLL_BASE_SPEED
    bne @chk_neutral_acc_hi
    lda SCROLL_SPEED
    cmp #<SCROLL_BASE_SPEED
@chk_neutral_acc_hi
    bcc @scroll_updated
    lda #<SCROLL_BASE_SPEED
    sta SCROLL_SPEED
    lda #>SCROLL_BASE_SPEED
    sta SCROLL_SPEED+1
    jmp @scroll_updated

@drag_down
    lda SCROLL_SPEED
    sec
    sbc #<SCROLL_DRAG
    sta SCROLL_SPEED
    lda SCROLL_SPEED+1
    sbc #>SCROLL_DRAG
    sta SCROLL_SPEED+1
    ; Don't undershoot
    lda SCROLL_SPEED+1
    cmp #>SCROLL_BASE_SPEED
    bne @chk_neutral_drag_hi
    lda SCROLL_SPEED
    cmp #<SCROLL_BASE_SPEED
@chk_neutral_drag_hi
    bcs @scroll_updated
    lda #<SCROLL_BASE_SPEED
    sta SCROLL_SPEED
    lda #>SCROLL_BASE_SPEED
    sta SCROLL_SPEED+1

@scroll_updated
    ; 4. Recalculate dynamic ANIM_SPEED = BASE_HOVER_SPEED + (SCROLL_SPEED / 4)
    jsr update_anim_speed

    ; Update world playfield scrolling & level streaming
    jsr update_world_scrolling
    jsr update_enemy

    ; Update fire breathing animation & sound
    jsr update_fire
    jsr update_fire_sound

@render_frame
    ; Update bottom status bar display (handles blinking when LIVES == 1)
    jsr update_bottom_status

    ; Update secret collected pickup chime sound and bonus sound
    jsr update_secret_sound
    jsr update_bonus_sound

    ; 5. Commit/render sprite to Player 0 and 1 buffers & missiles to M_ADDR
    jsr render_dragon
    jsr render_fire
    rts

; ==============================================================================
; DYNAMIC ANIMATION SPEED CALCULATION
; Formula: ANIM_SPEED = BASE_HOVER_SPEED + (SCROLL_SPEED / MOMENTUM_DIVISOR)
; MOMENTUM_DIVISOR = 4 (implemented via 2-bit right shift)
; ==============================================================================
update_anim_speed
    ; 16-bit right shift by 2: (SCROLL_SPEED / 4)
    lda SCROLL_SPEED+1              ; Load high byte of scroll speed
    lsr                             ; Shift right, carry = bit 0
    sta ZP_TMP                      ; Store intermediate shifted high byte
    lda SCROLL_SPEED                ; Load low byte of scroll speed
    ror                             ; Rotate right with carry from high byte
    lsr ZP_TMP                      ; Shift right second time (divisor = 4)
    ror                             ; Rotate right second time
    ; A holds low byte of (SCROLL_SPEED / 4)
    ; ZP_TMP holds high byte of (SCROLL_SPEED / 4)

    ; Add BASE_HOVER_SPEED (16-bit ADC)
    clc                             ; Clear carry before addition
    adc #<BASE_HOVER_SPEED          ; Add base hover low byte ($33)
    sta ANIM_SPEED                  ; Store in ANIM_SPEED Low Byte
    lda ZP_TMP
    adc #>BASE_HOVER_SPEED          ; Add base hover high byte ($00) + carry
    sta ANIM_SPEED+1                ; Store in ANIM_SPEED High Byte
    rts

; ==============================================================================
; VBLANK ANIMATION STEP — 16-bit Phase Accumulator (Optimized 8-Frame Bitmask)
; Performs ANIM_PHASE = ANIM_PHASE + ANIM_SPEED via 16-bit ADC
; Applies bitwise mask AND #%00000111 (AND #7) on High Byte to wrap across 8 frames
; Stores masked High Byte back to memory and returns X as safe index (0..7)
; ==============================================================================
vblank_anim_step
    clc                             ; Clear carry before 16-bit addition
    lda ANIM_PHASE                  ; Low Byte of accumulator (fractional phase)
    adc ANIM_SPEED                  ; Add Low Byte of step rate
    sta ANIM_PHASE                  ; Store updated fractional phase

    lda ANIM_PHASE+1                ; High Byte of accumulator (frame index)
    adc ANIM_SPEED+1                ; Add High Byte of step rate + carry

    ; Power-of-two frame wrap (8 frames: indices 0 to 7) via single bitwise mask
    and #%00000111                  ; Mask High Byte to 0..7 (replaces CMP/SBC check)
    sta ANIM_PHASE+1                ; Store masked frame index back to memory

    tax                             ; X = safe animation frame index (0..7)
    rts

; ==============================================================================
; set_level_colors
; Sets the action screen colors of the labyrinth current_level_idx (chosen in
; Labirynt Studio, compiled from world/project.yaml). The background is common.
; Clobbers: A, X
; ==============================================================================
.proc set_level_colors
    ldx current_level_idx
    lda labyrinths_color_pf0,x
    sta pal_action_pf0
    sta COLOR0
    sta COLPF0
    lda labyrinths_color_pf1,x
    sta pal_action_pf1
    sta COLOR1
    sta COLPF1
    lda labyrinths_color_pf2,x
    sta pal_action_pf2
    sta COLOR2
    sta COLPF2
    lda labyrinths_color_pf3,x
    sta pal_action_breath
    sta COLOR3
    sta COLPF3
    lda world_color_bk
    sta pal_action_bk
    sta COLOR4
    sta COLBK
    rts
.endp

; ==============================================================================
; clear_action_pmg
; Clears all Player 0, 1, 2, 3 and Missile buffers in RAM ($2300-$27FF),
; then restores the 8-line $FF bottom status bar overlay at bot_bar_pmg_y.
; Prevents leftover/ghost sprites when transitioning levels or respawning.
; Clobbers: A, X, Y
; ==============================================================================
.proc clear_action_pmg
    ldx #0
    lda #0
@clr_loop
    sta P0_ADDR,x
    sta P1_ADDR,x
    sta P2_ADDR,x
    sta P3_ADDR,x
    sta M_ADDR,x
    inx
    bne @clr_loop

    ; Fill 8 lines of Player 0, 1, 2, 3 and Missiles with $FF for bottom status bar overlay
    ldx bot_bar_pmg_y
    ldy #7
    lda #$FF
@fill_p_bot
    sta P0_ADDR,x
    sta P1_ADDR,x
    sta P2_ADDR,x
    sta P3_ADDR,x
    sta M_ADDR,x
    inx
    dey
    bpl @fill_p_bot
    rts
.endp

; ==============================================================================
; RENDER DRAGON — Clears previous sprite lines and copies current frame to P0 and P1
; Synchronized with VBLANK at top of frame to prevent visual tearing
; Uses frame pointer lookup tables to rapidly fetch frame starting addresses
; Frame data: DRAGON_SPRITE_H bytes of Player 0, then DRAGON_SPRITE_H bytes of Player 1
; ==============================================================================
render_dragon
    ; Clear previous sprite lines in Player 0 and 1 RAM
    ldx dragon_prev_y
    lda #0
    ldy #DRAGON_SPRITE_H
@   sta P0_ADDR,x
    sta P1_ADDR,x
    inx
    dey
    bne @-

    ; If dragon is exploding or crashing, skip drawing new sprite (dragon is vaporized/destroyed)
    lda dragon_dying
    cmp #DEATH_STATE_EXPLODING
    beq @keep_p_bot_overlay
    cmp #DEATH_STATE_CRASH
    beq @keep_p_bot_overlay

    ; Advance 16-bit Phase Accumulator (returns X = safe frame index 0..7)
    jsr vblank_anim_step

    ; Rapidly fetch frame starting address via Low/High pointer lookup tables
    lda dragon_frame_tbl_lo,x
    sta PTR_SRC
    lda dragon_frame_tbl_hi,x
    sta PTR_SRC+1

    ; Copy both layers of current frame into P0_ADDR / P1_ADDR + dragon_y
    ldx dragon_y
    stx dragon_prev_y               ; Update prev_y for next frame's erasure
    ldy #0
@   lda (PTR_SRC),y
    sta P0_ADDR,x
    inx
    iny
    cpy #DRAGON_SPRITE_H
    bne @-
    ldx dragon_y                    ; Second layer follows the first one (Y continues)
@   lda (PTR_SRC),y
    sta P1_ADDR,x
    inx
    iny
    cpy #DRAGON_SPRITE_H * 2
    bne @-

@keep_p_bot_overlay
    ; Ensure bottom status bar overlay stays $FF for Players 0, 1, 2, 3 and Missiles
    ldx bot_bar_pmg_y
    ldy #7
    lda #$FF
@keep_p_bot
    sta P0_ADDR,x
    sta P1_ADDR,x
    sta P2_ADDR,x
    sta P3_ADDR,x
    sta M_ADDR,x
    inx
    dey
    bpl @keep_p_bot
    rts

; ==============================================================================
; BOTTOM STATUS BAR SYSTEM
; Displays LEVEL, SCORE (4 digits), LIVES, and SHOTS on status bar row 1
; Layout: "LEVEL:01  SCORE:0000  LIVES:03  SHOTS:01" (40 chars)
; ==============================================================================
draw_bottom_status
    lda #<status_bottom_txt
    sta PTR_SRC
    lda #>status_bottom_txt
    sta PTR_SRC+1
    ldx #1
    jsr print_status_line
    ; Fall through to update_bottom_status

update_bottom_status
    ; Update LEVEL 2 digits (columns 6..7 -> GAME_STATUS_VRAM + 46..47)
    lda LEVEL
    jsr format_2digits
    stx GAME_STATUS_VRAM + 46   ; Tens
    sta GAME_STATUS_VRAM + 47   ; Units

    ; Update SCORE 4 digits (columns 16..19 -> GAME_STATUS_VRAM + 56..59)
    ldx #0
@score_loop
    lda SCORE,x
    clc
    adc #$90
    sta GAME_STATUS_VRAM + 56,x
    inx
    cpx #4
    bne @score_loop

    ; Update LIVES 2 digits (columns 28..29 -> GAME_STATUS_VRAM + 68..69)
    lda LIVES
    jsr format_2digits
    stx GAME_STATUS_VRAM + 68   ; Tens
    sta GAME_STATUS_VRAM + 69   ; Units

    ; Check if LIVES == 1 for blinking
    lda LIVES
    cmp #1
    bne @lives_steady

    ; LIVES == 1: Blink digit every half second (25 frames @ 50Hz)
    dec lives_blink_timer
    bne @lives_draw_blink
    lda #LIVES_BLINK_PERIOD
    sta lives_blink_timer
    lda lives_blink_state
    eor #1
    sta lives_blink_state

@lives_draw_blink
    lda lives_blink_state
    bne @lives_blank

    ; State 0: visible '1' ($91)
    lda #$91
    sta GAME_STATUS_VRAM + 69
    jmp @update_shots

@lives_blank
    ; State 1: hidden / inverse blank space ($80)
    lda #$80
    sta GAME_STATUS_VRAM + 69
    jmp @update_shots

@lives_steady
    ; LIVES != 1: always steady, reset blink state & timer
    lda #LIVES_BLINK_PERIOD
    sta lives_blink_timer
    lda #0
    sta lives_blink_state

@update_shots
    ; Update SHOTS 2 digits (columns 38..39 -> GAME_STATUS_VRAM + 78..79)
    lda SHOTS
    jsr format_2digits
    stx GAME_STATUS_VRAM + 78   ; Tens
    sta GAME_STATUS_VRAM + 79   ; Units
    rts

; Helper subroutine: converts A (0..99) to inverted ANTIC display codes
; Returns: X = tens digit ($90..$99), A = units digit ($90..$99)
format_2digits
    ldx #0
@div10_loop
    cmp #10
    bcc @div10_done
    sec
    sbc #10
    inx
    bne @div10_loop
@div10_done
    tay                 ; Y = units (0..9)
    txa                 ; A = tens (0..9)
    clc
    adc #$90
    tax                 ; X = inverted tens character code
    tya                 ; A = units (0..9)
    clc
    adc #$90            ; A = inverted units character code
    rts

; Print text string to status bar row (X = 0 or 1)
; String format: [1 byte length, followed by internal display codes]
print_status_line
    lda status_line_lo,x
    sta PTR_DST
    lda #>GAME_STATUS_VRAM
    sta PTR_DST+1

    ldy #0
    lda (PTR_SRC),y
    beq @print_done
    tax                 ; X = length counter

    ldy #1
@   lda (PTR_SRC),y
    ora #$80            ; Inverted video text (bit 7 = 1)
    dey
    sta (PTR_DST),y     ; Store inverted character in VRAM
    iny
    iny
    dex
    bne @-

@print_done
    rts

; ==============================================================================
; FIRE BREATHING SYSTEM (4 PMG Missiles M0..M3)
; ==============================================================================

start_fire
    lda #1
    sta fire_state          ; State: 1 = EXPANDING
    lda #0
    sta fire_frame          ; Start at Frame 0
    tax
    lda fire_duration_tbl,x ; Initial frame duration (7 frames)
    sta fire_timer
    rts

update_fire
    lda fire_state
    bne @uf_active
    rts

@uf_active
    dec fire_timer
    bne @uf_done

    ; Timer expired, advance state machine
    lda fire_state
    cmp #1                  ; Expanding?
    beq @advance_expand
    cmp #2                  ; Peak hold?
    beq @advance_peak
    ; Otherwise: Retracting (3)
    jmp @advance_retract

@advance_expand
    inc fire_frame
    lda fire_frame
    cmp #7
    bne @set_expand_timer
    ; Reached frame 7 (Peak!)
    lda #2
    sta fire_state          ; State: 2 = PEAK HOLD
    lda #2
    sta fire_timer          ; Hold peak for 2 frames
    rts

@set_expand_timer
    ldx fire_frame
    lda fire_duration_tbl,x
    sta fire_timer
    rts

@advance_peak
    ; Peak hold finished, start retracting
    lda #3
    sta fire_state          ; State: 3 = RETRACTING
    lda #6
    sta fire_frame
    ldx #6
    lda fire_duration_tbl,x ; 1 frame
    sta fire_timer
    rts

@advance_retract
    lda fire_frame
    beq @retract_done       ; Frame 0 finished -> extinguish
    dec fire_frame
    ldx fire_frame
    lda fire_duration_tbl,x
    sta fire_timer
    rts

@retract_done
    lda #0
    sta fire_state
    rts

@uf_done
    rts

; Render fire: updates M_ADDR and GTIA registers (HPOSM0..3, SIZEM)
render_fire
    ; If fire was previously rendered, clear previous 7 lines in M_ADDR
    lda fire_prev_y
    beq @check_active
    tax
    lda #0
    ldy #7
@   sta M_ADDR,x
    inx
    dey
    bne @-

@check_active
    lda fire_state
    bne @render_active
    ; Inactive: clear HPOSM0..3 and SIZEM. The DLIs read fire_prev_y, so a burning flame never sets it to 0
    lda #0
    sta fire_prev_y
    sta cur_hposm0
    sta cur_hposm1
    sta cur_hposm2
    sta cur_hposm3
    sta cur_sizem
    sta HPOSM0
    sta HPOSM1
    sta HPOSM2
    sta HPOSM3
    sta SIZEM
    rts

@render_active
    ; The fire starts at the hot spot of the displayed dragon frame (set in Sprite Studio)
    lda ANIM_PHASE+1
    and #$07
    tay
    lda dragon_x                ; Color clock of the hot spot
    clc
    adc dragon_frame_hotspot_x,y
    sta ZP_TMP

    ; Destination Y: the middle of the 7 flame scanlines lies on the hot spot
    lda dragon_y
    clc
    adc dragon_frame_hotspot_y,y
    sec
    sbc #3
    sta fire_prev_y
    tax

    ; Fetch flame pattern start index
    ldy fire_frame
    lda fire_pattern_idx,y
    tay

    ; Copy 7 scanlines into M_ADDR
    lda fire_pattern_data,y
    sta M_ADDR,x
    inx
    iny
    lda fire_pattern_data,y
    sta M_ADDR,x
    inx
    iny
    lda fire_pattern_data,y
    sta M_ADDR,x
    inx
    iny
    lda fire_pattern_data,y
    sta M_ADDR,x
    inx
    iny
    lda fire_pattern_data,y
    sta M_ADDR,x
    inx
    iny
    lda fire_pattern_data,y
    sta M_ADDR,x
    inx
    iny
    lda fire_pattern_data,y
    sta M_ADDR,x

    ; Set SIZEM from table
    ldx fire_frame
    lda fire_sizem_tbl,x
    sta cur_sizem
    sta SIZEM

    ; Compute and set HPOSM0..3 = hot spot + offset (or 0 if inactive)
    lda fire_off_m0,x
    beq @m0_off
    clc
    adc ZP_TMP
@m0_off
    sta cur_hposm0
    sta HPOSM0

    lda fire_off_m1,x
    beq @m1_off
    clc
    adc ZP_TMP
@m1_off
    sta cur_hposm1
    sta HPOSM1

    lda fire_off_m2,x
    beq @m2_off
    clc
    adc ZP_TMP
@m2_off
    sta cur_hposm2
    sta HPOSM2

    lda fire_off_m3,x
    beq @m3_off
    clc
    adc ZP_TMP
@m3_off
    sta cur_hposm3
    sta HPOSM3
    rts

; ==============================================================================
; FIRE BREATHING SOUND SYSTEM (POKEY Channels 1 & 2)
; Channel 1: Low-frequency roaring rumble (5-bit + 17-bit noise, distortion $0x)
; Channel 2: Rushing flame burst / wind hiss (17-bit noise, distortion $8x)
; Dynamic volume and frequency tracking fire_frame with micro-jitter turbulence
; ==============================================================================
update_fire_sound
    lda fire_state
    bne @snd_active
    rts

@snd_active
    ldx fire_frame                  ; Current animation frame (0..7)

    ; --- Channel 1: Deep Roaring Rumble ---
    lda RTCLOK+2
    and #$03                        ; 0..3 micro-jitter for organic turbulence
    clc
    adc fire_snd_audf1,x
    sta AUDF1
    lda fire_snd_audc1,x            ; Volume (0..15) with distortion $00
    sta AUDC1

    ; --- Channel 2: Rushing Flame Hiss ---
    lda RTCLOK+2
    eor #$05
    and #$03                        ; Independent micro-jitter
    clc
    adc fire_snd_audf2,x
    sta AUDF2
    lda fire_snd_audc2,x            ; Volume (0..15) with distortion $80
    sta AUDC2
    rts

; ==============================================================================
; DLI ROUTINES FOR GAMEPLAY SCREEN
; DLI 1: Before top status bar -> Set 8-scanline color bar gradient for text/bar
; DLI 2: After top status bar -> Restore action playfield palette (colors 0..4)
; DLI 3: Before bottom status bar -> Set 8-scanline color bar gradient for bottom status
; ==============================================================================

dli_game_top
    pha                         ; [3] (3) Save accumulator
    txa                         ; [2] (5)
    pha                         ; [3] (8) Save X register

    lda #>FONT_ADDR             ; [2] (10) Text font for status bar
    sta CHBASE                  ; [4] (14)
    lda pal_top_bk              ; [4] (18) Top status background: blue
    sta COLPF2                  ; [4] (22) In Mode 2 (normal text): COLPF2 = background
    lda #<dli_game_action       ; [2] (24) Chain to DLI 2 (restore action palette)
    sta VDSLST                  ; [4] (28)
    lda #>dli_game_action       ; [2] (30)
    sta VDSLST+1                ; [4] (34)

    ldx #0                      ; [2] (36) Initialize scanline index (0..7)
@top_bar_loop
    lda pal_top_bar,x           ; [4] (40) Load color value for current scanline
    sta WSYNC                   ; [4] (44) Wait for horizontal sync
    sta COLPF1                  ; [4] (4)  Set character luminance at start of scanline
    inx                         ; [2] (6)
    cpx #8                      ; [2] (8)
    bne @top_bar_loop           ; [3/2] (11/10) Loop across 8 scanlines of Mode 2

    pla                         ; [4] (14)
    tax                         ; [2] (16) Restore X register
    pla                         ; [4] (20) Restore accumulator
    rti                         ; [6] (26) Return from interrupt

dli_game_action
    pha                         ; [3] (3) Save accumulator
    sta WSYNC                   ; [4] (7) Wait for horizontal sync

    lda #>GAME_FONT_ADDR        ; [2] (9) Action playfield character set
    sta CHBASE                  ; [4] (13)

    ; Restore Player 0/1 hardware registers for dragon (latch_enemy has positioned P2/P3 in the VBI)
    ; (COLPM1 is still the one set by vblank_game: only dli_game_bottom changes it)
    lda dragon_x                ; [4] (17) Position of both dragon layers
    sta HPOSP0                  ; [4] (21)
    sta HPOSP1
    lda #0                      ; [2] (23) Normal width (1x)
    sta SIZEP0                  ; [4] (27)
    sta SIZEP1                  ; [4] (31)
    sta SIZEP2                  ; [4] (35)
    sta SIZEP3

    ; Restore missiles from active fire state
    lda cur_sizem
    sta SIZEM
    lda cur_hposm0
    sta HPOSM0
    lda cur_hposm1
    sta HPOSM1
    lda cur_hposm2
    sta HPOSM2
    lda cur_hposm3
    sta HPOSM3

    ; Restore entire action playfield palette from memory cells
    lda pal_action_dragon       ; [4] (47) Player 0: Dragon body
    sta COLPM0                  ; [4] (51)
    lda pal_action_breath       ; [4] (55) Missiles (5th player): Dragon breath / flame
    sta COLPF3                  ; [4] (59)
    lda pal_action_pf0          ; [4] (63) Playfield color 0
    sta COLPF0                  ; [4] (67)
    lda pal_action_pf1          ; [4] (71) Playfield color 1
    sta COLPF1                  ; [4] (75)
    lda pal_action_pf2          ; [4] (79) Playfield color 2
    sta COLPF2                  ; [4] (83)
    lda pal_action_bk           ; [4] (87) Background color & border
    sta COLBK                   ; [4] (91)

    ; Ensure dragon is strictly in front of all playfield colors in action area
    lda #PRIOR_ACTION
    sta PRIOR

    sta HITCLR                  ; [4] (95) Clear collision latches right before action area starts

    ; While the dragon breathes fire, every action row but the last one ends with a DLI that looks for the flame.
    ; Only this DLI changes the row flags, so they always agree with the DLI chain of the frame.
    lda fire_state
    ora fire_prev_y
    bne @fire_rows
    lda fire_dli_on
    beq @no_fire_rows
    lda #DL_MODE_5 | DL_LMS | DL_HSCROL
    jsr set_action_row_modes
    lda #0
    sta fire_dli_on
@no_fire_rows
    lda #<dli_game_bottom       ; Chain to DLI 3 (bottom status)
    sta VDSLST
    lda #>dli_game_bottom
    sta VDSLST+1
    pla
    rti

@fire_rows
    lda fire_dli_on
    bne @fire_rows_set
    lda #DL_MODE_5 | DL_LMS | DL_HSCROL | DL_DLI
    sta fire_dli_on
    jsr set_action_row_modes
@fire_rows_set
    lda #<dli_fire_row
    sta VDSLST
    lda #>dli_fire_row
    sta VDSLST+1
    txa
    pha
    ldx #[ACTION_TOP_SCANLINE - 1] / 2 ; The first row may hold the flame as well
    jmp fire_row_check

; Write ANTIC mode A to action rows 0..9 (clobbers nothing else)
set_action_row_modes
    :10 sta dlist_game_action_lms + 3 * #
    rts

; ------------------------------------------------------------------------------
; Fire colors: the missiles show COLPF3, so it is rewritten while the beam crosses the flame
; (yellow at the mouth, then orange and red) and restored right behind it.
; Refresh and playfield DMA leave one CPU cycle in four there, enough for one color change per scanline,
; so the third color comes from the outer scanlines of the flame (see pal_fire_left / pal_fire_right).
; The DLI runs on the last scanline of each action row. When the flame starts 4..19 scanlines
; below, it waits for it and colors its 7 scanlines; the next DLI handles a lower flame.
; ------------------------------------------------------------------------------
; One flame scanline: left color before the flame, right color inside it, playfield color behind it.
; The cycle count up to STX, set with 4 or 5 cycles of padding, decides where the color changes.
fire_scanline .macro padding
    sta WSYNC
    ldx pal_fire_right,y
    lda pal_fire_left,y
    sta COLPF3
    lda pal_action_breath
    dey
    .if :padding = 5
    cmp FIRE_LINES              ; 3 cycles, result unused
    .else
    nop
    .endif
    nop
    stx COLPF3
    sta COLPF3
.endm

dli_fire_row
    pha
    txa
    pha
    ldx VCOUNT
fire_row_check                  ; In: X = VCOUNT of this DLI (its scanline is 2 * X + 1); A and X on the stack
    txa
    asl
    sec
    sbc fire_prev_y             ; $EC..$FB: the flame starts 4..19 scanlines below
    cmp #$EC
    bcc @no_flame_here
    cmp #$FC
    bcs @no_flame_here
    eor #$FF
    sec
    sbc #4
    sta FIRE_LINES              ; Scanlines between the synchronization point and the flame (0..15)
    lda fire_prev_y
    cmp #FIRE_COLOR_MAX_Y + 1
    bcc @color_flame
@no_flame_here
    cpx #FIRE_LAST_DLI_VCOUNT
@chain                          ; In: C = 1 when the last row DLI is over
    bcc @row_done
    lda #<dli_game_bottom       ; The next DLI belongs to the bottom status bar
    sta VDSLST
    lda #>dli_game_bottom
    sta VDSLST+1
@row_done
    pla
    tax
    pla
    rti

@color_flame
    tya
    pha
    lda #$40                    ; The flame may cross the DLI of the next row: keep it out
    sta NMIEN

    ; Flame scanlines before the next character row starts: its first scanline leaves no CPU time
    lda #13
    sec
    sbc FIRE_LINES
    bcc @whole_flame            ; That row has already started
    cmp #7
    bcc @crosses_row
@whole_flame
    lda #7
@crosses_row
    tay

    inx                         ; The first scanline of this row is over 3 scanlines after the DLI
    inx
@sync
    cpx VCOUNT
    bne @sync
    ldx FIRE_LINES              ; X = scanlines to wait
    sty FIRE_LINES
    ldy #6                      ; Y = flame scanline, from 6 (top) down to 0
    lda FIRE_LINES
    beq @wait_row_start
    txa
    beq @upper_part
@wait_flame                     ; The flame may follow a scanline without CPU time: go straight to its WSYNC
    sta WSYNC
    dex
    bne @wait_flame

@upper_part
    fire_scanline 5
    dec FIRE_LINES
    bne @upper_part
    tya
    bmi @flame_done
    bpl @row_start

@wait_row_start
    sta WSYNC
    dex
    bne @wait_row_start
@row_start
    ldx pal_fire_right,y        ; First scanline of a character row: one color only
    sta WSYNC
    stx COLPF3
    dey
    bmi @flame_done

    fire_scanline 4             ; After it ANTIC gives the CPU back a little later
    tya
    bmi @flame_done
@lower_part
    fire_scanline 5
    tya
    bpl @lower_part

@flame_done
    lda pal_action_breath
    sta COLPF3
@pass_last_dli
    lda VCOUNT                  ; Do not enable DLIs just above the last row DLI
    cmp #FIRE_LAST_DLI_VCOUNT
    beq @pass_last_dli
    lda #$C0
    sta NMIEN
    pla
    tay
    jmp @chain                  ; Carry still holds the VCOUNT comparison

dli_game_bottom
    pha                         ; [3] (3) Save accumulator
    txa                         ; [2] (5)
    pha                         ; [3] (8) Save X register

    lda P0PF                    ; Capture dragon collisions from action area (both layers)
    ora P1PF
    sta dragon_p0pf
    lda M0PF                    ; Capture missile flame collisions from action area
    ora M1PF
    ora M2PF
    ora M3PF
    sta flame_m_pf
    ; No HITCLR here: latch_enemy reads the player contacts in the VBI, dli_game_action clears them

    lda #>FONT_ADDR             ; [2] (10) Restore text font for bottom status
    sta CHBASE                  ; [4] (14)
    lda pal_bottom_bk           ; [4] (18) Bottom status background: black/purple
    sta COLPF2                  ; [4] (22) In Mode 2 (normal text): COLPF2 = background
    lda #<dli_game_top          ; [2] (24) Reset DLI vector to top handler for next frame
    sta VDSLST                  ; [4] (28)
    lda #>dli_game_top          ; [2] (30)
    sta VDSLST+1                ; [4] (34)

    ; Switch priority for bottom status bar: playfield text in front of player background blocks ($09)
    lda #$09
    sta PRIOR

    ; Reconfigure Players 0, 1, 2, 3 for bottom status overlay (x4 width)
    lda bot_bar_p0_x            ; [4] (30) "LEVEL:01"
    sta HPOSP0                  ; [4] (34)
    lda bot_bar_p1_x            ; [4] (38) "SCORE:"
    sta HPOSP1                  ; [4] (42)
    lda bot_bar_p2_x            ; [4] (46) "LIVES:03"
    sta HPOSP2                  ; [4] (50)
    lda bot_bar_p3_x            ; [4] (54) "SHOTS:01"
    sta HPOSP3                  ; [4] (58)

    lda #3                      ; [2] (60) Quadruple width (x4)
    sta SIZEP0                  ; [4] (64)
    sta SIZEP1                  ; [4] (68)
    sta SIZEP2                  ; [4] (72)
    sta SIZEP3                  ; [4] (76)

    lda pal_bottom_p0           ; [4] (80) Color P0 (cyan)
    sta COLPM0                  ; [4] (84)
    lda pal_bottom_p1           ; [4] (88) Color P1 (blue-cyan)
    sta COLPM1                  ; [4] (92)
    lda pal_bottom_p2           ; [4] (96) Color P2 (yellow)
    sta COLPM2                  ; [4] (100)
    lda pal_bottom_p3           ; [4] (104) Color P3 (orange/red)
    sta COLPM3                  ; [4] (108)

    ; Configure Missile 1 to cover last 2 digits of SCORE (cols 18..19, X=120)
    lda bot_bar_m_x             ; [4] X = 120
    sta HPOSM1                  ; [4]
    lda #0                      ; [2]
    sta HPOSM0                  ; [4]
    sta HPOSM2                  ; [4]
    sta HPOSM3                  ; [4]
    lda #$0C                    ; [2] M1 quadruple width (%00001100)
    sta SIZEM                   ; [4]
    lda pal_bottom_m            ; [4] Color M1 (blue-cyan, matching SCORE)
    sta COLPF3                  ; [4]

    ldx #0                      ; [2] (48) Initialize scanline index (0..7)
@bot_bar_loop
    lda pal_bottom_bar,x        ; [4] (52) Load color value for current scanline
    sta WSYNC                   ; [4] (56) Wait for horizontal sync
    sta COLPF1                  ; [4] (4)  Set character luminance at start of scanline
    inx                         ; [2] (6)
    cpx #8                      ; [2] (8)
    bne @bot_bar_loop           ; [3/2] (11/10) Loop across 8 scanlines of Mode 2

    pla                         ; [4] (14)
    tax                         ; [2] (16) Restore X register
    pla                         ; [4] (20) Restore accumulator
    rti                         ; [6] (26) Return from interrupt

; ==============================================================================
; VBLANK ROUTINE — Runs during deferred vertical blank (Type 7)
; Resets initial DLI vector for the upcoming frame & updates time bar
; ==============================================================================
vblank_game
    jsr latch_enemy             ; Before any GTIA write

    ; The VBI can interrupt the main loop (e.g. during screen baking): keep its scratch byte
    lda ZP_TMP
    pha

    lda #<dli_game_top
    sta VDSLST
    lda #>dli_game_top
    sta VDSLST+1

    ; Remember the position of the frame just shown: dragon_p0pf belongs to it
    lda hscrol_fine
    sta dc_shown_hscrol
    lda ring_lms_pending
    sta dc_shown_coarse

    ; Synchronize action playfield HSCROL and update mirror ring LMS in VBLANK
    lda hscrol_next
    sta hscrol_fine
    sta HSCROL                  ; Write directly to hardware HSCROL register during vertical blank!

    ; Update mirror ring buffer LMS pointers if coarse scroll occurred
    lda ring_lms_pending
    beq @no_ring_lms_update
    jsr update_ring_dlist_lms
    lda #0
    sta ring_lms_pending
@no_ring_lms_update

    ; Restore Player registers at start of frame
    lda dragon_x
    sta HPOSP0
    sta HPOSP1
    lda #0
    sta SIZEP0
    sta SIZEP1
    sta SIZEP2
    sta SIZEP3
    lda cur_sizem
    sta SIZEM
    lda cur_hposm0
    sta HPOSM0
    lda cur_hposm1
    sta HPOSM1
    lda cur_hposm2
    sta HPOSM2
    lda cur_hposm3
    sta HPOSM3
    sta ATRACT                  ; Reset OS Attract Mode timer (prevent color shift)
    lda pal_action_dragon
    sta COLPM0
    lda pal_action_dragon2
    sta COLPM1
    lda pal_action_p2
    sta COLPM2
    lda pal_action_p3
    sta COLPM3

    ; Previous VBI still working (it overran a whole frame): its variables must not be reused
    lda vbi_busy
    bne @vbi_overrun
    inc vbi_busy

    ; Only run gameplay collision and energy depletion logic when actively playing flight screen
    lda game_substate
    cmp #SUBSTATE_PLAYING
    bne @skip_gameplay_vbl

    ; Check dragon collisions with playfield (PF0/1/2 = crash, PF3 = recharge)
    jsr check_dragon_collisions

    ; Check flame collision with world objects (destroys objects in path of fire)
    jsr check_flame_object_collision

    ; Update dragon energy bar counter during VBLANK (depletion)
    jsr update_energy_bar

@skip_gameplay_vbl

    ; Update animated and rotated characters in GAME_FONT_ADDR
    jsr animate_charset
    jsr update_animated_charset
    dec vbi_busy

@vbi_overrun
    pla
    sta ZP_TMP
    jmp XITVBV

; ==============================================================================
; init_energy_bar
; Initializes dragon energy bar in VRAM row 0: 39 full characters (82) + end (83)
; Resets COUNTER_FULL=40, COUNTER_EIGHT=83, energy_acc=0
; ==============================================================================
init_energy_bar
    lda #82
    ldx #38
@   sta GAME_STATUS_VRAM,x
    dex
    bpl @-
    lda #83
    sta GAME_STATUS_VRAM+39

    lda #40
    sta COUNTER_FULL
    lda #83                     ; End of bar starts at 83 (never 82!)
    sta COUNTER_EIGHT
    lda #0
    sta energy_acc_lo
    sta energy_acc_hi
    sta dragon_recharging
    rts

; ==============================================================================
; DRAGON ENERGY BAR UPDATE ROUTINE — Executed once per VBLANK
; Depletes dragon energy across 40 bar characters (each character animates codes 83..90)
; Total sub-steps = 40 * 8 = 320 steps.
; Base character: 82 (full bar), Animation: 83..90, Cleared: 0
; ==============================================================================
update_energy_bar
    lda GAME_OVER_REASON
    ora dragon_dying
    ora dragon_recharging
    bne @early_exit
    lda game_substate
    cmp #SUBSTATE_BONUS_COUNTDOWN
    beq @early_exit
    jmp @tb_run
@early_exit
    rts

@tb_run

    ; Advance Bresenham accumulator by total bar steps (320 = 40 chars * 8 anim steps)
    lda energy_acc_lo
    clc
    adc #<320
    sta energy_acc_lo
    lda energy_acc_hi
    adc #>320
    sta energy_acc_hi

    ; Compare energy_acc with total energy frames
    lda energy_acc_lo
    cmp energy_frames_lo
    lda energy_acc_hi
    sbc energy_frames_hi
    bcc @tb_done            ; If energy_acc < energy_frames, not yet time to step

    ; energy_acc >= energy_frames: subtract energy_frames
    lda energy_acc_lo
    sec
    sbc energy_frames_lo
    sta energy_acc_lo
    lda energy_acc_hi
    sbc energy_frames_hi
    sta energy_acc_hi

    ; Safety check: if COUNTER_FULL is already 0, trigger death sequence
    lda COUNTER_FULL
    beq @tb_energy_empty

    ; Check if last character reached 90 (end of 8-character animation cycle)
    lda COUNTER_EIGHT
    cmp #90
    beq @tb_cycle_done

    ; Increment animation character code (83 -> 84 -> ... -> 90)
    inc COUNTER_EIGHT

@tb_draw
    ; On position (COUNTER_FULL - 1), display character = COUNTER_EIGHT (83..90)
    sec
    lda COUNTER_FULL
    sbc #1
    tax                     ; X = column 0..39
    lda COUNTER_EIGHT
    sta GAME_STATUS_VRAM,x
    rts

@tb_cycle_done
    ; When the end character finishes its 8 sub-steps:
    ; 1. Clear character at (COUNTER_FULL - 1)
    sec
    lda COUNTER_FULL
    sbc #1
    tax
    lda #0                  ; Empty space (cleared character)
    sta GAME_STATUS_VRAM,x

    ; 2. Decrement full bar character count
    dec COUNTER_FULL
    beq @tb_energy_empty    ; If 0, entire bar depleted -> Dragon runs out of energy!

    ; 3. Character 83 is placed at new end of bar (COUNTER_FULL - 1)
    lda #83
    sta COUNTER_EIGHT
    sec
    lda COUNTER_FULL
    sbc #1
    tax                     ; X = new end of bar
    lda #83
    sta GAME_STATUS_VRAM,x
    rts

@tb_energy_empty
    jsr start_dragon_death

@tb_done
@tb_exit
    rts

; ==============================================================================
; check_dragon_collisions
; Checks hardware GTIA Player 0/1 to Playfield collision (latched in dragon_p0pf).
; Playfield colors:
;   - Bit 0 (PF0), Bit 1 (PF1), Bit 2 (PF2): Wall/obstacle collision -> CRASH & DEATH!
;   - Bit 3 (PF3): Recharge color -> increases dragon energy by 1 step per frame.
; Background color (COLBK): Does not register in P0PF/P1PF.
; ==============================================================================
.proc check_dragon_collisions
    ; Read latched collision mask captured in dli_game_bottom
    lda dragon_p0pf
    sta ZP_TMP
    lda #0
    sta dragon_p0pf

    ; If dragon is already dying or game over, skip collisions and cancel recharge
    lda dragon_dying
    bne @no_recharge
    lda GAME_OVER_REASON
    bne @no_recharge

    ; An enemy is fatal at the first touch, unless the fire has just burnt it
    jsr check_enemy_contacts
    bcs @crash

    ; Test collision with PF0, PF1, or PF2 (bits 0, 1, 2)
    lda ZP_TMP
    and #$07
    bne @pf_hit_detected

    ; No PF0-PF2 collision this frame -> reset pending debouncing counter
    lda #0
    sta dragon_hit_pending
    jmp @check_pf3

@pf_hit_detected
    ; Check for secret object collection first! (immediate collection on touch)
    jsr check_dragon_secret_collision
    bcc @not_secret_pickup

    ; Secret object collected! Reset the contact distance and bypass the crash test
    lda #0
    sta dragon_hit_pending
    jmp @check_pf3

@not_secret_pickup
    ; Only visible pixels of BLOCKING objects count; decoration never arms the crash
    jsr check_dragon_blocking_collision
    bcs @blocking_contact
    lda #0
    sta dragon_hit_pending
    jmp @check_pf3

@blocking_contact
    ; Forgive a short glance: accumulate scroll distance (speed rounded to whole color
    ; clocks, at least 1 per frame), so fast flight cannot pass through a thin obstacle
    ; before the grace period ends
    lda SCROLL_SPEED
    asl                         ; Carry = fraction >= 0.5
    lda SCROLL_SPEED+1
    adc #0
    bne @distance_ok
    lda #1
@distance_ok
    clc
    adc dragon_hit_pending
    sta dragon_hit_pending
    cmp #DRAGON_GRACE_DISTANCE
    bcc @check_pf3

@crash
    ; Enemy touched or obstacle contact outlasted the grace distance: crash sound and death!
    lda #0
    sta dragon_hit_pending
    sta dragon_recharging
    jsr start_dragon_crash
    rts

@check_pf3
    ; Test collision with PF3 (bit 3)
    lda ZP_TMP
    and #$08
    beq @no_recharge

    ; Recharging: increase energy by 1 step
    lda #1
    sta dragon_recharging
    jsr increase_energy_bar
    rts

@no_recharge
    lda #0
    sta dragon_recharging

@done
    rts
.endp

; ==============================================================================
; increase_energy_bar
; Increases dragon energy by 1 sub-step (opposite of update_energy_bar depletion).
; If already at maximum (COUNTER_FULL=40, COUNTER_EIGHT<=83), does nothing.
; ==============================================================================
.proc increase_energy_bar
    ; Check if dragon is dying or game over
    lda dragon_dying
    bne @done
    lda GAME_OVER_REASON
    bne @done

    ; Safety check: if COUNTER_FULL is 0, bar is empty/dead
    lda COUNTER_FULL
    beq @done

    ; Check if already at maximum: COUNTER_FULL >= 40 and COUNTER_EIGHT <= 83
    cmp #40
    bcc @can_increase
    lda COUNTER_EIGHT
    cmp #84
    bcc @done                   ; If COUNTER_FULL >= 40 and COUNTER_EIGHT < 84 (<= 83), at maximum

@can_increase
    ; Reset fractional depletion accumulator so full step duration is given
    lda #0
    sta energy_acc_lo
    sta energy_acc_hi

    lda COUNTER_EIGHT
    cmp #83
    beq @advance_block

    ; Within current block: decrement COUNTER_EIGHT (90 -> 89 -> ... -> 83)
    dec COUNTER_EIGHT
    sec
    lda COUNTER_FULL
    sbc #1
    tax
    lda COUNTER_EIGHT
    sta GAME_STATUS_VRAM,x
    rts

@advance_block
    ; Current block at (COUNTER_FULL - 1) was at 83, so it becomes completely full (82)
    sec
    lda COUNTER_FULL
    sbc #1
    tax
    lda #82
    sta GAME_STATUS_VRAM,x

    ; Move to the next block to the right
    inc COUNTER_FULL
    lda #90
    sta COUNTER_EIGHT
    sec
    lda COUNTER_FULL
    sbc #1
    tax
    lda #90
    sta GAME_STATUS_VRAM,x

@done
    rts
.endp

; ==============================================================================
; start_dragon_death
; Initiates the ~2 second death sequence when dragon energy reaches zero.
; Controls are frozen, momentum stopped, fire breathing silenced.
; ==============================================================================
start_dragon_death
    lda dragon_dying
    bne @sdd_done               ; Already in dying sequence
    lda #DEATH_STATE_FADING     ; Phase 1: Fading & moving to left edge
    sta dragon_dying
    lda #DRAGON_DEATH_DURATION  ; 100 frames (~2 seconds @ 50Hz)
    sta death_timer
    lda #6
    sta death_move_timer

    ; Stop vertical velocity and horizontal scroll momentum
    lda #0
    sta dragon_vel_lo
    sta dragon_vel_hi
    sta SCROLL_SPEED
    sta SCROLL_SPEED+1

    ; Stop fire breath and silence POKEY
    sta fire_state
    sta fire_timer
    sta AUDC1
    sta AUDC2
@sdd_done
    rts

; ==============================================================================
; start_dragon_crash
; Initiates the crash sequence when dragon collides with PF0, PF1, or PF2.
; Halts movement, halts fire breathing, triggers crash sound and clears sprite.
; ==============================================================================
start_dragon_crash
    lda dragon_dying
    bne @sdc_done               ; Already in dying sequence

    lda #DEATH_STATE_CRASH      ; State 3: Wall collision crash
    sta dragon_dying
    lda #CRASH_DURATION         ; 24 frames (~0.5s @ 50Hz)
    sta death_timer

    ; Stop vertical velocity and horizontal scroll momentum immediately
    lda #0
    sta dragon_vel_lo
    sta dragon_vel_hi
    sta SCROLL_SPEED
    sta SCROLL_SPEED+1

    ; Stop fire breath and silence missile registers
    sta fire_state
    sta fire_timer
    sta dragon_recharging
    sta cur_sizem
    sta SIZEM
    sta HPOSM0
    sta HPOSM1
    sta HPOSM2
    sta HPOSM3
    sta cur_hposm0
    sta cur_hposm1
    sta cur_hposm2
    sta cur_hposm3

    ; Trigger frame 0 of crash sound
    ldx #0
    lda crash_snd_audf1,x
    sta AUDF1
    lda crash_snd_audc1,x
    sta AUDC1
    lda crash_snd_audf2,x
    sta AUDF2
    lda crash_snd_audc2,x
    sta AUDC2

@sdc_done
    rts

; ==============================================================================
; update_dragon_death
; Updates dragon death sequence once per frame when dragon_dying != 0.
; Phase 1 (DEATH_STATE_FADING):
;   - Moves dragon slowly leftwards to DRAGON_DEATH_TARGET_X (48)
;   - Fades dragon luminance from $C6 -> $C4 -> $C2 -> $C0
;   - When timer expires (X reaches 48 and luminance reaches 0):
;     Triggers explosion phase (sound & vaporize)!
; Phase 2 (DEATH_STATE_EXPLODING):
;   - Plays dual-channel POKEY explosion sound across 24 frames (~0.5s)
;   - When explosion finishes:
;     ONLY NOW decrements LIVES (or triggers Game Over if LIVES == 1)
; Phase 3 (DEATH_STATE_CRASH):
;   - Plays dual-channel POKEY crash sound across 24 frames (~0.5s)
;   - When crash finishes:
;     ONLY NOW decrements LIVES (or triggers Game Over if LIVES == 1)
; ==============================================================================
update_dragon_death
    lda dragon_dying
    cmp #DEATH_STATE_FADING
    beq @update_fade
    cmp #DEATH_STATE_EXPLODING
    beq @go_expl
    cmp #DEATH_STATE_CRASH
    bne @udd_done

@update_crash
    ; Play crash sound across 24 frames
    sec
    lda #CRASH_DURATION
    sbc death_timer             ; Index 0..23
    tax
    lda crash_snd_audf1,x
    sta AUDF1
    lda crash_snd_audc1,x
    sta AUDC1
    lda crash_snd_audf2,x
    sta AUDF2
    lda crash_snd_audc2,x
    sta AUDC2

    dec death_timer
    beq @crash_finished
@udd_done
    rts

@crash_finished
    jmp @death_finished

@go_expl
    jmp @update_expl

@update_fade
    ; 1. Move dragon leftwards towards DRAGON_DEATH_TARGET_X (48) every 6 frames
    dec death_move_timer
    bne @check_fade
    lda #6
    sta death_move_timer
    lda dragon_x
    cmp #DRAGON_DEATH_TARGET_X
    bcc @check_fade
    beq @check_fade
    dec dragon_x

@check_fade
    ; 2. Fade luminance of both dragon colors based on death_timer (100 -> 0)
    ldx #0
    lda death_timer
    cmp #75
    bcs @set_fade
    inx
    cmp #50
    bcs @set_fade
    inx
    cmp #25
    bcs @set_fade
    inx                         ; Luminance 0 (dark silhouette)
@set_fade
    lda dragon_fade_1,x
    sta pal_action_dragon
    lda dragon_fade_2,x
    sta pal_action_dragon2

@step_fade_timer
    dec death_timer
    bne @udd_done               ; Fading still in progress

    ; 3. Fading complete: dragon reached left edge and luminance is 0.
    ; Transition to Phase 2: EXPLOSION!
    lda #DRAGON_DEATH_TARGET_X
    sta dragon_x
    lda #DEATH_STATE_EXPLODING
    sta dragon_dying
    lda #EXPLOSION_DURATION
    sta death_timer

    ; Start frame 0 of explosion sound
    ldx #0
    lda expl_snd_audf1,x
    sta AUDF1
    lda expl_snd_audc1,x
    sta AUDC1
    lda expl_snd_audf2,x
    sta AUDF2
    lda expl_snd_audc2,x
    sta AUDC2
    rts

@update_expl
    ; Play explosion sound across 24 frames
    sec
    lda #EXPLOSION_DURATION
    sbc death_timer             ; Index 0..23
    tax
    lda expl_snd_audf1,x
    sta AUDF1
    lda expl_snd_audc1,x
    sta AUDC1
    lda expl_snd_audf2,x
    sta AUDF2
    lda expl_snd_audc2,x
    sta AUDC2

    dec death_timer
    bne @expl_done              ; Explosion still playing

@death_finished
    ; Explosion/Crash finished! Silence sound
    lda #0
    sta AUDC1
    sta AUDC2
    sta AUDF1
    sta AUDF2

    ; ONLY NOW (after sound finishes) check lives & decrement:
    lda LIVES
    cmp #1
    beq @out_of_lives

    ; LIVES > 1: decrement one life, update bottom status bar, and respawn dragon
    dec LIVES
    jsr update_bottom_status
    jsr respawn_dragon
    rts

@out_of_lives
    ; Already at 1 life: player is out of lives -> Game Over!
    lda #REASON_LIVES_OUT
    sta GAME_OVER_REASON

@expl_done
    rts

; ==============================================================================
; respawn_dragon
; Resets dragon position, state, full luminance, refills energy bar,
; and restarts the current level from the very beginning.
; Called when dragon died but player still has lives remaining.
; ==============================================================================
respawn_dragon
    ; Immediately isolate state: switch to level name substate so VBLANK skips gameplay logic
    lda #SUBSTATE_LEVEL_NAME
    sta game_substate

    ; Refill dragon energy bar in VRAM and reset counters FIRST (prevent 0-energy race condition in VBLANK)
    jsr init_energy_bar
    jsr calc_energy_frames

    lda #DEATH_STATE_INACTIVE
    sta dragon_dying
    sta dragon_recharging
    sta dragon_hit_pending
    sta dragon_p0pf
    sta flame_m_pf
    sta death_timer
    sta death_move_timer
    sta HITCLR
    lda #0
    sta dragon_sub_y
    sta dragon_vel_lo
    sta dragon_vel_hi
    sta fire_state
    sta fire_frame
    sta fire_timer
    sta fire_prev_y
    sta AUDC1
    sta AUDC2
    sta AUDC3
    sta AUDF1
    sta AUDF2
    sta AUDF3
    sta bonus_sound_timer
    sta AUDCTL
    sta HPOSM0
    sta HPOSM1
    sta HPOSM2
    sta HPOSM3
    sta SIZEM
    sta cur_hposm0
    sta cur_hposm1
    sta cur_hposm2
    sta cur_hposm3
    sta cur_sizem

    ; Reset horizontal scroll speed and momentum to base cruising speed
    lda #<SCROLL_BASE_SPEED
    sta SCROLL_SPEED
    lda #>SCROLL_BASE_SPEED
    sta SCROLL_SPEED+1

    ; Reset animation phase and speed
    lda #0
    sta ANIM_PHASE
    sta ANIM_PHASE+1
    jsr update_anim_speed

    ; Clear PMG sprite buffers to prevent any ghost sprites
    jsr clear_action_pmg

    ; Reset dragon coordinates
    lda #DRAGON_START_X
    sta dragon_x
    sta HPOSP0
    lda #DRAGON_START_Y
    sta dragon_y
    sta dragon_prev_y

    lda #DRAGON_COLOR_1
    sta pal_action_dragon
    lda #DRAGON_COLOR_2
    sta pal_action_dragon2

    ; Rebuilding the playfield takes several TV frames: hide it until the level name shows
    jsr blank_display

    ; Restart current level from the very beginning (screen 0, hscrol_fine=3, reset buffers)
    jsr init_level_screens

    ; Re-render dragon in respawned position
    jsr render_dragon

    ; Show level name screen before restarting flight
    jsr show_level_name_screen
    rts

; ==============================================================================
; calc_energy_frames
; Calculates 16-bit total frame count for dragon energy:
; energy_frames = dragon_energy_sec * frames_per_second
; PAL (50Hz):  30 * 50 = 1500 frames ($05DC)
; NTSC (60Hz): 30 * 60 = 1800 frames ($0708)
; ==============================================================================
calc_energy_frames
    lda PAL
    and #$08
    bne @is_ntsc
    ; PAL (50Hz)
    lda #50
    sta calc_fps_sec
    jmp @setup_fps

@is_ntsc
    ; NTSC (60Hz)
    lda #60
    sta calc_fps_sec

@setup_fps
    lda #0
    sta energy_frames_lo
    sta energy_frames_hi

    lda dragon_energy_sec
    beq @calc_energy_done
    sta calc_temp

@sec_loop
    clc
    lda energy_frames_lo
    adc calc_fps_sec
    sta energy_frames_lo
    lda energy_frames_hi
    adc #0
    sta energy_frames_hi
    dec calc_temp
    bne @sec_loop

@calc_energy_done
    ; Safety check: ensure at least 320 frames
    lda energy_frames_hi
    bne @calc_energy_ok
    lda energy_frames_lo
    cmp #<320
    bcs @calc_energy_ok
    lda #<320
    sta energy_frames_lo
    lda #>320
    sta energy_frames_hi
@calc_energy_ok
    rts

; ==============================================================================
; ==============================================================================
; BAKE_SCREEN — Dynamically renders screen VRAM and collision blocking matrix
; from object lists (codes, coords) into 440-byte staging buffers, all at once.
; Only for level start: takes longer than a TV frame. During flight the screen is
; baked strip by strip (execute_pending_bake).
; Input:
;   X       = Screen index (0..WORLD_SCREENS_COUNT-1)
;   PTR_DST = Destination 440-byte VRAM buffer address
;   PTR_BLK = Destination 440-byte BLK buffer address
; Clobbers: A, X, Y, PTR_DST, PTR_BLK, PTR_COLL
; ==============================================================================
.proc bake_screen
    jsr begin_bake
    lda #40                     ; One strip as wide as the screen
    sta bs_strip_width
    jmp bake_strip
.endp

; ==============================================================================
; BEGIN_BAKE — Selects the screen and the buffers for the following bake_strip calls.
; Input: as bake_screen
; ==============================================================================
.proc begin_bake
    stx bs_screen_id
    lda PTR_DST
    sta bs_target_vram
    lda PTR_DST+1
    sta bs_target_vram+1
    lda PTR_BLK
    sta bs_target_blk
    lda PTR_BLK+1
    sta bs_target_blk+1
    lda #0
    sta bs_strip_col
    lda #BAKE_STRIP_COLS
    sta bs_strip_width
    rts
.endp

; ==============================================================================
; BAKE_STRIP — Renders the next bs_strip_width columns of the screen.
; Objects are drawn in list order within the strip, so overlaps look the same as in a
; full bake. Strips go from left to right, ahead of the columns being streamed.
; Output: Carry SET = the whole screen is ready
; Clobbers: A, X, Y, PTR_DST, PTR_BLK, PTR_COLL
; ==============================================================================
.proc bake_strip
    lda bs_strip_col
    clc
    adc bs_strip_width
    sta bs_strip_end

    ; 1. Clear the strip in both buffers (11 rows)
    ldx #10
@clr_row
    lda bs_strip_col
    jsr set_row_ptrs
    ldy bs_strip_width
    dey
    lda #0
@clr_col
    sta (PTR_DST),y
    sta (PTR_BLK),y
    dey
    bpl @clr_col
    dex
    bpl @clr_row

    ; 2. Validate screen index and fetch object count
    ldx bs_screen_id
    cpx #WORLD_SCREENS_COUNT
    bcs @no_objects
    lda screens_obj_count,x
    sta bs_obj_count
    bne @has_objects
@no_objects
    jmp @strip_done

@has_objects

    ; Setup source pointers for object lists
    lda screens_coords_lo,x
    sta @fetch_coords+1
    lda screens_coords_hi,x
    sta @fetch_coords+2

    lda screens_codes_lo,x
    sta @fetch_code+1
    lda screens_codes_hi,x
    sta @fetch_code+2

    ldy #0
    sty bs_obj_idx

@obj_loop                       ; Y = object index
@fetch_coords
    lda $FFFF,y
    sta bs_packed_xy

    ; Unpack X: ((packed_xy & $1F) * 2)
    and #$1F
    asl
    cmp bs_strip_end
    bcs @next_obj               ; Starts right of the strip
    sta bs_obj_x

@fetch_code
    ldx $FFFF,y                 ; X = object code
    clc
    adc obj_type_width,x
    sec
    sbc bs_strip_col
    bcc @next_obj               ; Ends left of the strip
    beq @next_obj

    ; Last object column inside the strip: min(width, strip_end - x)
    lda bs_strip_end
    sec
    sbc bs_obj_x
    cmp obj_type_width,x
    bcc @end_ok
    lda obj_type_width,x
@end_ok
    sta bs_c_end

    ; First object column inside the strip: max(0, strip_col - x)
    lda bs_strip_col
    sec
    sbc bs_obj_x
    bcs @start_ok
    lda #0
@start_ok
    sta bs_c_start

    ; Skip objects destroyed by fire or collected
    stx bs_obj_code
    ldx bs_screen_id
    tya
    jsr is_obj_destroyed
    bne @next_obj

    ldx bs_obj_code
    jsr draw_object_slice

@next_obj
    inc bs_obj_idx
    ldy bs_obj_idx
    cpy bs_obj_count
    bcc @obj_loop

@strip_done
    lda bs_strip_end
    sta bs_strip_col
    cmp #40                     ; Carry SET when all 40 columns are ready
    rts
.endp

; ------------------------------------------------------------------------------
; draw_object_slice — Draws columns bs_c_start..bs_c_end-1 of one object.
; Input: X = object code, bs_obj_x, bs_packed_xy
; ------------------------------------------------------------------------------
.proc draw_object_slice
    lda obj_type_width,x
    sta bs_obj_w
    lda obj_type_height,x
    beq @done
    sta bs_rows_left

    lda obj_type_flags,x
    and #$07
    sta bs_obj_mask             ; bit 0=blocking, bit 1=interactive, bit 2=secret

    lda obj_type_tiles_lo,x
    sta PTR_COLL
    lda obj_type_tiles_hi,x
    sta PTR_COLL+1

    ; Unpack Y: ((packed_xy >> 4) & $0E)
    lda bs_packed_xy
    lsr
    lsr
    lsr
    lsr
    and #$0E
    tax                         ; X = target row

@row_loop
    cpx #11
    bcs @done                   ; Beyond screen height
    lda bs_obj_x
    jsr set_row_ptrs            ; Same Y now indexes tile data and both buffers

    ldy bs_c_start
@col_loop
    lda (PTR_COLL),y
    beq @skip_tile
    sta (PTR_DST),y
    lda (PTR_BLK),y
    ora bs_obj_mask
    sta (PTR_BLK),y
@skip_tile
    iny
    cpy bs_c_end
    bcc @col_loop

    ; Next row of tile data
    lda PTR_COLL
    clc
    adc bs_obj_w
    sta PTR_COLL
    bcc @no_carry
    inc PTR_COLL+1
@no_carry
    inx
    dec bs_rows_left
    bne @row_loop
@done
    rts
.endp

; ------------------------------------------------------------------------------
; set_row_ptrs — PTR_DST / PTR_BLK = staging buffers + row X * 40 + column A
; Clobbers: A
; ------------------------------------------------------------------------------
.proc set_row_ptrs
    clc
    adc screen40_row_offsets_lo,x
    sta bs_row_offset
    lda screen40_row_offsets_hi,x
    adc #0
    sta bs_row_offset+1

    lda bs_target_vram
    clc
    adc bs_row_offset
    sta PTR_DST
    lda bs_target_vram+1
    adc bs_row_offset+1
    sta PTR_DST+1

    lda bs_target_blk
    clc
    adc bs_row_offset
    sta PTR_BLK
    lda bs_target_blk+1
    adc bs_row_offset+1
    sta PTR_BLK+1
    rts
.endp

; ==============================================================================
; BLANK_DISPLAY — Black screen: playfield, player and missile DMA off. VBLANK keeps running.
; show_level_name_screen turns the display on again.
; Clobbers: A
; ==============================================================================
.proc blank_display
    lda #0
    sta SDMCTL
    sta DMACTL
    sta COLOR4
    sta COLBK
    jmp disable_pmg
.endp

; ==============================================================================
; LOAD_WORLD_SCREEN — Loads 440-byte screen buffer into visible cols 4..43 of GAME_ACTION_VRAM (48-byte rows)
; Input: cur_left_vram_ptr points to active 440-byte VRAM staging buffer
; Clobbers: A, X, Y, PTR_SRC ($80/$81), PTR_DST ($82/$83)
; ==============================================================================
load_world_screen
    lda cur_left_vram_ptr
    sta PTR_SRC
    lda cur_left_vram_ptr+1
    sta PTR_SRC+1

    lda #<GAME_ACTION_VRAM
    sta PTR_DST
    lda #>GAME_ACTION_VRAM
    sta PTR_DST+1

    ldx #0                      ; Row counter (0..10)
@lws_row_loop
    ldy #0
@lws_col_loop
    lda (PTR_SRC),y
    pha
    tya
    clc
    adc #4
    tay
    pla
    sta (PTR_DST),y
    tya
    sec
    sbc #4
    tay
    iny
    cpy #40
    bne @lws_col_loop

    ; Duplicate col 0 into col 3 (for smooth left edge at HSCROL=3)
    ldy #0
    lda (PTR_SRC),y
    ldy #3
    sta (PTR_DST),y

    ; Advance PTR_SRC by 40
    lda PTR_SRC
    clc
    adc #40
    sta PTR_SRC
    bcc @lws_src_no_c
    inc PTR_SRC+1
@lws_src_no_c

    ; Advance PTR_DST by 96 (ACTION_ROW_STRIDE)
    lda PTR_DST
    clc
    adc #96
    sta PTR_DST
    bcc @lws_dst_no_c
    inc PTR_DST+1
@lws_dst_no_c

    inx
    cpx #11
    bne @lws_row_loop
    rts

; ==============================================================================
; WORLD STREAMING & PLAYFIELD SCROLLING SUBROUTINES (ANTIC HSCROL)
; ==============================================================================

init_level_screens
    jsr reset_enemy
    lda #0
    sta level_screen_pos
    sta incoming_col_idx
    sta level_tail_cols
    sta scroll_accum_lo
    sta scroll_accum_hi
    sta bake_pending
    sta ring_col_offset
    sta ring_lms_pending
    lda #3
    sta hscrol_fine
    sta hscrol_next
    sta HSCROL

    ; Reset staging buffer pointers to initial configuration
    lda #<screen_buf_a_vram
    sta cur_left_vram_ptr
    lda #>screen_buf_a_vram
    sta cur_left_vram_ptr+1

    lda #<screen_buf_a_blk
    sta cur_left_blk_ptr
    lda #>screen_buf_a_blk
    sta cur_left_blk_ptr+1

    lda #<screen_buf_b_vram
    sta incoming_screen_vram_ptr
    lda #>screen_buf_b_vram
    sta incoming_screen_vram_ptr+1

    lda #<screen_buf_b_blk
    sta incoming_screen_blk_ptr
    lda #>screen_buf_b_blk
    sta incoming_screen_blk_ptr+1

    ; Fetch total screens count for current_level_idx
    ldx current_level_idx
    lda labyrinths_screen_count,x
    sta lab_total_screens

    ; Clear entire 1056 bytes of Mirror Ring Buffer ($6000..$641F)
    ldx #0
    lda #0
@clr_vram_loop
    sta GAME_ACTION_VRAM,x
    sta GAME_ACTION_VRAM + 256,x
    sta GAME_ACTION_VRAM + 512,x
    sta GAME_ACTION_VRAM + 768,x
    inx
    bne @clr_vram_loop
    ldx #31
@clr_vram_tail
    sta GAME_ACTION_VRAM + 1024,x
    dex
    bpl @clr_vram_tail

    ; Bake screen 0 of this labyrinth into cur_left staging buffer
    ldx current_level_idx
    lda labyrinths_screens_lo,x
    sta PTR_SRC
    lda labyrinths_screens_hi,x
    sta PTR_SRC+1
    ldy #0
    lda (PTR_SRC),y
    tax                         ; X = screen index of screen 0
    stx cur_left_screen_id
    stx current_screen_idx

    lda cur_left_vram_ptr
    sta PTR_DST
    lda cur_left_vram_ptr+1
    sta PTR_DST+1

    lda cur_left_blk_ptr
    sta PTR_BLK
    lda cur_left_blk_ptr+1
    sta PTR_BLK+1

    jsr bake_screen

    ; Load screen 0 of this labyrinth into visible cols 4..43 of GAME_ACTION_VRAM (96-byte rows)
    jsr load_world_screen
    jsr init_blocking_cols

    ; Check if labyrinth has a screen 1
    lda lab_total_screens
    cmp #2
    bcc @init_single_screen

    ; Advance level_screen_pos to 1 for incoming stream
    inc level_screen_pos
    jsr setup_incoming_screen_ptr
    ldx incoming_screen_id
    jsr bake_screen             ; No frame deadline here: bake the whole screen at once
    lda #0
    sta bake_pending

    ; Prefill right margin (cols 44..47) with cols 0..3 of screen 1 (96-byte stride)
    lda incoming_screen_ptr
    sta PTR_SRC
    lda incoming_screen_ptr+1
    sta PTR_SRC+1

    lda #<GAME_ACTION_VRAM
    sta PTR_DST
    lda #>GAME_ACTION_VRAM
    sta PTR_DST+1

    ldx #0
@prefill_right_loop
    ldy #0
    lda (PTR_SRC),y
    ldy #44
    sta (PTR_DST),y
    ldy #1
    lda (PTR_SRC),y
    ldy #45
    sta (PTR_DST),y
    ldy #2
    lda (PTR_SRC),y
    ldy #46
    sta (PTR_DST),y
    ldy #3
    lda (PTR_SRC),y
    ldy #47
    sta (PTR_DST),y

    ; Advance PTR_SRC by 40
    lda PTR_SRC
    clc
    adc #40
    sta PTR_SRC
    bcc @pfr_src_no_c
    inc PTR_SRC+1
@pfr_src_no_c

    ; Advance PTR_DST by 96
    lda PTR_DST
    clc
    adc #96
    sta PTR_DST
    bcc @pfr_dst_no_c
    inc PTR_DST+1
@pfr_dst_no_c

    inx
    cpx #11
    bne @prefill_right_loop

    ; Next incoming column to stream is col 4
    lda #4
    sta incoming_col_idx
    jmp @mirror_ring_buffer

@init_single_screen
    ; Only 1 screen: enter tail mode immediately
    lda #48
    sta level_tail_cols
    lda #0
    sta incoming_col_idx

@mirror_ring_buffer
    ; Duplicate cols 0..47 into mirror half cols 48..95 for all 11 rows
    lda #<GAME_ACTION_VRAM
    sta PTR_DST
    lda #>GAME_ACTION_VRAM
    sta PTR_DST+1

    ldx #0                      ; Row 0..10
@mirror_row_loop
    ldy #47
@mirror_col_loop
    lda (PTR_DST),y
    pha
    tya
    clc
    adc #48
    tay
    pla
    sta (PTR_DST),y
    tya
    sec
    sbc #48
    tay
    dey
    bpl @mirror_col_loop

    ; Advance PTR_DST by 96
    lda PTR_DST
    clc
    adc #96
    sta PTR_DST
    bcc @mrb_dst_no_c
    inc PTR_DST+1
@mrb_dst_no_c

    inx
    cpx #11
    bne @mirror_row_loop

    ; Initialize 11 LMS pointers in Display List
    jsr update_ring_dlist_lms
    rts

setup_incoming_screen_ptr
    ldx current_level_idx
    lda labyrinths_screens_lo,x
    sta PTR_SRC
    lda labyrinths_screens_hi,x
    sta PTR_SRC+1

    ldy level_screen_pos
    lda (PTR_SRC),y
    tax                         ; X = screen index (0..WORLD_SCREENS_COUNT-1)
    stx incoming_screen_id

    lda incoming_screen_vram_ptr
    sta incoming_screen_ptr
    sta PTR_DST
    lda incoming_screen_vram_ptr+1
    sta incoming_screen_ptr+1
    sta PTR_DST+1

    lda incoming_screen_blk_ptr
    sta PTR_BLK
    lda incoming_screen_blk_ptr+1
    sta PTR_BLK+1

    ; Screen baking is deferred to next frame outside coarse scroll step
    lda #1
    sta bake_pending
    rts

; ==============================================================================
; EXECUTE_PENDING_BAKE
; Bakes one strip of the incoming screen per frame while bake_pending is set, so a screen
; change does not overrun the TV frame. The first strip is ready before the scroll step that
; streams column 0, and later strips stay ahead even at SCROLL_MAX_SPEED.
; bake_pending: 0 = idle, 1 = bake requested, 2 = in progress
; Clobbers: A, X, Y, PTR_DST, PTR_BLK, PTR_COLL
; ==============================================================================
execute_pending_bake
    lda bake_pending
    beq @epb_done
    cmp #2
    beq @epb_next_strip
    lda #2
    sta bake_pending

    lda incoming_screen_vram_ptr
    sta PTR_DST
    lda incoming_screen_vram_ptr+1
    sta PTR_DST+1

    lda incoming_screen_blk_ptr
    sta PTR_BLK
    lda incoming_screen_blk_ptr+1
    sta PTR_BLK+1

    ldx incoming_screen_id
    jsr begin_bake

@epb_next_strip
    jsr bake_strip
    bcc @epb_done
    lda #0
    sta bake_pending

@epb_done
    rts

update_world_scrolling
    ; Accumulate speed (8.8 fixed-point: $0100 = 1 color clock)
    lda scroll_accum_lo
    clc
    adc SCROLL_SPEED
    sta scroll_accum_lo
    lda scroll_accum_hi
    adc SCROLL_SPEED+1
    sta scroll_accum_hi

    ; Check if coarse threshold ($0400 = 4 color clocks = 1 char) reached
    cmp #>SCROLL_COL_THRESHOLD
    bcc @calc_fine_scroll
    bne @do_coarse_shift
    lda scroll_accum_lo
    cmp #<SCROLL_COL_THRESHOLD
    bcc @calc_fine_scroll

@do_coarse_shift
    ; Subtract threshold ($0400) from accumulator
    lda scroll_accum_lo
    sec
    sbc #<SCROLL_COL_THRESHOLD
    sta scroll_accum_lo
    lda scroll_accum_hi
    sbc #>SCROLL_COL_THRESHOLD
    sta scroll_accum_hi

    ; Execute coarse scroll: shift 48-byte VRAM left and stream new byte into col 47
    jsr scroll_playfield_step

@calc_fine_scroll
    ; Compute fine scroll value for HSCROL:
    ; In ANTIC Mode 5, fine scroll is 0..3 color clocks.
    ; Moving left means HSCROL steps 3 -> 2 -> 1 -> 0
    ; hscrol_next = 3 - (scroll_accum_hi & 3)
    lda scroll_accum_hi
    and #$03
    sta ZP_TMP
    lda #3
    sec
    sbc ZP_TMP
    sta hscrol_next
    rts

scroll_playfield_step
    ; 1. Shift blocking columns for dragon collision
    jsr shift_blocking_cols

    ; 2. Advance ring_col_offset (0..47 wrap)
    inc ring_col_offset
    lda ring_col_offset
    cmp #48
    bcc @ring_col_ok
    lda #0
    sta ring_col_offset
@ring_col_ok

    ; 3. Compute target write column: ring_write_col = (ring_col_offset - 1) mod 48
    lda ring_col_offset
    sec
    sbc #1
    bpl @wcol_ok
    lda #47
@wcol_ok
    sta ring_write_col

    ; 4. Check if in tail mode
    lda level_tail_cols
    beq @stream_normal_col

    ; Tail mode: blank rightmost column into write_col and write_col + 48 for all 11 rows
    jsr stream_tail_col
    jmp @stream_col_done

@stream_normal_col
    jsr stream_incoming_col

@stream_col_done
    lda #1
    sta ring_lms_pending

    lda level_tail_cols
    beq @chk_screen_advance

    dec level_tail_cols
    bne @tail_not_done

    ; Tail completed: all screens in this level cleared! Start energy bonus tally
    jsr start_bonus_countdown
@tail_not_done
    rts

@chk_screen_advance
    ; Advance incoming_col_idx
    inc incoming_col_idx
    lda incoming_col_idx
    cmp #40
    bcc @step_rts

    ; Current screen completely streamed in (columns 0..39 finished)
    lda #0
    sta incoming_col_idx

    ; Swap ping-pong staging buffer pointers
    lda cur_left_vram_ptr
    ldx incoming_screen_vram_ptr
    sta incoming_screen_vram_ptr
    stx cur_left_vram_ptr
    lda cur_left_vram_ptr+1
    ldx incoming_screen_vram_ptr+1
    sta incoming_screen_vram_ptr+1
    stx cur_left_vram_ptr+1

    lda cur_left_blk_ptr
    ldx incoming_screen_blk_ptr
    sta incoming_screen_blk_ptr
    stx cur_left_blk_ptr
    lda cur_left_blk_ptr+1
    ldx incoming_screen_blk_ptr+1
    sta incoming_screen_blk_ptr+1
    stx cur_left_blk_ptr+1

    lda incoming_screen_id
    sta cur_left_screen_id
    sta current_screen_idx

    inc level_screen_pos
    lda level_screen_pos
    cmp lab_total_screens
    bcc @next_screen_in_lab

    ; All screens in this level streamed -> enter 48 cols tail mode
    lda #48
    sta level_tail_cols
    rts

@next_screen_in_lab
    jsr setup_incoming_screen_ptr

@step_rts
    rts

; ==============================================================================
; STREAM_INCOMING_COL
; Injects 1 column of 11 tiles from incoming_screen into write_col AND write_col + 48.
; Clobbers: A, X, Y, ZP_TMP, PTR_SRC, PTR_DST
; ==============================================================================
.proc stream_incoming_col
    lda incoming_screen_ptr
    sta PTR_SRC
    lda incoming_screen_ptr+1
    sta PTR_SRC+1

    ldx #0                      ; Row 0..10
@row_loop
    ldy incoming_col_idx
    lda (PTR_SRC),y
    sta ZP_TMP                  ; ZP_TMP = tile byte

    lda ring_row_base_lo,x
    sta PTR_DST
    lda ring_row_base_hi,x
    sta PTR_DST+1

    ldy ring_write_col
    lda ZP_TMP
    sta (PTR_DST),y
    tya
    clc
    adc #48
    tay
    lda ZP_TMP
    sta (PTR_DST),y

    ; Advance PTR_SRC by 40
    lda PTR_SRC
    clc
    adc #40
    sta PTR_SRC
    bcc @no_src_c
    inc PTR_SRC+1
@no_src_c

    inx
    cpx #11
    bne @row_loop
    rts
.endp

; ==============================================================================
; STREAM_TAIL_COL
; Blanks 1 column ($00) into write_col AND write_col + 48 for all 11 rows.
; Clobbers: A, X, Y, PTR_DST
; ==============================================================================
.proc stream_tail_col
    ldx #0                      ; Row 0..10
@row_loop
    lda ring_row_base_lo,x
    sta PTR_DST
    lda ring_row_base_hi,x
    sta PTR_DST+1

    ldy ring_write_col
    lda #0
    sta (PTR_DST),y
    tya
    clc
    adc #48
    tay
    lda #0
    sta (PTR_DST),y

    inx
    cpx #11
    bne @row_loop
    rts
.endp

; ==============================================================================
; UPDATE_RING_DLIST_LMS
; Updates 11 LMS pointers in dlist_game_action_lms based on ring_col_offset.
; Clobbers: A, X, Y
; ==============================================================================
.proc update_ring_dlist_lms
    ldx #10                     ; 11 rows (10 down to 0)
    ldy #30                     ; DLIST offset to row 10 LMS: 10 * 3 = 30
@loop
    clc
    lda ring_row_base_lo,x
    adc ring_col_offset
    sta dlist_game_action_lms + 1,y
    lda ring_row_base_hi,x
    adc #0
    sta dlist_game_action_lms + 2,y
    dey
    dey
    dey
    dex
    bpl @loop
    rts
.endp

; ==============================================================================
; start_bonus_countdown
; Initiates dragon energy bonus tally when level scrolling completes.
; If COUNTER_FULL is already 0, immediately advances to next level.
; ==============================================================================
start_bonus_countdown
    lda COUNTER_FULL
    bne @have_energy
    jmp advance_to_next_level

@have_energy
    lda #SUBSTATE_BONUS_COUNTDOWN
    sta game_substate
    lda #BONUS_STEP_INTERVAL
    sta bonus_step_timer
    lda #BONUS_POST_DELAY
    sta bonus_delay_counter
    rts

; ==============================================================================
; update_bonus_countdown
; Steps the energy bonus countdown.
; Each step removes one character from top/end of bar, adds 8 points to SCORE,
; and plays a click sound on POKEY Channel 3.
; ==============================================================================
update_bonus_countdown
    lda bonus_step_timer
    beq @do_step
    dec bonus_step_timer
    rts

@do_step
    lda COUNTER_FULL
    beq @countdown_finished

    ; Decrement COUNTER_FULL (e.g. 40 -> 39, index in VRAM is 39)
    dec COUNTER_FULL
    ldx COUNTER_FULL
    lda #0
    sta GAME_STATUS_VRAM,x      ; Clear character from energy bar

    ; Add 8 points (BCD with carry) and refresh SCORE display
    jsr add_score_8

    ; Trigger click sound on Channel 3
    jsr start_bonus_sound

    ; Reset timer for next character
    lda #BONUS_STEP_INTERVAL
    sta bonus_step_timer
    rts

@countdown_finished
    ; Wait post-countdown delay before transition
    lda bonus_delay_counter
    beq @transition
    dec bonus_delay_counter
    rts

@transition
    jmp advance_to_next_level

advance_to_next_level
    inc current_level_idx
    lda current_level_idx
    cmp #WORLD_LABYRINTHS_COUNT
    bcc @have_another_level

    ; All labyrinths completed! Transition to Game Over with SUCCESS
    lda #REASON_SUCCESS
    sta GAME_OVER_REASON
    rts

@have_another_level
    inc LEVEL
    jsr update_bottom_status

    lda #SUBSTATE_LEVEL_NAME
    sta game_substate

    ; Refill dragon energy bar to 100% on starting a new level FIRST
    jsr init_energy_bar
    jsr calc_energy_frames

    lda #0
    sta dragon_dying
    sta death_timer
    sta death_move_timer
    sta dragon_recharging
    sta dragon_hit_pending
    sta dragon_p0pf
    sta flame_m_pf
    sta dragon_vel_hi
    sta dragon_vel_lo
    sta dragon_sub_y
    sta fire_state
    sta fire_frame
    sta fire_timer
    sta fire_prev_y
    sta AUDC1
    sta AUDC2
    sta AUDC3
    sta AUDF1
    sta AUDF2
    sta AUDF3
    sta bonus_sound_timer
    sta AUDCTL
    sta HITCLR

    lda #<SCROLL_BASE_SPEED
    sta SCROLL_SPEED
    lda #>SCROLL_BASE_SPEED
    sta SCROLL_SPEED+1

    ; Clear PMG sprite buffers to prevent any ghost sprites from previous level
    jsr clear_action_pmg

    lda #DRAGON_START_Y
    sta dragon_y
    sta dragon_prev_y

    lda #DRAGON_COLOR_1
    sta pal_action_dragon
    lda #DRAGON_COLOR_2
    sta pal_action_dragon2

    ; Reset destroyed objects so reusable screens start fresh in the new level
    jsr init_flame_collision

    ; Rebuilding the playfield takes several TV frames: hide it until the level name shows
    jsr blank_display
    jsr init_level_screens

    jsr show_level_name_screen
    rts

; --- Playfield Horizontal Scrolling & World Streaming Variables ---
current_level_idx   dta 0           ; Index of current labyrinth (0..WORLD_LABYRINTHS_COUNT-1)
level_screen_pos    dta 0           ; Position within current labyrinth (0..lab_total_screens-1)
lab_total_screens   dta 0           ; Total number of screens in current labyrinth
incoming_col_idx    dta 0           ; Column index (0..39) currently streaming from screen buffer
level_tail_cols     dta 0           ; Countdown of tail empty columns (48..0) after last screen
scroll_accum_lo     dta 0           ; 16-bit scroll sub-pixel accumulator (low byte)
scroll_accum_hi     dta 0           ; 16-bit scroll sub-pixel accumulator (high byte)
hscrol_fine         dta 3           ; Fine horizontal scroll value (0..3 color clocks) for HSCROL ($D404)
hscrol_next         dta 3           ; Next frame staged fine scroll value (committed at VBLANK)
incoming_screen_ptr dta a(0)        ; 16-bit pointer to currently streaming screen's VRAM buffer

ring_col_offset     dta 0           ; Ring buffer horizontal column offset (0..47)
ring_write_col      dta 0           ; Target write column in ring buffer (0..47)
ring_lms_pending    dta 0           ; 1 = LMS update requested for next VBLANK

ring_row_base_lo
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

ring_row_base_hi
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

; Ping-Pong Staging Buffer Pointers & Screen IDs
cur_left_vram_ptr        dta a(0)
cur_left_blk_ptr         dta a(0)
cur_left_screen_id       dta 0
incoming_screen_vram_ptr dta a(0)
incoming_screen_blk_ptr  dta a(0)
incoming_screen_id       dta 0
bake_pending             dta 0           ; Incoming screen: 0 = ready, 1 = bake requested, 2 = in progress

; Dynamic Screen Baking Workspace Variables
bs_screen_id             dta 0
bs_obj_count             dta 0
bs_obj_idx               dta 0
bs_target_vram           dta a(0)
bs_target_blk            dta a(0)
bs_packed_xy             dta 0
bs_obj_code              dta 0
bs_obj_w                 dta 0
bs_obj_mask              dta 0
bs_obj_x                 dta 0
bs_strip_col             dta 0           ; First column of the strip being baked
bs_strip_width           dta 0           ; Columns per strip
bs_strip_end             dta 0           ; Column after the strip
bs_c_start               dta 0           ; Object columns inside the strip: start..end-1
bs_c_end                 dta 0
bs_rows_left             dta 0
bs_row_offset            dta a(0)

; --- Game Substate Variables ---
SUBSTATE_LEVEL_NAME      = 0
SUBSTATE_PLAYING         = 1
SUBSTATE_BONUS_COUNTDOWN = 2

BONUS_STEP_INTERVAL      = 2             ; Frames per energy character removed (~25 chars/s at 50Hz)
BONUS_POST_DELAY         = 15            ; Frames to wait after bar empty before next level (~0.3s)

game_substate            dta SUBSTATE_LEVEL_NAME
bonus_step_timer         dta 0
bonus_delay_counter      dta 0

calc_fps_sec        dta 0
calc_temp           dta 0
current_screen_idx  dta 0

; ==============================================================================
; PALETTE CONFIGURATION CELLS (editable during development / tuning)
; All colors used across the game screen and DLI interrupts
; ==============================================================================

; --- Action Screen Palette (set in dli_game_action & game_init) ---
pal_action_dragon   dta DRAGON_COLOR_1 ; COLPM0: Smok, pierwszy sprite (kolor z pliku sprite'a)
pal_action_dragon2  dta DRAGON_COLOR_2 ; COLPM1: Smok, drugi sprite (nakładanie: OR obu kolorów)
pal_action_breath   dta 130         ; COLPF3: Zianie ogniem / pociski / PF3_INV (ustawia set_level_colors)
FIRE_YELLOW         = $EE
FIRE_ORANGE         = $1A
FIRE_RED            = $24
; COLPF3 on the 7 flame scanlines (bottom to top): from the mouth and behind the color change
pal_fire_left       dta FIRE_RED, FIRE_ORANGE, FIRE_YELLOW, FIRE_YELLOW, FIRE_YELLOW, FIRE_ORANGE, FIRE_RED
pal_fire_right      dta FIRE_RED, FIRE_RED, FIRE_ORANGE, FIRE_ORANGE, FIRE_ORANGE, FIRE_RED, FIRE_RED
pal_action_bk       dta 0           ; COLBK:  Tło ekranu akcji i ramka (ustawia set_level_colors)
pal_action_pf0      dta 20          ; COLPF0: Pole gry 0 (ustawia set_level_colors)
pal_action_pf1      dta 24          ; COLPF1: Pole gry 1 (ustawia set_level_colors)
pal_action_pf2      dta 194         ; COLPF2: Pole gry 2 (ustawia set_level_colors)
pal_action_p2       dta $28         ; COLPM2: Gracz 2 - przeciwnik, kolor 1
pal_action_p3       dta $1A         ; COLPM3: Gracz 3 - przeciwnik, kolor 2

; Dragon colors while dying: full, 2/3, 1/3 and zero luminance (GTIA ignores bit 0)
dragon_fade_1
    dta DRAGON_COLOR_1
    dta [DRAGON_COLOR_1 & $F0] | [[[DRAGON_COLOR_1 & $0F] * 2 / 3] & $0E]
    dta [DRAGON_COLOR_1 & $F0] | [[[DRAGON_COLOR_1 & $0F] / 3] & $0E]
    dta DRAGON_COLOR_1 & $F0
dragon_fade_2
    dta DRAGON_COLOR_2
    dta [DRAGON_COLOR_2 & $F0] | [[[DRAGON_COLOR_2 & $0F] * 2 / 3] & $0E]
    dta [DRAGON_COLOR_2 & $F0] | [[[DRAGON_COLOR_2 & $0F] / 3] & $0E]
    dta DRAGON_COLOR_2 & $F0

; --- Top Status Bar Palette (dli_game_top, normal text) ---
pal_top_bar         dta $02, $04, $06, $08, $08, $06, $04, $02 ; COLPF1: Pasek energii smoka (color bar gradient 8 scanlines)
pal_top_bk          dta $70         ; COLPF2: Tło górnej linii - niebieski

; --- Bottom Status Bar Palette (dli_game_bottom, normal text) ---
pal_bottom_bar      dta $06, $08, $0a, $0c, $0c, $0a, $08, $06 ; COLPF1: Dolny pasek (color bar gradient 8 scanlines)
pal_bottom_bk       dta $30         ; COLPF2: Tło dolnej linii - fioletowy

; --- Bottom Status Bar Sprite Overlay Configuration ---
bot_bar_p0_x        dta BOTTOM_BAR_P0_X ; Pozycja X Sprite 0 (48: "LEVEL:01")
bot_bar_p1_x        dta 88              ; Pozycja X Sprite 1 (88: "SCORE:")
bot_bar_m_x         dta BOTTOM_BAR_M_X  ; Pozycja X Missile 1 (120: dwa ostatnie zera SCORE "00")
bot_bar_p2_x        dta 136             ; Pozycja X Sprite 2 (136: "LIVES:03")
bot_bar_p3_x        dta 176             ; Pozycja X Sprite 3 (176: "SHOTS:01")
bot_bar_pmg_y       dta 220           ; Pozycja pionowa Y paska PMG (indeks linii 0..255 w buforze)
pal_bottom_p0       dta $A0             ; Kolor Sprite 0 (cyan)
pal_bottom_p1       dta $90             ; Kolor Sprite 1 (blue-cyan)
pal_bottom_m        dta $90             ; Kolor Missile 1 (blue-cyan - dopasowany do SCORE)
pal_bottom_p2       dta $10             ; Kolor Sprite 2 (żółty)
pal_bottom_p3       dta $20             ; Kolor Sprite 3 (ognisty pomarańczowy / fire orange)

; --- Active Fire Missiles Shadow Registers ---
cur_hposm0          dta 0
cur_hposm1          dta 0
cur_hposm2          dta 0
cur_hposm3          dta 0
cur_sizem           dta 0

; --- Dragon Energy & Game Over State ---
COUNTER_FULL        dta 40          ; Remaining characters on the energy bar (40..0)
COUNTER_EIGHT       dta 83          ; Current animation character code at end of bar (strictly 83..90)
GAME_OVER_REASON    dta 0           ; Reason game ended
energy_acc_lo       dta 0           ; 16-bit Bresenham energy accumulator low
energy_acc_hi       dta 0           ; 16-bit Bresenham energy accumulator high

; --- Dragon Energy Configuration (upgradeable during gameplay) ---
DRAGON_INITIAL_ENERGY_SEC = 30      ; Initial dragon flight energy duration in seconds (~30s)
dragon_energy_sec   dta DRAGON_INITIAL_ENERGY_SEC ; Current energy capacity in seconds (upgradeable)

; Frame duration for dragon energy depletion (computed at runtime by calc_energy_frames)
energy_frames_lo    dta <1500
energy_frames_hi    dta >1500

; --- Game Status & Score Variables ---
LEVEL               dta 1           ; Current level (1 byte, 1..255)
LIVES               dta 3           ; Remaining lives (1 byte, 0..255)
SCORE               dta 0, 0, 0, 0  ; Score: 4 decimal digits (each 0..9)
SHOTS               dta 1           ; Dragon fire shots (1 byte, 0..255, initial: 1)

; --- Bottom Status Bar Blinking State ---
LIVES_BLINK_PERIOD  = 25            ; 25 frames = 0.5s @ 50Hz (half second)
lives_blink_timer   dta 25
lives_blink_state   dta 0           ; 0 = visible ('1'), 1 = blanked (' ')

; Game Over Reason Constants
REASON_NONE         = 0
REASON_ENERGY_EMPTY = 1             ; Energia smoka wyczerpana
REASON_LIVES_OUT    = 2             ; Skończyły się życia
REASON_PLAYER_QUIT  = 3             ; Gracz zakończył grę (START)
REASON_SUCCESS      = 4             ; Sukces - ukończone wszystkie poziomy

status_line_lo
    dta <GAME_STATUS_VRAM, <(GAME_STATUS_VRAM + 40)

; --- Dragon State Variables ---
dragon_x            dta DRAGON_START_X
dragon_y            dta DRAGON_START_Y
dragon_prev_y       dta DRAGON_START_Y
dragon_sub_y        dta 0
dragon_vel_lo       dta 0
dragon_vel_hi       dta 0

; --- Dragon Death State Variables ---
dragon_dying        dta 0           ; 0 = active/controllable, 1 = dying sequence
dragon_recharging   dta 0           ; 0 = normal, 1 = recharging via PF3 collision
dragon_hit_pending  dta 0           ; Scroll distance (color clocks) of the current obstacle contact
dragon_p0pf         dta 0           ; Latched P0PF | P1PF collision registers from action area
death_timer         dta 0           ; Countdown timer for 2s death sequence (100..0)
death_move_timer    dta 0           ; Sub-frame timer for horizontal shift (6..1)


; --- Fire Breathing State Variables ---
fire_state          dta 0           ; 0 = inactive, 1 = expanding, 2 = peak, 3 = retracting
fire_frame          dta 0           ; Frame 0..7
fire_timer          dta 0           ; Countdown timer in frames
fire_dli_on         dta 0           ; Row DLIs of the action area enabled in the display list
fire_prev_y         dta 0           ; Previous scanline Y rendered in M_ADDR

; --- Fire Animation & Geometry Tables (8 frames) ---
; Ease-in durations: Frame 0 longest (7 frames), Frame 6 shortest (1 frame)
fire_duration_tbl
    dta 7, 5, 4, 3, 2, 2, 1, 2

; --- Fire Breath Sound Tables (POKEY Channels 1 & 2 across 8 frames) ---
fire_snd_audf1      dta $3C, $34, $2C, $24, $20, $1C, $1A, $18 ; Ch 1 Pitch (lower = deeper roar)
fire_snd_audc1      dta $04, $06, $08, $0A, $0C, $0D, $0E, $0F ; Ch 1 Volume (distortion $00 = complex noise)
fire_snd_audf2      dta $30, $28, $20, $1C, $18, $16, $14, $12 ; Ch 2 Pitch (white noise rate)
fire_snd_audc2      dta $83, $85, $87, $89, $8B, $8C, $8D, $8E ; Ch 2 Volume (distortion $80 = white noise hiss)

; SIZEM: 2-bits per missile (M3..M0): $00, $01, $05, $07, $17, $1F, $5F, $7F
fire_sizem_tbl
    dta $00, $01, $05, $07, $17, $1F, $5F, $7F

; Horizontal offsets from the hot spot for M0..M3 (0 = inactive/offscreen)
fire_off_m0
    dta 1, 1, 1, 1, 1, 1, 1, 1
fire_off_m1
    dta 0, 5, 5, 9, 9, 9, 9, 9
fire_off_m2
    dta 0, 0, 9, 13, 13, 17, 17, 17
fire_off_m3
    dta 0, 0, 0, 0, 17, 21, 21, 25

; Pattern byte offset per frame (7 bytes per frame)
fire_pattern_idx
    dta 0, 7, 14, 21, 28, 35, 42, 49

; 7 scanlines per frame (M3=bits 7-6, M2=bits 5-4, M1=bits 3-2, M0=bits 1-0)
fire_pattern_data
    ; Frame 0: tiny spark at mouth (~1 line height)
    dta %00000000
    dta %00000000
    dta %00000000
    dta %00000011
    dta %00000000
    dta %00000000
    dta %00000000

    ; Frame 1: M0 2x, M1 emerging (~2-3 lines height)
    dta %00000000
    dta %00000000
    dta %00000101
    dta %00001111
    dta %00000110
    dta %00000000
    dta %00000000

    ; Frame 2: M0 2x, M1 2x, M2 emerging (~3 lines height)
    dta %00000000
    dta %00000000
    dta %00011101
    dta %00111111
    dta %00011110
    dta %00000000
    dta %00000000

    ; Frame 3: M0 4x, M1 2x, M2 1x (~4 lines height)
    dta %00000000
    dta %00010100
    dta %00111101
    dta %00111111
    dta %00111111
    dta %00010100
    dta %00000000

    ; Frame 4: M0 4x, M1 2x, M2 2x, M3 emerging (~5 lines height)
    dta %00000000
    dta %01110100
    dta %11111101
    dta %11111111
    dta %11111110
    dta %01110100
    dta %00000000

    ; Frame 5: M0 4x, M1 4x, M2 2x, M3 1x (~6 lines height)
    dta %01010000
    dta %11110100
    dta %11111101
    dta %11111111
    dta %11111111
    dta %11111100
    dta %01010000

    ; Frame 6: M0 4x, M1 4x, M2 2x, M3 2x (flickering flame tongue, ~7 lines)
    dta %01100000
    dta %11110100
    dta %10111101
    dta %11111111
    dta %11111110
    dta %11111100
    dta %10010000

    ; Frame 7: Full flame tongue, organic jagged edges (7 lines height)
    dta %10110000
    dta %11110100
    dta %11111101
    dta %11111111
    dta %11111111
    dta %11111101
    dta %01110000

; --- 16-bit Animation & Scroll Variables ---
ANIM_PHASE          dta a(0)        ; 16-bit Phase Accumulator: low=fraction, high=frame (0..5)
ANIM_SPEED          dta a(BASE_HOVER_SPEED) ; 16-bit Animation rate: BASE_HOVER_SPEED + (SCROLL_SPEED / 4)
SCROLL_SPEED        dta a(0)        ; 16-bit Horizontal scroll speed (8.8 fixed-point)

; --- Status Bar Text Data (ANTIC display codes) ---
status_bottom_txt
    dta 40, d'LEVEL:01  SCORE:0000  LIVES:03  SHOTS:01'
