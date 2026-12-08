/* Implementation-private: included once by first_run.c in ROM bank 111. */
/* Early storm lessons precede any possible fork (x + 55 < 1088). This bank-local
   VRAM service fits in the original early null-search plus the saved slot-clear
   time. Physics, camera, sound and the live scheduler are not hooked. */
static const RunFork *effects_fork(uint16_t x, uint8_t lookahead) NAKED {
    x; lookahead;
    __asm
    _hud_lookup::
        ; DE = runner x. Before x1024 neither course has a fork in this lookahead.
        ld a,d
        cp #4
        jr c,early_hud$
        ; All later gameplay delegates to the unchanged original search.
        ld c,#34
    late_fork_delay$:
        dec c
        jr nz,late_fork_delay$

        ld a,#55
        jp _fork_at
    early_hud$:
        ld a,(_finale)
        or a
        jr z,same_fork_budget$
        ld c,#34
    final_fork_delay$:
        dec c
        jr nz,final_fork_delay$
        nop
    same_fork_budget$:
        ; Established timing: the two-fork Final Run scan costs 548 more T.
        ld a,(_run_stumble)
        cp #36
        jp c,cold_fork$
        ld a,e
        rlca
        ld a,d
        rla
        ld l,a
        ld a,(_finale)
        rrca
        or l
        ld l,a
        ; Page-local lookups: course and x band, recovery timer, then base HUD.
        ld h,#>_hud_zones
        ld b,(hl)
        ld a,(_run_stumble)
        ld l,a
        ld h,#>_hud_times
        ld a,(hl)
        or b
        ld b,a
        ld a,(_last_prompt)
        and #31
        ld l,a
        ld h,#>_hud_cues
        ld a,(hl)
        or b
        or #64
        ld l,a
        ld a,(hl)
        ; 255 means no write: leave terminal, route and other actionable rows intact.
        cp #255
        jp z,no_row$
        add a,a
        ; Five bank-local unrolled text routines follow the 128-byte dispatch table.
        add a,#128
        ld l,a
        ld a,(hl+)
        ld h,(hl)
        ld l,a
        jp (hl)
    no_row$:
        ld c,#71
    inactive_row_delay$:
        dec c
        jr nz,inactive_row_delay$

        ld bc,#0
        ret
    cold_fork$:
        ld c,#46
    cold_fork_delay$:
        dec c
        jr nz,cold_fork_delay$
        nop
        ld bc,#0
        ret

#include "storm_hud_rows.inc"
    __endasm;
}
