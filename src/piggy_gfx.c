#pragma bank 135
#include "piggy.h"
#include "mind.h"
#include "tape.h"
#include <string.h>

extern const uint8_t pig_obj_tiles[], pig_obj_base, pig_obj_count, pig_stand_count;
extern const uint16_t pig_obj_colors[], pig_cameo_inks[];
extern const uint8_t pig_cameo_tiles[],pig_cameo_count;
extern const uint8_t *const pig_cameos[];
extern const uint8_t *const pig_parts[];
extern const uint8_t pig_release_tiles[],pig_release_attrs[];
extern const uint8_t pig_waffle_tiles[];
extern const uint16_t pig_waffle_inks[];
static const PigScene *scene;
static uint8_t left_column, object_slot, last_variant, last_health, last_boss_hp, variant_count, room_covered;
static uint8_t usage[134]; /* Scanlines -7..126 (partially clipped 8px OBJs). */
static uint8_t column_buffer[36];
/* Three narrow segments per tile, one tile for each vine holding Max. */
static const uint8_t binding_meter[]={
    0,0, 0,0, 0x54,0, 0x54,0, 0x54,0, 0x54,0, 0,0, 0,0,
    0,0, 0,0, 0xd4,0xc0, 0xd4,0xc0, 0xd4,0xc0, 0xd4,0xc0, 0,0, 0,0,
    0,0, 0,0, 0xd8,0xd8, 0xd8,0xd8, 0xd8,0xd8, 0xd8,0xd8, 0,0, 0,0,
    0,0, 0,0, 0xdb,0xdb, 0xdb,0xdb, 0xdb,0xdb, 0xdb,0xdb, 0,0, 0,0
};
static const uint8_t empty_heart[]={
    0x66,0x00,0x99,0x00,0x81,0x00,0x81,0x00,0x42,0x00,0x24,0x00,0x18,0x00,0x00,0x00
};
static const uint8_t partial_hearts[]={
    0x66,0x60,0xf9,0xe0,0xe1,0xe0,0xe1,0xe0,0x62,0x60,0x24,0x20,0x18,0,0,0,
    0x66,0x64,0xfd,0xfc,0xfd,0xfc,0xfd,0xfc,0x7e,0x7c,0x3c,0x3c,0x18,0x18,0,0
};
static const uint8_t full_heart[]={
    0x66,0x66,0xff,0xff,0xff,0xff,0xff,0xff,0x7e,0x7e,0x3c,0x3c,0x18,0x18,0x00,0x00
};

static void read_bank(uint8_t bank, void *out, const uint8_t *from, uint16_t total) NONBANKED {
    uint8_t old=CURRENT_BANK;
    SWITCH_ROM(bank);memcpy(out,from,total);SWITCH_ROM(old);
}

static void load_colors_and_tiles(const PigScene *s) NONBANKED {
    uint8_t old=CURRENT_BANK;
    const uint8_t *tiles=s->tiles;
    uint16_t count=s->tile_count;
    SWITCH_ROM(s->room);
    VBK_REG=0;
    tape_copy_tile_block(0x9000,tiles,count<128?count:128);
    if(count>128){
        count-=128; VBK_REG=1;
        tape_copy_tile_block(0x9000,tiles+2048,count<128?count:128);
        if(count>128)tape_copy_tile_block(0x8800,tiles+4096,count-128);
        VBK_REG=0;
    }
    SWITCH_ROM(old);
}

static void reveal_colors(uint8_t bank,const uint16_t *colors) NONBANKED {
    uint8_t old=CURRENT_BANK;
    SWITCH_ROM(bank);
    set_bkg_palette(0,8,colors);
    SWITCH_ROM(old);
}

static void queue(uint8_t x, uint8_t y, uint8_t id, uint8_t attr) {
    MapWrite *w=mind_map_writes+mind_map_count++;
    uint16_t addr=0x9800u+((uint16_t)y<<5)+(x&31);
    w->lo=(uint8_t)addr; w->hi=addr>>8; w->tile=id; w->attr=attr;
}

