; ==============================================================================
; JABBERWOCKY — Main Entry Point & State Machine
; Target: Atari 800XL / 65XE
; ==============================================================================

    icl 'hardware.asm'
    icl 'zeropage.asm'

; ---- Memory Map Equates ----
LOW_CODE_ADDR   = $0800             ; Auxiliary engines & data in Low RAM ($0800-$1FFF)
CODE_ADDR       = $2800             ; Starts after PMG ($2000-$27FF)
DLIST_ADDR      = $6610             ; Display lists (after the status bar)
VRAM_ADDR       = $4000
STUB_VRAM       = $B000             ; Dedicated 960-byte text buffer ($B000-$B3BF) for Intro, Level Name, Game Over
GAME_ACTION_VRAM   = $6000            ; 1056-byte action playfield Mirror Ring Buffer ($6000-$641F, 11 lines Antic 5 x 96 B)
ACTION_ROW_STRIDE  = 96               ; 96 bytes per row in mirror ring buffer (48 primary + 48 duplicate mirror)
ACTION_TOP_SCANLINE = 42              ; First scanline (= PMG buffer index) of the action playfield:
                                      ; 8 (ANTIC start) + 24 blank + 8 status line + 2 blank
GAME_STATUS_VRAM   = $6420            ; 80-byte status bar ($6420-$646F, 2 lines Antic 2)
FONT_ADDR          = $5C00             ; 1024-byte font ($5C00-$5FFF, 1KB aligned)
GAME_FONT_ADDR     = $6800             ; 1024-byte action playfield font ($6800-$6BFF, 1KB aligned)
WORLD_DATA_ADDR    = $6C00             ; World data (screens, labyrinths, objects, starts at $6C00)

PM_ADDR         = $2000             ; 2KB aligned PMG buffer ($2000-$27FF)
M_ADDR          = PM_ADDR + $0300   ; Missiles buffer ($2300-$23FF, 256 bytes)
P0_ADDR         = PM_ADDR + $0400   ; Player 0 buffer
P1_ADDR         = PM_ADDR + $0500   ; Player 1 buffer
P2_ADDR         = PM_ADDR + $0600   ; Player 2 buffer
P3_ADDR         = PM_ADDR + $0700   ; Player 3 buffer

SPRITE_X        = 83                ; Horizontal position of Player 0
SPRITE_W        = 32                ; Width in color clocks (8 pixels * 4)
SPRITE_Y        = 32                ; Vertical start line
SPRITE_H        = 43                ; 43 lines high
SPRITE_COL      = $C4               ; Green color (Hue $C, Lum 4)

; ---- Game States ----
STATE_TITLE      = 0
STATE_INTRO      = 1
STATE_GAME       = 2
STATE_GAME_OVER  = 3
STATE_TOP_SCORES = 4
STATE_ENTER_NAME = 5

; ==============================================================================
; LOW CODE / AUXILIARY ENGINES (Low RAM $0800-$1FFF)
; ==============================================================================
    org LOW_CODE_ADDR

; Disable BASIC ROM in PORTB ($D301) during XEX load via INITAD vector ($02E2).
; Bit 1 = 1 disables BASIC ROM, unlocking 8 KB of RAM ($A000-$BFFF) needed for world_data.
; Bit 0 = 1 keeps OS ROM enabled ($C000-$FFFF) for VBLANK / RTCLOK interrupts.
disable_basic
    sei
    lda PORTB
    ora #$02
    sta PORTB
    cli
    rts
@end

    org INITAD
    dta a(disable_basic)

    org @end
engine
    icl 'engine/charset_anim.asm'
    icl 'engine/sound.asm'
    icl 'engine/music.asm'
    icl 'engine/flame_collision.asm'
    icl 'engine/level_name.asm'
    icl 'gen/dragon_sprite.asm'
    icl 'scenes/text_utils.asm'
    icl 'scenes/intro.asm'

    .if * > PM_ADDR
    .error 'LOW_CODE exceeded PM_ADDR ($2000)'
    .endif

; ==============================================================================
; CODE SEGMENT
; ==============================================================================
    org CODE_ADDR

start
    ; Ensure BASIC ROM is disabled and interrupts are enabled for OS VBLANK / RTCLOK
    jsr disable_basic
    cli

    ; Set default text font ($7000)
    lda #>FONT_ADDR
    sta CHBASE
    sta CHBAS

    ; Initialize state machine
    lda #STATE_INTRO
    sta game_state
    lda #$FF
    sta prev_state
    lda #0
    sta fire_pressed
    sta prev_trig

