/* first_run.c, bank 111. Present the existing prompts in their original beam
   slot. The game performs a deliberately expensive glyph conversion when a
   cue changes. During an impact that conversion still runs; generic filler
   goes to a never-displayed window row so it cannot flash for a scanout.
   Fixed-time branches retain the original _line, window and return phases.
   B tracks CLEARED, C carries the prompt id through the first line call. */
static const char *const hud_lines[] = {
        "FOLLOW THE MUSIC >", "A  JUMP AT CRACKS", "DOWN  DUCK THE SWEEP",
        "WATCH THE SHADOW", "UP RIDGE  DOWN COVER", "RIDGE / HOLD A",
        "COVER / KEEP LOW", "THE BROKEN CLOCK", "THE LIGHT IS CLOSE",
        "KEEP RUNNING >", "GROUND GAVE WAY", "THE STORM CAUGHT UP",
        "LUCAS / MAX?", "START RESUME / B END", "LUCAS'S TAPE >",
        "JUMP THEN TUCK", "COVER OUT / UP RIDGE", "LUCAS >",
        "HOLD A NOW", "LONG GAP AHEAD", "THE COVER IS GONE", "GROUND GAVE WAY"
    };
static const char hud_false_exit[]="THE LIGHT IS HERE...", hud_pause_line[]="CONTINUE STARTS OVER",
    hud_max_lucas[]="MAX / LUCAS?", hud_ridge_line[]="UP  TAKE THE RIDGE", hud_quick_retry[]="A  QUICK RETRY";
static void prompt(uint8_t id) NAKED {
    id;
    __asm
        dec sp
        dec sp
        ld c, a
        ld a, (#_last_prompt)
        sub a, c
        jp Z, done$
        ld hl, #_last_prompt
        ld (hl), c
        ld a, c
        sub a, #0x0c
        ld a, #0x01
        jr Z, clear_flag$
        xor a, a
        clear_flag$:
        ld b, a
        bit 0, b
        jr Z, cue_text$
        ld a, (#_finale)
        or a, a
        jr NZ, cue_text$
        ld de, #_hud_false_exit
        xor a
        .rept 15
        nop
        .endm
        jr have_destination$
        cue_text$:
        ld de,#_hud_lines
        ld l,c
        ld h,#0
        add hl,hl
        add hl,de
        ld a,(hl+)
        ld d,(hl)
        ld e,a
        ; All three routes spend exactly 72 T before the glyph converter.
        ; A newly entered/retried course cannot consult stale overlay RAM:
        ; approach() resets run_stumble before its first cue.
        ld a,(_run_stumble)
        or a
        jr z,cold_dest$
        ld a,c
        or a
        jr nz,warm_visible$
        ld a,HUD_SINK
        jr have_destination$
        cold_dest$:
        .rept 7
        nop
        .endm
        jr have_destination$
        warm_visible$:
        xor a
        .rept 5
        nop
        .endm
        have_destination$:
        push bc
        call _line
        pop bc
        ld a, c
        sub a, #0x0d
        ld a, #0x01
        jr Z, pause_flag$
        xor a, a
        pause_flag$:
        ld d, a
        ld a, c
        sub a, #0x15
        ld a, #0x01
        jr Z, ridge_flag$
        xor a, a
        ridge_flag$:
        ld e, a
        ld a, d
        or a, a
        jr NZ, second_row$
        or a, b
        jr Z, retry_check$
        ld a, (#_finale)
        or a, a
        jr Z, second_row$
        retry_check$:
        ld a,c
        cp a,#0x0a
        jr Z, second_row$
        sub a, #0x0b
        jr Z, second_row$
        ld a, e
        or a, a
        jr Z, one_row$
        second_row$:
        ld a, d
        or a, a
        jr Z, not_paused$
        ld de, #_hud_pause_line
        jr second_selected$
        not_paused$:
        ld a, b
        or a, a
        jr Z, not_cleared$
        ld de, #_hud_max_lucas
        jr second_selected$
        not_cleared$:
        ld a, e
        or a, a
        jr Z, ordinary_retry$
        ld de, #_hud_ridge_line
        jr second_selected$
        ordinary_retry$:
        ld de, #_hud_quick_retry
        second_selected$:
        ld a, #0x01
        call _line
        ld a, #0x07
        ldh (_WX_REG + 0), a
        ld a, #0x80
        ldh (_WY_REG + 0), a
        jr done$
        one_row$:
        ld a, #0x07
        ldh (_WX_REG + 0), a
        ld a, #0x88
        ldh (_WY_REG + 0), a
        done$:
        inc sp
        inc sp
        ret
    __endasm;
}