static void column(uint8_t x, uint8_t immediate) {
    if((uint16_t)x*8>=scene->width)return;
    read_bank(scene->room,column_buffer,scene->columns+36u*x,36);
    uint8_t tile[18],attr[18];
    for(uint8_t y=0;y<18;++y){
        tile[y]=column_buffer[y*2];attr[y]=column_buffer[y*2+1];
        if(!immediate)queue(x,y,tile[y],attr[y]);
    }
    if(immediate){
        VBK_REG=0;set_bkg_tiles(x&31,0,1,18,tile);
        VBK_REG=1;set_bkg_tiles(x&31,0,1,18,attr);VBK_REG=0;
    }
}

static void recap_map(uint8_t bank) NONBANKED {
    uint8_t old=CURRENT_BANK;
    SWITCH_ROM(bank);
    VBK_REG=0;set_bkg_tiles(0,0,20,15,pig_release_tiles);
    VBK_REG=1;set_bkg_tiles(0,0,20,15,pig_release_attrs);VBK_REG=0;
    SWITCH_ROM(old);
}

void pig_load(void) BANKED {
    /* Carry the school's already-dark palette through doors. */
    tape_dim_display();
    SPRITES_8x8;
    mind_map_count=0; mind_mask=0;
    scene=pig_scenes+pig_room;
    load_colors_and_tiles(scene);
    set_sprite_palette(0,8,pig_room==FIRST_RUN?pal:pig_obj_colors);
    VBK_REG=0;
    if(pig_room!=FIRST_RUN)set_sprite_data(pig_obj_base,pig_health==RECAP_NO_HEARTS?pig_stand_count:pig_obj_count,pig_obj_tiles);
    if(pig_room<=DIRECT){
        set_sprite_palette(VECNA_INK,1,pig_waffle_inks);
        VBK_REG=1;set_sprite_data(0,4,pig_waffle_tiles);VBK_REG=0;
    }
    if(pig_room==BALLROOM){
        set_sprite_palette(DEMO_INK,2,pig_cameo_inks);
        set_sprite_palette(MAX_INK,1,pig_cameo_inks+8);
        /* OBJ-only lower half of VRAM bank 1; BG uses signed tile addressing. */
        VBK_REG=1;set_sprite_data(0,pig_cameo_count,pig_cameo_tiles);VBK_REG=0;
    }
    left_column=pig_camera>>3;
    last_variant=0;last_health=last_boss_hp=255;
    if(pig_health==RECAP_NO_HEARTS){
        recap_map(scene->room);last_variant=2;
    }else for(uint8_t i=0;i<22;++i)column(left_column+i,1);
    if(scene->variants && pig_health!=RECAP_NO_HEARTS){
        read_bank(scene->room,&variant_count,scene->variants,1);
        last_variant=255;
    }
    font_load();
    if(pig_health!=RECAP_NO_HEARTS){
        VBK_REG=1;
        if(pig_room==BALLROOM)set_bkg_data(198,4,binding_meter);
        set_bkg_data(202,2,partial_hearts);
        set_bkg_data(205,1,empty_heart);
        set_bkg_data(206,1,full_heart);
        VBK_REG=0;
    }
    move_win(7,120);SCX_REG=pig_camera;
    room_covered=1;
    SHOW_BKG;DISPLAY_ON;
}

/* Publish the palette only after the new room’s first matching OAM upload.
   No gray placeholder or old first-frame sprite survives under the dark. */
static void reveal_room(void) {
    if (!room_covered) return;
    reveal_colors(scene->room,scene->colors);
    SHOW_WIN;SHOW_SPRITES;
    room_covered=0;
}

static void ballroom_tiles(void) {
    uint8_t variant=pig_door_open?2:pig_boss_phase>=2?1:0;
    if(last_variant==variant)return;
    last_variant=variant;
    /* The camera never scrolls here. Reuse the small column buffer on phase
       changes, instead of retaining the whole variant table in WRAM. */
    uint8_t off=2+variant*2;
    const uint8_t *source=scene->variants+1;
    for(uint8_t i=0;i<variant_count;){
        uint8_t count=variant_count-i;
        if(count>4)count=4;
        read_bank(scene->room,column_buffer,source,count*8);
        const uint8_t *p=column_buffer;
        for(uint8_t j=0;j<count;++j,p+=8)queue(p[0],p[1],p[off],p[off+1]);
        source+=count*8;i+=count;
    }
}