main_loop
    ; Wait for next vertical blank
    lda RTCLOK+2
@wait_frame
    cmp RTCLOK+2
    beq @wait_frame

    ; Update audio subsystem (50 Hz frame tick)
    jsr Audio_Update

    ; Update inputs (joystick fire edge detection)
    jsr update_input

    ; Dispatch current state
    jsr dispatch_state

    jmp main_loop

; ---- Input Update Routine ----
update_input
    lda #0
    sta fire_pressed

    ; STRIG0 is updated by OS VBLANK: 0 = pressed, 1 = released
    lda STRIG0
    bne @btn_released

    ; Button is currently down (0)
    ldx prev_trig
    cpx #1
    bne @btn_done

    ; Edge transition detected (was 1, now 0)
    lda #1
    sta fire_pressed
    lda #0
    sta prev_trig
    rts

@btn_released
    lda #1
    sta prev_trig

@btn_done
    rts

; ---- State Machine Dispatcher ----
dispatch_state
    lda game_state
    cmp prev_state
    beq @run_current

    ; State transition: run new state's _init
    sta prev_state
    asl
    tax
    lda scene_init_tbl,x
    sta jmp_target
    lda scene_init_tbl+1,x
    sta jmp_target+1
    jsr call_target
    rts

@run_current
    lda game_state
    asl
    tax
    lda scene_run_tbl,x
    sta jmp_target
    lda scene_run_tbl+1,x
    sta jmp_target+1
    jsr call_target
    rts

call_target
    jmp (jmp_target)

; ---- State Machine Variables & Jump Tables ----
game_state      dta STATE_INTRO
prev_state      dta $FF
fire_pressed    dta 0
prev_trig       dta 0
jmp_target      dta a(0)

scene_init_tbl
    dta a(title_init)
    dta a(intro_init)
    dta a(game_init)
    dta a(gameover_init)
    dta a(top_scores_init)
    dta a(enter_name_init)

scene_run_tbl
    dta a(title_run)
    dta a(intro_run)
    dta a(game_run)
    dta a(gameover_run)
    dta a(top_scores_run)
    dta a(enter_name_run)

; ---- Include Scene Modules ----
    icl 'scenes/game.asm'

; ==============================================================================
; SCREEN MEMORY (VRAM)
; Title image: 7,016 bytes ($4000-$5B67)
; ==============================================================================
    org VRAM_ADDR
    ins 'gen/title.bin'

; ==============================================================================
; DEFAULT FONT DATA
; 1024-byte character set ($5C00-$5FFF, 1KB aligned)
; ==============================================================================
    org FONT_ADDR
font_data
    ins 'fonts/text.fnt'

; ==============================================================================
; DISPLAY LIST SEGMENTS (within $6800 - $6BFF, never crossing 1KB boundary)
; ==============================================================================
    org DLIST_ADDR

; Display list for Title Screen (ANTIC Mode F, 320x175)
dlist_title
    dta DL_BLANK8
    dta DL_BLANK8
    dta DL_BLANK8

    ; First 4KB segment: 102 lines of ANTIC Mode F (102 * 40 = 4080 bytes)
    dta DL_MODE_F | DL_LMS, a(VRAM_ADDR)
    :101 dta DL_MODE_F

    ; Second 4KB segment (LMS at $5000): 73 lines of ANTIC Mode F (73 * 40 = 2920 bytes)
    dta DL_MODE_F | DL_LMS, a(VRAM_ADDR + $1000)
    :72 dta DL_MODE_F

    ; Blank spacing lines between Mode F graphics and scroll line
    dta DL_BLANK4

    ; 1 blank scanline with DLI right before ANTIC Mode 2 scroll line
    dta DL_BLANK1 | DL_DLI

    ; 1 line ANTIC Mode 2 (40 chars visible, 48 fetched with DL_HSCROL)
    dta DL_MODE_2 | DL_LMS | DL_HSCROL, a(title_scroll_vram)

    dta DL_JVB, a(dlist_title)

; Display list for Stub Text Screens (ANTIC Mode 2, 40x24)
dlist_stub
    dta DL_BLANK8
    dta DL_BLANK8
    dta DL_BLANK8

    dta DL_MODE_2 | DL_LMS, a(STUB_VRAM)
    :23 dta DL_MODE_2

    dta DL_JVB, a(dlist_stub)

