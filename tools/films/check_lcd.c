/* Exercise the cartridge's scanline player on SameBoy's cycle-timed CGB LCD. */
#include <gb.h>
#include <stdio.h>
#include <string.h>

static unsigned active_address, palette_writes, blocked_writes;
static uint32_t pixels[160 * 144];

static uint32_t rgb(GB_gameboy_t *gb, uint8_t red, uint8_t green, uint8_t blue) {
    (void)gb;
    return (uint32_t)red << 16 | (uint32_t)green << 8 | blue;
}

static unsigned symbol(const char *path, const char *name) {
    FILE *file = fopen(path, "r");
    if (!file) return 0;
    char line[256], label[128];
    unsigned address;
    while (fgets(line, sizeof line, file)) {
        if (sscanf(line, "DEF %127s 0x%x", label, &address) == 2 && !strcmp(name, label)) {
            fclose(file);
            return address;
        }
    }
    fclose(file);
    return 0;
}

static bool check_write(GB_gameboy_t *gb, uint16_t address, uint8_t value) {
    (void)value;
    if (address == 0xff69 && GB_safe_read_memory(gb, active_address) == 7) {
        ++palette_writes;
        if ((GB_safe_read_memory(gb, 0xff41) & 3) == 3) ++blocked_writes;
    }
    return true;
}

static void advance(GB_gameboy_t *gb, unsigned frames, GB_key_mask_t keys) {
    GB_set_key_mask(gb, keys);
    while (frames--) GB_run_frame(gb);
}

int main(int argc, char **argv) {
    if (argc != 4) {
        fprintf(stderr, "usage: %s game.gbc game.noi cgb_boot.bin\n", argv[0]);
        return 2;
    }
    active_address = symbol(argv[2], "_story_active");
    unsigned holding = symbol(argv[2], "_story_holding");
    GB_gameboy_t *gb = GB_init(GB_alloc(), GB_MODEL_CGB_D);
    if (!active_address || !holding || GB_load_rom(gb, argv[1]) || GB_load_boot_rom(gb, argv[3])) {
        fprintf(stderr, "Could not load the ROM, its film symbols or the CGB boot ROM.\n");
        GB_dealloc(gb);
        return 2;
    }

    GB_set_rgb_encode_callback(gb, rgb);
    GB_set_pixels_output(gb, pixels);
    GB_set_turbo_mode(gb, true, true);
    advance(gb, 400, 0);
    advance(gb, 8, GB_KEY_START_MASK | GB_KEY_SELECT_MASK);
    advance(gb, 18, 0);
    for (unsigned i = 0; i < 2; ++i) {
        advance(gb, 6, GB_KEY_DOWN_MASK);
        advance(gb, 16, 0);
    }
    /* Recreate sprites left by gameplay before choosing the school arrival.
       Objects with visible Y positions shorten HBlank even with OBJ disabled. */
    uint8_t *oam = GB_get_direct_access(gb, GB_DIRECT_ACCESS_OAM, NULL, NULL);
    for (unsigned i = 0; i < 40; ++i) {
        oam[4*i] = 32 + 32 * (i / 10);
        oam[4*i+1] = 8 + 12 * (i % 10);
    }
    GB_set_write_memory_callback(gb, check_write);
    advance(gb, 7, GB_KEY_A_MASK);
    bool entered = false, ended = false, was_holding = false;
    unsigned captions = 0;
    for (unsigned frame = 0; frame < 900; ++frame) {
        bool waiting = GB_safe_read_memory(gb, holding) != 0;
        if (GB_safe_read_memory(gb, active_address) == 7) {
            entered = true;
            if (waiting && !was_holding) ++captions;
            was_holding = waiting;
        } else if (entered) {
            ended = true;
            break;
        }
        advance(gb, 1, waiting && frame % 20 == 5 ? GB_KEY_A_MASK : 0);
    }
    GB_dealloc(gb);
    printf("School arrival: %u captions, %u palette writes, %u during LCD drawing.\n",
           captions, palette_writes, blocked_writes);
    return ended && captions == 2 && palette_writes && !blocked_writes ? 0 : 1;
}