static void window_text(void) {
    if(pig_dirty&1)line(0,pig_lines[0]);
    if(pig_dirty&2)line(1,pig_lines[1]);
    if(pig_dirty&4)line(2,pig_lines[2]);
    if(pig_room!=FIRST_RUN && pig_health!=RECAP_NO_HEARTS && ((pig_dirty&1) || last_health!=pig_health)){
        uint8_t hearts[3];
        static const uint8_t stages[]={205,202,203,206};
        uint8_t remaining=pig_health;
        for(uint8_t i=0;i<3;++i){
            uint8_t fill=remaining>3?3:remaining;
            hearts[i]=stages[fill];remaining-=fill;
        }
        VBK_REG=0;set_win_tiles(17,0,3,1,hearts);
        last_health=pig_health;
    }
    if(pig_room==BALLROOM && !pig_outro && pig_health && pig_lines[2][0]=='V' &&
       ((pig_dirty&4) || last_boss_hp!=pig_boss_hp)){
        uint8_t bars[3],remain=pig_boss_hp;
        for(uint8_t i=0;i<3;++i){
            uint8_t count=remain>3?3:remain;
            bars[i]=198+count;remain-=count;
        }
        VBK_REG=0;set_win_tiles(6,2,3,1,bars);last_boss_hp=pig_boss_hp;
    }
    pig_dirty=0;
}

/* Counters start at $76; a tenth part sets bit 7. OR eight bytes:
   one saturated line rejects this candidate without modifying any counters.
   Clock-sensitive inner loop; CGB SDCC ABI: the single byte arrives/returns in A. */
static uint8_t reserve_lines(uint8_t row) NAKED {
    row;
    __asm
        ld l,a
        ld h,#0
        ld de,#_usage
        add hl,de
        ld a,(hl+)
        or (hl)
        inc hl
        or (hl)
        inc hl
        or (hl)
        inc hl
        or (hl)
        inc hl
        or (hl)
        inc hl
        or (hl)
        inc hl
        or (hl)
        rlca
        jr c, nospace$
        inc (hl)
        dec hl
        inc (hl)
        dec hl
        inc (hl)
        dec hl
        inc (hl)
        dec hl
        inc (hl)
        dec hl
        inc (hl)
        dec hl
        inc (hl)
        dec hl
        inc (hl)
        ld a,#1
        ret
    nospace$:
        xor a
        ret
    __endasm;
}

static void object(int16_t x, int16_t y, uint8_t tile, uint8_t prop) {
    /* Bias the clipped top/left into unsigned range for short SM83 compares. */
    if((uint16_t)(x+7)>=167 || (uint16_t)(y+7)>=127 || object_slot>=40)return;
    /* Partial OBJs are counted across their full 8 lines: an intersection on
       padded scanlines is necessarily also present at edge row 0 or 119. */
    if(!reserve_lines((uint8_t)(y+7)))return;
    OAM_item_t *part=&shadow_OAM[object_slot++];
    part->x=x+8;part->y=y+16;part->tile=tile;part->prop=prop;
}

static void art(uint8_t pose, int16_t world, uint8_t bottom, uint8_t prop, uint8_t small) {
    const uint8_t *p=pig_parts[pose];
    uint8_t n=*p++;
    uint8_t width=small==2?16:small?8:24;
    uint8_t height=small==2?16:small?8:32;
    int16_t x=world-(int16_t)pig_camera-(width>>1);
    int16_t y=bottom-height;
    if(x<=-24 || x>=160)return;
    for(uint8_t i=0;i<n;++i,p+=3) {
        uint8_t dx=p[0]&31;
        if(prop&S_FLIPX)dx=width-8-dx;
        uint8_t ink=prop;
        if(pose<=ELEVEN_HURT){
            uint8_t palette=(prop&7)==ITEM_INK?HAZARD_INK:(p[0]&64)?PSYCHIC_INK:(p[0]&32)?ITEM_INK:ELEVEN_INK;
            ink=(prop&S_FLIPX)|palette;
        }
        object(x+dx,y+p[1],p[2],ink);
    }
}