; Display list for Top Scores Screen (ANTIC Mode 2 with DL_BLANK4 spacing between scores)
dlist_top_scores
    :2 dta DL_BLANK8

    dta DL_MODE_2 | DL_LMS, a(STUB_VRAM)  ; Row 0: "JABBERWOCKY"
    dta DL_BLANK8
    dta DL_MODE_2                         ; Row 1: "TOP SCORES"
    dta DL_BLANK8
    dta DL_MODE_2                         ; Row 2: "RANK  NAME   SCORE"
    dta DL_BLANK4

    ; 10 score rows with DL_BLANK4 between each pair
    dta DL_MODE_2                         ; Row 3: Score 1
    dta DL_BLANK4
    dta DL_MODE_2                         ; Row 4: Score 2
    dta DL_BLANK4
    dta DL_MODE_2                         ; Row 5: Score 3
    dta DL_BLANK4
    dta DL_MODE_2                         ; Row 6: Score 4
    dta DL_BLANK4
    dta DL_MODE_2                         ; Row 7: Score 5
    dta DL_BLANK4
    dta DL_MODE_2                         ; Row 8: Score 6
    dta DL_BLANK4
    dta DL_MODE_2                         ; Row 9: Score 7
    dta DL_BLANK4
    dta DL_MODE_2                         ; Row 10: Score 8
    dta DL_BLANK4
    dta DL_MODE_2                         ; Row 11: Score 9
    dta DL_BLANK4
    dta DL_MODE_2                         ; Row 12: Score 10

    dta DL_BLANK8
    dta DL_MODE_2                         ; Row 13: ">> PRESS FIRE TO CONTINUE <<"
    dta DL_JVB, a(dlist_top_scores)


; Display list for Intro Scene (ANTIC Mode 2, 40x24 with 4 DLIs before text lines)
dlist_intro
    dta DL_BLANK8
    dta DL_BLANK8
    dta DL_BLANK8

    dta DL_MODE_2 | DL_LMS, a(STUB_VRAM)
    :7 dta DL_MODE_2
    dta DL_MODE_2 | DL_DLI      ; Row 8: DLI 1 triggers before row 9
    dta DL_MODE_2               ; Row 9: Text line 1
    dta DL_MODE_2 | DL_DLI      ; Row 10: DLI 2 triggers before row 11
    dta DL_MODE_2               ; Row 11: Text line 2
    dta DL_MODE_2 | DL_DLI      ; Row 12: DLI 3 triggers before row 13
    dta DL_MODE_2               ; Row 13: Text line 3
    dta DL_MODE_2 | DL_DLI      ; Row 14: DLI 4 triggers before row 15
    dta DL_MODE_2               ; Row 15: Text line 4
    :8 dta DL_MODE_2            ; Rows 16..23

    dta DL_JVB, a(dlist_intro)

; Display list for Level Name Screen (ANTIC Mode 2, 1 centered line, 232 scanlines total)
dlist_level_name
    :14 dta DL_BLANK8
    dta DL_MODE_2 | DL_LMS, a(STUB_VRAM)
    :14 dta DL_BLANK8
    dta DL_JVB, a(dlist_level_name)

; Display list for Main Game Screen (1 line ANTIC 2 + 11 lines ANTIC 5 + 1 line ANTIC 2)
dlist_game
    dta DL_BLANK8
    dta DL_BLANK8
    dta DL_BLANK8 | DL_DLI      ; DLI 1: triggers before top status line (sets text color $FA)

    ; Top status bar: 1 line of ANTIC Mode 2 (40x1, 8 scanlines)
    dta DL_MODE_2 | DL_LMS | DL_DLI, a(GAME_STATUS_VRAM) ; DLI 2: triggers after top status line (restores action palette)
    dta DL_BLANK2 ; 2 empty line

    ; Action playfield: 11 lines of ANTIC Mode 5 with per-row LMS in Mirror Ring Buffer ($6000-$641F)
