#pragma bank 135
#include "piggy.h"
#include "mind.h"
#include "tape.h"
#include "pig_hud_ids.h"
#include <string.h>

extern const uint8_t pig_hall_tiles[],pig_hall_count,pig_boss_tiles[],pig_boss_count;
extern const uint8_t pig_obj_tiles[], pig_obj_base, pig_obj_count, pig_stand_count;
extern const uint16_t pig_obj_colors[], pig_cameo_inks[], pig_wall_colors[];
extern const uint8_t pig_cameo_tiles[],pig_cameo_count;
extern const uint8_t *const pig_cameos[];
extern const uint8_t *const pig_parts[];
extern const uint8_t pig_release_tiles[],pig_release_attrs[];
extern const uint8_t pig_waffle_tiles[];
extern const uint16_t pig_waffle_inks[];
extern const uint8_t pig_arena_tiles[],pig_arena_count,pig_recoil_tiles[],pig_recoil_count;
extern const uint8_t *const pig_motion[];
extern const uint8_t pig_vine_cells[],pig_defeat_tiles[],pig_defeat_count;
enum { COIL, AIRBORNE, DRAW_FIST, EXTEND_FIST, WINDED, RUNNER, VINE_TIP,
       SHAFT, WHIP, DOG_AIR, DOG_LAND, GUARD_AIR, GUARD_LAND, WHIP_TIP, WHIP_BEND, SHAFT_BEND, FRACTURE };
static const PigScene *scene;
static uint8_t vine_axis, vine_first, vine_end, vine_variant, vine_accent[20];
/* The lower wall's original two inks, followed by two glowing bark inks. */
static const uint16_t active_vine_inks[]={RGB(4,5,8),RGB(9,10,13),RGB(22,8,12),RGB(31,18,17)};
static const uint16_t punch_inks[]={RGB(4,5,8),RGB(9,10,13),RGB(22,9,10),RGB(31,21,16)};
static uint8_t left_column, object_slot, last_variant, last_health, last_boss_hp, variant_count, room_covered;
static uint8_t usage[134]; /* Scanlines -7..126 (partially clipped 8px OBJs). */
static uint8_t column_buffer[36];

static void read_bank(uint8_t bank, void *out, const uint8_t *from, uint16_t total) NONBANKED {
    uint8_t old=CURRENT_BANK;
    SWITCH_ROM(bank);memcpy(out,from,total);SWITCH_ROM(old);
}

/* The banners finish at line 47. Their three palettes can carry Max's
   exact colors below them. The first painted row of her pose is line 56. */
static uint16_t banner_inks[12],wall_inks[12];
static uint8_t wall_active,old_stat,old_lyc,old_lcd_ie;

static void wall_colors(void) NONBANKED {
    uint8_t index=BCPS_REG;
    set_bkg_palette(4,3,wall_inks);
    BCPS_REG=index;
}

static void banner_colors(void) NONBANKED {
    uint8_t index=BCPS_REG;
    set_bkg_palette(4,3,banner_inks);
    BCPS_REG=index;
}

static void start_wall(void) {
    read_bank(scene->room,banner_inks,(const uint8_t *)(scene->colors+16),sizeof(banner_inks));
    memcpy(wall_inks,pig_wall_colors,sizeof(wall_inks));
    __critical {
        old_stat=STAT_REG;old_lyc=LYC_REG;old_lcd_ie=IE_REG&LCD_IFLAG;
        LYC_REG=48;STAT_REG=STATF_LYC;IF_REG&=~LCD_IFLAG;
        add_VBL(banner_colors);add_LCD(wall_colors);IE_REG|=LCD_IFLAG;
        wall_active=1;
    }
}