static void cameo(uint8_t pose,uint8_t world,uint8_t feet) {
    const uint8_t *part=pig_cameos[pose];
    uint8_t n=*part++;
    for(uint8_t i=0;i<n;++i,part+=4)
        object((int16_t)world+part[0]-32, (int16_t)feet+part[1]-40, part[2],part[3]);
}

static void actors(void) {
    uint8_t face=pig_left?S_FLIPX:0;
    uint8_t blink=pig_invincible>12 && (pig_invincible&4);
    art(pig_pose,pig_x,pig_y,(blink?ITEM_INK:ELEVEN_INK)|face,0);
    /* The player is always first; keep the suspended face intact before
       the remaining arena budget goes to projectiles and hit sparks. */
    if(pig_room==BALLROOM)cameo(0,124,88);
    if(pig_pulse_live)
        art(SWISH,pig_pulse_x,pig_pulse_y+8,PSYCHIC_INK|(pig_pulse_left?S_FLIPX:0),2);
    if(pig_fx_ticks && pig_fx!=SWISH) {
        int16_t x=pig_x+(pig_left?-13:13);
        art(pig_fx,x,pig_y-12,pig_fx==CRACK?HAZARD_INK:PSYCHIC_INK,1);
    }
    for(uint8_t i=0;i<ENEMY_LIMIT;++i) {
        const PigEnemy *a=pig_enemies+i;
        if(!a->hp && !a->timer)continue;
        if(a->action==DORMANT){art(DOOR_EYES,a->x+5,103,DEMO_INK,1);continue;}
        if(a->action==EMERGE && a->timer>=7){
            /* The muzzle appears first inside the dark doorway. */
            const uint8_t *part=pig_parts[SMALL_STEP];
            uint8_t count=*part++;
            for(uint8_t j=0;j<count;++j,part+=3){
                if(part[0]==16)object(a->x-pig_camera+4,a->y-32+part[1],part[2],DEMO_INK);
            }
            continue;
        }
        uint8_t pose,ink=a->kind==GUARD?GUARD_INK:DEMO_INK;
        if(!a->hp){
            art(a->kind==GUARD?GUARD_REST:SMALL_REST,a->x,a->y,ink|(a->left?S_FLIPX:0),0);
            if(a->timer>8)art(CRACK,a->x,a->y-12,PSYCHIC_INK,1);
            continue;
        }
        pose=a->action==WINDUP || a->action==CLING?2:a->action==ATTACK?3:
             (a->action==RECOVER || a->action==STAGGER)?4:(pig_beat>>3)&1;
        pose+=a->kind==GUARD?GUARD_STAND:SMALL_STAND;
        uint8_t flip=a->left?S_FLIPX:0;
        art(pose,a->x,a->action==CLING?108:a->y,(a->flash && (a->flash&2)?HAZARD_INK:ink)|flip,0);
        if(a->action==WINDUP)
            art(CLAW,a->x,a->y-(a->kind==GUARD?30:21),HAZARD_INK,1);
        if(a->flash>7)art(CRACK,a->x,a->y-15,PSYCHIC_INK,1);
        else if(a->action==RECOVER)art(STAR,a->x,a->y-26,PSYCHIC_INK,1);
    }
    if(pig_waffle_x){
        int16_t x=(int16_t)pig_waffle_x-pig_camera-8;
        for(uint8_t i=0;i<4;++i)
            object(x+8*(i&1),pig_waffle_y-8+4*(i&2),i,VECNA_INK|S_BANK);
    }
    if(pig_barrier){
        art(PUSHBAR,pig_barrier_x-9,114,ITEM_INK,2);
        art(PUSHBAR,pig_barrier_x+7,114,ITEM_INK,2);
    }
}