dlist_game_action_lms
    dta DL_MODE_5 | DL_LMS | DL_HSCROL, a(GAME_ACTION_VRAM + 0 * 96)
    dta DL_MODE_5 | DL_LMS | DL_HSCROL, a(GAME_ACTION_VRAM + 1 * 96)
    dta DL_MODE_5 | DL_LMS | DL_HSCROL, a(GAME_ACTION_VRAM + 2 * 96)
    dta DL_MODE_5 | DL_LMS | DL_HSCROL, a(GAME_ACTION_VRAM + 3 * 96)
    dta DL_MODE_5 | DL_LMS | DL_HSCROL, a(GAME_ACTION_VRAM + 4 * 96)
    dta DL_MODE_5 | DL_LMS | DL_HSCROL, a(GAME_ACTION_VRAM + 5 * 96)
    dta DL_MODE_5 | DL_LMS | DL_HSCROL, a(GAME_ACTION_VRAM + 6 * 96)
    dta DL_MODE_5 | DL_LMS | DL_HSCROL, a(GAME_ACTION_VRAM + 7 * 96)
    dta DL_MODE_5 | DL_LMS | DL_HSCROL, a(GAME_ACTION_VRAM + 8 * 96)
    dta DL_MODE_5 | DL_LMS | DL_HSCROL, a(GAME_ACTION_VRAM + 9 * 96)
    dta DL_MODE_5 | DL_LMS | DL_HSCROL, a(GAME_ACTION_VRAM + 10 * 96)

    ; 1 blank line with DLI before bottom status bar
    dta DL_BLANK1 | DL_DLI      ; DLI 3: triggers before bottom status line (sets text color $34)
    dta DL_BLANK1
    
    ; Bottom status bar: 1 line of ANTIC Mode 2 (40x1, 8 scanlines)
    dta DL_MODE_2 | DL_LMS, a(GAME_STATUS_VRAM + 40)

    dta DL_JVB, a(dlist_game)

; ==============================================================================
; GAME PLAYFIELD FONT DATA (ANTIC Mode 4/5)
; 1024-byte character set ($6800-$6BFF, 1KB aligned)
; ==============================================================================
    org GAME_FONT_ADDR
game_font_data
    ins 'fonts/game.fnt'

; ==============================================================================
; WORLD DATA SEGMENT (Screens, Labyrinths, Object tables)
; Generated by scripts/labirynt_builder.py
; ==============================================================================
    org WORLD_DATA_ADDR
    icl 'gen/world_obj_tiles.asm'
    icl 'gen/world_data.asm'

; ==============================================================================
; DUAL SCREEN STAGING BUFFERS (1760 B for Ping-Pong Staging)
; ==============================================================================
screen_buf_a_vram   :440 dta 0
screen_buf_a_blk    :440 dta 0
screen_buf_b_vram   :440 dta 0
screen_buf_b_blk    :440 dta 0

; Destroyed / collected object flags of every screen (see engine/flame_collision.asm)
screen_obj_destroyed :SCREEN_DESTROYED_SIZE dta 0

    .if WORLD_SCREENS_COUNT > MAX_WORLD_SCREENS
    .error 'Too many screens for screen_obj_destroyed (MAX_WORLD_SCREENS)'
    .endif

    .if * > MUSIC_DATA_ADDR
    .error 'WORLD_DATA and staging buffers exceeded MUSIC_DATA_ADDR ($9000)'
    .endif

; ==============================================================================
; CMC MUSIC DATA & RELOCATABLE PLAYER (Free RAM $9000 - $A155)
; ==============================================================================
    org MUSIC_DATA_ADDR
music_data
    ins 'gen/music.cmc'

    org CMC_PLAYER_ADDR
    icl 'engine/cmc_player_reloc.asm'

; ==============================================================================
; ENEMIES (code and sprites, right after the music player)
; ==============================================================================
    icl 'engine/enemy.asm'

    .if * > STUB_VRAM
    .error 'Enemy code and sprites exceeded STUB_VRAM ($B000)'
    .endif

; ==============================================================================
; STUB TEXT VRAM BUFFER (960 B for Intro, Level Name, Game Over screens)
; ==============================================================================
    org STUB_VRAM
stub_vram_buf       :960 dta 0

; ==============================================================================
; SCENES: TITLE, TOP SCORES, HIGH SCORE ENTRY & GAME OVER (High RAM $B3C0+)
; ==============================================================================
    org STUB_VRAM + 960
    icl 'scenes/title.asm'
    icl 'scenes/top_scores.asm'
    icl 'scenes/gameover.asm'

; ==============================================================================
; RUN ADDRESS VECTOR
; ==============================================================================
    org RUNAD
    dta a(start)