void pig_end_wall(void) BANKED {
    if(!wall_active)return;
    /* Retire the split only after the last complete gym field. Restoring
       the upper banner inks here used to paint Max pink for one refresh. */
    tape_dim_display();
    __critical {
        remove_LCD(wall_colors);remove_VBL(banner_colors);
        STAT_REG=old_stat;LYC_REG=old_lyc;
        IE_REG=(IE_REG&~LCD_IFLAG)|old_lcd_ie;wall_active=0;
    }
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
    set_bkg_palette(0,intro_active?7:8,colors);
    SWITCH_ROM(old);
    if(intro_active)set_bkg_palette(7,1,tape_font_colors);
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
    VBK_REG=1;fill_bkg_rect(0,15,20,3,8);VBK_REG=0;fill_bkg_rect(0,15,20,3,208);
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
    if(pig_room!=FIRST_RUN)set_sprite_data(pig_obj_base,pig_health==RECAP_NO_HUD?pig_stand_count:pig_obj_count,pig_obj_tiles);
    if(pig_health!=RECAP_NO_HUD && pig_room!=FIRST_RUN){
        uint8_t gym=pig_room==BALLROOM;
        set_sprite_data(pig_obj_base+pig_obj_count,gym?pig_boss_count:pig_hall_count,gym?pig_boss_tiles:pig_hall_tiles);
    }
    if(pig_room<=DIRECT){
        set_sprite_palette(VECNA_INK,1,pig_waffle_inks);
        VBK_REG=1;set_sprite_data(0,4,pig_waffle_tiles);
        set_sprite_data(4,pig_recoil_count,pig_recoil_tiles);VBK_REG=0;
    }
    if(pig_room==BALLROOM){
        set_sprite_palette(DEMO_INK,2,pig_cameo_inks);
        set_sprite_palette(MAX_INK,1,pig_cameo_inks+8);
        /* OBJ-only lower half of VRAM bank 1; BG uses signed tile addressing. */
        VBK_REG=1;set_sprite_data(0,pig_cameo_count,pig_cameo_tiles);
        set_sprite_data(pig_cameo_count,pig_arena_count,pig_arena_tiles);VBK_REG=0;
        vine_axis=255;vine_first=vine_end=0;vine_variant=255;
    }
    left_column=pig_camera>>3;
    last_variant=0;last_health=last_boss_hp=255;
    if(pig_health==RECAP_NO_HUD){
        recap_map(scene->room);last_variant=2;
    }else for(uint8_t i=0;i<22;++i)column(left_column+i,1);
    if(scene->variants && pig_health!=RECAP_NO_HUD){
        read_bank(scene->room,&variant_count,scene->variants,1);
    }
    field_dismiss();
    move_win(7,128);
    font_load();
    if(pig_health!=RECAP_NO_HUD && pig_room!=FIRST_RUN)pig_hud_load();
    /* tape_dim_display hides the window on every load. Even two consecutive
       rooms with no text need a fresh window map, position and LCD enable. */
    pig_dirty=1;
    SCX_REG=pig_camera;
    room_covered=1;
    SHOW_BKG;DISPLAY_ON;
}

/* Publish the palette only after the new room’s first matching OAM upload.
   No gray placeholder or old first-frame sprite survives under the dark. */
static void reveal_room(void) {
    if (!room_covered) return;
    reveal_colors(scene->room,scene->colors);
    if(pig_room==BALLROOM && pig_health!=RECAP_NO_HUD && !pig_door_open){
        set_bkg_palette(1,1,active_vine_inks);
        start_wall();
    }
    SHOW_SPRITES;
    room_covered=0;
}

/* The title and controls share the tape gold until the window clears.
   Return palette 7 to the room before the first health display. */
uint8_t pig_intro(void) BANKED {
    uint16_t hud[4];
    intro_stage(3);
    pig_draw();
    if(!intro_wait())return 0;
    read_bank(scene->room,hud,(const uint8_t *)(scene->colors+28),sizeof(hud));
    set_bkg_palette(7,1,hud);
    /* The VBlank just restored the title footprint. The 40 HUD cells
       cannot share that batch. They are still offscreen until line 128. */
    pig_hud_draw(last_health,last_boss_hp);
    move_win(7,128);
    SHOW_WIN;
    return 1;
}