static void ballroom_cast(void) {
    uint8_t vecna=VECNA_STAND;
    switch(pig_boss_action){
    case SWEEP_TELL:vecna=VECNA_LOW;break;
    case SWEEP:vecna=VECNA_CAST;break;
    case FALL_TELL:case CEILING_FALL:vecna=VECNA_HIGH;break;
    case BOSS_OPEN:vecna=VECNA_KNEEL;break;
    case BOSS_REEL:case BOSS_DOWN:vecna=VECNA_HURT;break;
    }
    if(!pig_door_open)art(pig_phase_time>4?VECNA_HURT:vecna,pig_phase_time>4?114:112,118,VECNA_INK,0);
    if(pig_outro) {
        uint8_t t=RELEASE_END-pig_boss_ticks;
        uint8_t feet=t<RELEASE_LAND?88+t:120;
        uint8_t run=t>=RELEASE_RUN?t-(RELEASE_RUN-1):0;
        if(run<58)cameo(run?2+((run>>2)&1):1,124+run,feet);
        if(t<15 && pig_health!=RECAP_NO_HEARTS){
            art(VECNA_HURT,112+2*t,118,VECNA_INK,0);
            if(t<8)art(CRACK,110+t,98,PSYCHIC_INK,1);
        }
        return;
    }
    if(pig_boss_phase<1)art(BINDING,117,68,HAZARD_INK,1);
    if(pig_boss_phase<2)art(BINDING,131,77,HAZARD_INK|S_FLIPX,1);
    if(pig_boss_phase<3 || (pig_boss_phase==3 && (pig_beat&8)))art(BINDING,123,88,HAZARD_INK,1);
    if(pig_phase_time && pig_phase_time<=4 && pig_boss_action!=BOSS_OPEN)
        art(GLINT,103,101,PSYCHIC_INK,1);
    if(pig_phase_time>4) {
        art(CRACK,123,76,PSYCHIC_INK,1);
        art(GLINT,136,67,HAZARD_INK,1);
    }
    if(pig_boss_action==SWEEP_TELL){
        art(CLAW,104,117,HAZARD_INK,1);
        if(pig_boss_ticks<20)art(CLAW,99,118,HAZARD_INK,1);
    }else if(pig_boss_action==SWEEP){
        art(SPIKES,pig_sweep_x,120,HAZARD_INK,1);
        art(SPIKES,pig_sweep_x+6,120,HAZARD_INK|S_FLIPX,1);
    }else if(pig_boss_action==FALL_TELL || pig_boss_action==CEILING_FALL){
        art(CLAW,pig_drop_target-7,119,HAZARD_INK,1);
        art(CLAW,pig_drop_target+7,119,HAZARD_INK|S_FLIPX,1);
        if(pig_boss_action==FALL_TELL){
            art(CRACK,pig_drop_x,13,HAZARD_INK,1);
            art(GLINT,pig_drop_x+2,24+(pig_beat&15),HAZARD_INK,1);
        }
        art(DEBRIS,pig_drop_x,pig_drop_y+(pig_boss_action==FALL_TELL && (pig_beat&4)?1:0),HAZARD_INK,2);
    }else if(pig_boss_action==BOSS_OPEN){
        art(STAR,110,86,PSYCHIC_INK,1);
    }
}

void pig_draw(void) BANKED {
    DISABLE_OAM_DMA;
    window_text();
    uint8_t next=pig_camera>>3;
    if(left_column<next){++left_column;column(left_column+21,0);}
    if(left_column>next){--left_column;column(left_column,0);}
    if(pig_room==BALLROOM)ballroom_tiles();
    if(!room_covered)SHOW_SPRITES;
    if(pig_room==FIRST_RUN) {
        mind_face=pig_left;
        uint8_t pose=pig_pose==ELEVEN_JUMP?21:pig_pose==ELEVEN_STEP?14:pig_pose==ELEVEN_STRIDE?18:1;
        draw_max(pose,pig_x-pig_camera,pig_y,(uint8_t)pig_camera);
        reveal_room();
        return;
    }
    memset(usage,118,sizeof(usage));object_slot=0;
    if(pig_outro)art(ELEVEN_STAND,pig_x,120,ELEVEN_INK,0);
    else if(!pig_intro)actors();
    else {
        art(ELEVEN_FOCUS,24,120,ELEVEN_INK,0);
        if(pig_beat&4)art(AURA,36,110,PSYCHIC_INK,1);
    }
    if(pig_room==BALLROOM)ballroom_cast();
    for(uint8_t i=object_slot;i<40;++i)shadow_OAM[i].y=0;
    commit_actor_frame((uint8_t)pig_camera);
    reveal_room();
}
