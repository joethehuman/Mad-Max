#pragma bank 199
#include "story_film.h"
#include "story_apu.h"
#include "mind.h"
#include "tape.h"

extern const uint8_t story_catalog[STORY_COUNT];
extern const uint16_t story_addresses[STORY_COUNT], story_lengths[STORY_COUNT];
extern uint16_t story_address;
void story_rewind_audio(void) NONBANKED;
void story_emit(uint8_t value) NONBANKED;
uint8_t story_recording, story_sound_enabled, story_skip_mask, story_keys;
extern uint8_t story_audio_overflow;

void story_log_register(uint8_t reg, uint8_t value) NONBANKED {
    story_emit(reg); story_emit(value);
}
extern uint8_t story_bank, story_next;
extern uint8_t story_ticks, story_caption_state;
uint8_t story_holding;
void story_init(void) NONBANKED;
void story_field(void) NONBANKED;
void story_flip(void) NONBANKED;
volatile uint8_t story_active;
volatile uint16_t story_elapsed;

static void film_maps(void) {
    uint8_t ids[20], tile = 0;
    VBK_REG = 0;
    for (uint8_t row = 0; row < 18; ++row) {
        for (uint8_t x = 0; x < 20; ++x) ids[x] = tile++;
        if (tile == 180) tile = 0;
        set_data((uint8_t *)(0x9800u + row * 32u), ids, 20);
        for (uint8_t x = 0; x < 20; ++x) ids[x] += 192;
        set_data((uint8_t *)(0x9c00u + row * 32u), ids, 20);
    }
}

uint8_t story_play(uint8_t scene, uint8_t skip_keys, uint8_t skip_after) BANKED {
    story_bank = story_catalog[scene];
    if (!story_bank) return 0;
    story_address = story_addresses[scene];
    tape_dim_display();
    mind_map_count = 0;
    film_maps();
    const uint8_t previous_ie = IE_REG, previous_stat = STAT_REG, previous_lyc = LYC_REG;
    uint8_t last = joypad();
    disable_interrupts();
    /* The CGB still fetches objects with sprites hidden. Publish the cleared
       shadow OAM so gameplay sprites cannot shorten the film's HBlanks. */
    ENABLE_OAM_DMA;
    refresh_OAM();
    DISABLE_OAM_DMA;
    const uint16_t length = story_lengths[scene];
    uint16_t score_start = tape_score_frame;
    uint8_t fade_wait = 0;
    uint8_t pending=(scene==STORY_SCHOOL || scene==STORY_TAPE)?2:
                    (scene==STORY_RELEASE || scene==STORY_SNOW_BALL);
    uint8_t acknowledged=0;
    story_holding=0;
    story_skip_mask = skip_keys | (pending ? J_A : 0);
    story_sound_enabled = scene != STORY_SCHOOL && scene != STORY_RELEASE;
    story_recording = 1;
    story_audio_overflow = 0;
    story_fade = 0;
    story_rewind_audio();
    for (uint16_t tick = 0; story_sound_enabled && tick < length; ++tick) {
        switch (scene) {
        case STORY_CEMETERY:
            if (tick == 374) { grit(0x64, 0x93); chime(1); }
            if (tick == 394) chime(2);
            break;
        case STORY_SNOW_BALL: snowball_picture_audio(tick); break;
        case STORY_CAPTURE: cave_picture_audio(tick); break;
        case STORY_TAPE: tape_picture_audio(tick); break;
        case STORY_REUNION:
            if (tick >= length - 132 && !(fade_wait--)) {
                ++story_fade; fade_wait = 5;
            }
            reunion_picture_audio(); break;
        }
        story_emit(0);
    }
    story_emit(0); /* The last visible scanline has no following audio frame. */
    story_recording = 0;
    if (story_audio_overflow) { story_sound_enabled = 0; silence(); }
    tape_score_frame = score_start;
    story_rewind_audio();
    if (scene == STORY_TAPE) { tape_shot = 1; tape_elapsed = 0; }
    story_active = scene + 1;
    story_elapsed = 0;
    story_init();
    for (;;) {
        story_field();
        ++story_elapsed;
        if(pending){
            if(story_caption_state && (story_keys & ~last & J_A))acknowledged=1;
            last=story_keys;
        }else if (skip_keys) {
            uint8_t keys = story_keys;
            if (story_elapsed > skip_after && ((keys & ~last) & skip_keys)) break;
            last = keys;
        }
        if (!--story_ticks) {
            if(story_caption_state==2){
                story_holding=1;
                last=story_keys;
                while(!acknowledged){
                    story_field();
                    uint8_t hit=story_keys & ~last;
                    last=story_keys;
                    if(hit & J_A)break;
                }
                acknowledged=0;story_holding=0;
                if(pending)--pending;
            }
            if (!story_next) break;
            story_flip();
        }
    }
    /* Return with a black screen while the caller restores its own map and HUD. */
    BCPS_REG = 0x80;
    for (uint8_t i = 0; i < 64; ++i) BCPD_REG = 0;
    flags();
    VBK_REG = 0;
    STAT_REG = previous_stat;
    LYC_REG = previous_lyc;
    IF_REG = 0;
    IE_REG = previous_ie;
    story_active = 0;
    enable_interrupts();
    return 1;
}