static void ballroom_tiles(void) {
    uint8_t variant=pig_door_open?2:pig_boss_phase>=2?1:0;
    if(last_variant==variant)return;
    if(variant==2 && last_variant!=2){
        uint16_t original[4];
        read_bank(scene->room,original,(const uint8_t *)(scene->colors+4),8);
        set_bkg_palette(1,1,original);
    }
    last_variant=variant;
    /* Map 0 came in with the columns. Phases only advance until the
       next load, and in this static room no scroll writes precede ours. */
    uint8_t bytes=variant_count*sizeof(MapWrite);
    read_bank(scene->room,mind_map_writes,scene->variants+1+(variant==2?bytes:0),bytes);
    mind_map_count=variant_count;
}

/* Six vertical runs of 15 cells, then the 20-cell chest-height whip.
   Each record preserves the actual room tile and palette on either side of
   the change. Only newly uncovered or newly occupied cells reach VBlank. */
static void vine_cell(uint8_t axis,uint8_t position,uint8_t active) {
    uint8_t horizontal=axis==6;
    uint8_t col=horizontal?position:2+axis*3;
    uint8_t row=horizontal?11:position;
    uint8_t index=horizontal?90+position:axis*15+position;
    /* Remember the vertical lane as it grows. All fourteen cells can
       retract together without fourteen more ROM switches on that field. */
    static uint8_t beneath[15][2];
    if(!horizontal && !active){
        queue(col,row,beneath[position][0],beneath[position][1]);
        return;
    }
    uint8_t cell[4];
    const uint8_t *p=pig_vine_cells+520u*last_variant+4u*index;
    read_bank(scene->room,cell,p,4);
    if(!horizontal){
        beneath[position][0]=cell[0];
        beneath[position][1]=cell[1];
    }
    uint8_t pair=active?2:0;
    vine_accent[position]=active && (cell[3]&16);
    queue(col,row,cell[pair],cell[pair+1]&~16);
    if(horizontal){
        read_bank(scene->room,cell,p+80+pair,2);
        queue(col,row+1,cell[0],cell[1]&~16);
    }
}

static void vine_tiles(void) {
    uint8_t axis=255,first=0,end=0;
    if(!pig_outro && (pig_boss_action==FALL_TELL || pig_boss_action==CEILING_FALL)){
        axis=(pig_drop_x-20)/24;
        end=(pig_drop_y-4)>>3;
    }else if(!pig_outro && pig_boss_action==WALL_PUNCH){
        axis=6;
        if(pig_boss_left){
            first=(pig_vine_tip+7)>>3;end=(PUNCH_ROOT+7)>>3;
        }else{
            first=PUNCH_ROOT>>3;end=(pig_vine_tip+1)>>3;
        }
    }
    if(axis==vine_axis && first==vine_first && end==vine_end && vine_variant==last_variant)return;
    if(axis!=vine_axis && (axis==6 || vine_axis==6) && !pig_door_open)
        set_bkg_palette(1,1,axis==6?punch_inks:active_vine_inks);
    for(uint8_t i=vine_first;i<vine_end;++i)
        if(axis!=vine_axis || i<first || i>=end)vine_cell(vine_axis,i,0);
    for(uint8_t i=first;i<end;++i)
        if(axis!=vine_axis || i<vine_first || i>=vine_end || vine_variant!=last_variant)vine_cell(axis,i,1);
    vine_axis=axis;vine_first=first;vine_end=end;vine_variant=last_variant;
}

/* The final hit freezes simulation. Let its flash finish on display
   time so neither Eleven nor the contact burst stays red on Retry. */
static uint8_t last_hit;
static void window_text(void) {
    if(!pig_dirty && last_health==pig_health && last_boss_hp==pig_boss_hp)return;
    if(pig_dirty)last_hit=pig_strip==STRIP_RETRY_ELEVEN?6:0;
    if(pig_room!=FIRST_RUN && pig_health!=RECAP_NO_HUD && !pig_door_open)
        pig_hud_draw(last_health,last_boss_hp);
    else HIDE_WIN;
    last_health=pig_health;
    last_boss_hp=pig_boss_hp;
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

static void motion(uint8_t pose,int16_t world,uint8_t feet,uint8_t prop) {
    const uint8_t *p=pig_motion[pose];
    uint8_t n=*p++;
    int16_t x=world-(int16_t)pig_camera-16;
    int16_t y=(int16_t)feet-32;
    for(uint8_t i=0;i<n;++i,p+=3){
        uint8_t dx=p[0]&31;
        uint8_t ink=(p[0]&128)?prop|S_BANK:prop;
        object(x+((prop&S_FLIPX)?24-dx:dx),y+p[1],p[2],ink);
    }
}

static void cameo(uint8_t pose,uint8_t world,uint8_t feet) {
    const uint8_t *part=pig_cameos[pose];
    uint8_t n=*part++;
    for(uint8_t i=0;i<n;++i,part+=4)
        object((int16_t)world+part[0]-32, (int16_t)feet+part[1]-40, part[2],part[3]);
}

static void ballroom_cast(void);

static void fragments(void) {
    uint8_t t=10-pig_guard_contact;
    int16_t contact=pig_pulse_x-(int16_t)pig_camera-4+(pig_pulse_left?2*t:-2*t);
    uint8_t piece=t<5?DEFLECT:SPARKS;
    uint8_t side=PSYCHIC_INK|(pig_pulse_left?S_FLIPX:0);
    object(contact,pig_pulse_y-8-t,piece,side);
    object(contact,pig_pulse_y+t,piece,side|S_FLIPY);
}

static void actors(void) {
    uint8_t face=pig_left?S_FLIPX:0;
    uint8_t settled=pig_strip==STRIP_PAUSE_3 || (!pig_health && !last_hit);
    if(last_hit)--last_hit;
    uint8_t blink=!settled && pig_invincible>12 && (pig_invincible&8);
    art(pig_pose,pig_x,pig_y,(blink?ITEM_INK:ELEVEN_INK)|face,0);
    /* Reserve complete silhouettes before optional sparks and accents.
       Max's four highlights sit on top of her stationary wall portrait. */
    if(pig_room==BALLROOM){
        cameo(0,124,88);
        ballroom_cast();
        if(pig_guard_contact)fragments();
    }
    if(pig_pulse_live && (pig_health || !settled))
        art(SWISH,pig_pulse_x,pig_pulse_y+8,PSYCHIC_INK|(pig_pulse_left?S_FLIPX:0),2);
    if(pig_fx_ticks && !settled && pig_fx!=SWISH) {
        int16_t x=pig_x+(pig_left?-13:13);
        art(pig_fx,x,pig_y-12,pig_fx==CRACK?HAZARD_INK:PSYCHIC_INK,1);
    }
    if(pig_room==BALLROOM){
        if(!pig_outro){
            /* The BG holds the entire vine even on a saturated scanline. Bring its
               rose pigment across decorations whose original palette has no red. */
            for(uint8_t i=vine_first;i<vine_end && object_slot<40;++i){
                if(!vine_accent[i])continue;
                if(vine_axis==6)motion((i&1)?WHIP_BEND:WHIP,8*i+4,99,VECNA_INK);
                else motion((i&1)?SHAFT_BEND:SHAFT,pig_drop_x,(i+1)*8,HAZARD_INK);
            }
        }
        return;
    }
    for(uint8_t i=0;i<ENEMY_LIMIT;++i) {
        const PigEnemy *a=pig_enemies+i;
        if(!a->hp && !a->timer)continue;
        uint8_t flip=a->left?S_FLIPX:0;
        if(a->action==DORMANT){art(DOOR_EYES,a->x+(a->left?-5:5),103,DEMO_INK|flip,1);continue;}
        if(a->action==EMERGE && a->timer>=7){
            /* The muzzle appears first inside the dark doorway. */
            const uint8_t *part=pig_parts[SMALL_STEP];
            uint8_t count=*part++;
            for(uint8_t j=0;j<count;++j,part+=3){
                if(part[0]==16)object(a->x-pig_camera+(a->left?-12:4),
                                      a->y-32+part[1],part[2],DEMO_INK|flip);
            }
            continue;
        }
        uint8_t pose,ink=a->kind==GUARD?GUARD_INK:DEMO_INK;
        if(a->action==STAGGER){
            pose=a->kind==GUARD?GUARD_AIR:DOG_AIR;
            if(a->timer<=5)++pose;
            motion(pose,a->x,a->y,ink|flip);
            continue;
        }
        pose=a->action==WINDUP ||
             (a->action==PERCH && a->timer) ||
             (a->kind==GUARD && a->flash && a->action!=ATTACK)?2:(a->action==ATTACK || a->action==DIVE)?3:
             a->action==RECOVER?4:(pig_beat>>3)&1;
        pose+=a->kind==GUARD?GUARD_STAND:SMALL_STAND;
        art(pose,a->x,a->y,ink|flip,0);
        if(a->action==RECOVER)art(STAR,a->x,a->y-26,PSYCHIC_INK,1);
    }
    if(pig_guard_contact)fragments();
    if(pig_waffle_x){
        int16_t x=(int16_t)pig_waffle_x-pig_camera-8;
        for(uint8_t i=0;i<4;++i)
            object(x+8*(i&1),pig_waffle_y-8+4*(i&2),i,VECNA_INK|S_BANK);
    }
}

/* The arc disappears while Vecna kneels. */
static void guard(int16_t x,uint8_t feet,uint8_t flip){
    uint8_t glint=pig_guard_contact>=8;
    uint8_t tile=glint?GUARD_STOP:GUARD_ARC;
    uint8_t prop=flip|(glint?PSYCHIC_INK:HAZARD_INK);
    int16_t edge=x+(flip?10:-18);
    object(edge,feet-24,tile,prop);
    object(edge,feet-16,tile,prop|S_FLIPY);
}

/* Mirror the hit burst on both axes, then spread its shards. */
static void quartered_fx(int16_t x,uint8_t y,uint8_t tile,uint8_t spread){
    object(x-8-spread,y-8-spread,tile,PSYCHIC_INK);
    object(x+spread,y-8-spread,tile,PSYCHIC_INK|S_FLIPX);
    object(x-8-spread,y+spread,tile,PSYCHIC_INK|S_FLIPY);
    object(x+spread,y+spread,tile,PSYCHIC_INK|S_FLIPX|S_FLIPY);
}

static void ballroom_cast(void) {
    uint8_t prop=VECNA_INK|(pig_boss_left?0:S_FLIPX);
    if(pig_outro && !pig_door_open){
        uint8_t t=DEFEAT_END-pig_boss_ticks;
        int8_t recoil=t<8?(t>>1):4;
        int16_t x=(int16_t)pig_boss_x+(pig_pulse_left?-recoil:recoil);
        /* Keep the split face in frame even after the retreat to the wall. */
        if(x>147)x=147;
        if(x<13)x=13;
        if(t==0){
            /* The last hit ends all attacks. Reuse their VRAM for the breakup. */
            VBK_REG=1;set_sprite_data(pig_cameo_count,pig_defeat_count,pig_defeat_tiles);VBK_REG=0;
        }
        if(t<DEFEAT_RECOIL){
            if(t<4)art(CRACK,x,pig_boss_y-13,PSYCHIC_INK,1);
            art(VECNA_HURT,x,pig_boss_y,prop,0);
        }else if(t<DEFEAT_END-DEFEAT_HOLD){
            motion(FRACTURE+(t-DEFEAT_RECOIL)/DEFEAT_CEL_TICKS,x,pig_boss_y,prop);
        }
        return;
    }
    if(pig_outro) {
        uint8_t t=RELEASE_END-pig_boss_ticks;
        uint8_t feet=t<RELEASE_LAND?88+t:120;
        uint8_t run=t>=RELEASE_RUN?t-(RELEASE_RUN-1):0;
        if(run<58)cameo(run?2+((run>>2)&1):1,124+run,feet);
        return;
    }
    int16_t x=pig_boss_x;
    uint8_t feet=pig_boss_y;
    uint8_t action=pig_boss_action;
    uint8_t pose=VECNA_STAND,extended=0;
    /* The fist lines up with the vine root at either wall. For the broad
       shoulders and the planted hand, leave two pixels for recoil. */
    if(action!=PUNCH_TELL && action!=WALL_PUNCH){
        if(x>146)x=146;
        if(x<14)x=14;
    }
    uint8_t hit=pig_phase_time;
    if((hit && pig_phase_time>4) || action==BOSS_REEL || action==BOSS_DOWN){
        /* A normal hit stays on the same knee. Reserve the standing
           recoil for a broken binding and the final disintegration. */
        pose=action==BOSS_OPEN?VECNA_KNEEL:VECNA_HURT;
        x+=pig_boss_left?2:-2;
    }else switch(action){
    case LEAP_TELL:
        extended=1;pose=COIL;feet-=pig_boss_ticks>18?2:0;break;
    case BOSS_LEAP:extended=1;pose=AIRBORNE;break;
    case PUNCH_TELL:extended=1;pose=pig_boss_ticks<=5?EXTEND_FIST:DRAW_FIST;break;
    case WALL_PUNCH:extended=1;pose=EXTEND_FIST;break;
    case SWEEP_TELL:pose=VECNA_LOW;break;
    case SWEEP:pose=VECNA_CAST;break;
    case FALL_TELL:case CEILING_FALL:pose=VECNA_HIGH;break;
    case BOSS_OPEN:extended=1;pose=WINDED;feet-=(pig_boss_ticks>>4)&1;break;
    }
    if(hit){
        uint8_t spread=pig_phase_time>=6?0:6-pig_phase_time;
        quartered_fx(x+(pig_boss_left?-5:5),feet-14,spread?SHARDS:BURST,spread);
    }
    if(extended)motion(pose,x,feet,prop);
    else art(pose,x,feet,prop,0);
    if(action==FALL_TELL || action==CEILING_FALL){
        motion(VINE_TIP,pig_drop_x,pig_drop_y,HAZARD_INK);
    }else if(action==WALL_PUNCH && pig_vine_tip!=PUNCH_ROOT){
        motion(WHIP_TIP,(int16_t)pig_vine_tip+(pig_boss_left?4:-3),99,prop);
    }else if(action==SWEEP){
        motion(RUNNER,pig_sweep_x,118-((pig_beat>>2)&1),HAZARD_INK|(prop&S_FLIPX));
    }
    if(action!=BOSS_OPEN && !hit)guard(x,feet,prop&S_FLIPX);
    if(action==SWEEP_TELL && pig_boss_ticks<20){
        int8_t offset=pig_boss_left?-8:8;
        motion(RUNNER,x+offset,120+(pig_boss_ticks>>3),HAZARD_INK|(prop&S_FLIPX));
    }
}

void pig_draw(void) BANKED {
    DISABLE_OAM_DMA;
    uint8_t next=pig_camera>>3;
    if(left_column<next){++left_column;column(left_column+21,0);}
    if(left_column>next){--left_column;column(left_column,0);}
    if(pig_room==BALLROOM){ballroom_tiles();vine_tiles();}
    /* ballroom_tiles starts a fresh map batch when a binding breaks. */
    /* The stationary entrance owns the window and uses the idle map
       queue for the covered title. Publish neither HUD nor WY until Play. */
    uint8_t layout=pig_dirty && !intro_active;
    if(!intro_active)window_text();
    if(!room_covered)SHOW_SPRITES;
    if(pig_room==FIRST_RUN) {
        mind_face=pig_left;
        uint8_t pose=pig_pose==ELEVEN_JUMP?21:pig_pose==ELEVEN_STEP?14:pig_pose==ELEVEN_STRIDE?18:1;
        draw_max(pose,pig_x-pig_camera,pig_y,(uint8_t)pig_camera);
        reveal_room();
        return;
    }
    memset(usage,118,sizeof(usage));object_slot=0;
    if(pig_outro && pig_door_open){
        art(pig_pose,pig_x,120,ELEVEN_INK|(pig_left?S_FLIPX:0),0);
        ballroom_cast();
    }else actors();
    for(uint8_t i=object_slot;i<40;++i)shadow_OAM[i].y=0;
    commit_actor_frame((uint8_t)pig_camera);
    /* Change height only once the matching window map has landed. */
    if(layout && pig_room!=FIRST_RUN && pig_health!=RECAP_NO_HUD && !pig_door_open){
        move_win(7,pig_strip==PIG_NO_STRIP?128:120);
        SHOW_WIN;
    }
    reveal_room();
}
