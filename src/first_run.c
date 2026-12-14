#pragma bank 111
#include "score.h"
#include "first_run.h"
#include "motion_video.h"
#include "campaign.h"
#include "mind.h"
#include "tape.h"
#include "storm_landscape.h"
#include "storm_tiles.h"
#include <string.h>

void piggy_release_recap(void) BANKED;
enum { OUTSIDE, SNOW_BALL, CHASING, RETRY, RUN_PAUSE, CLEAR, STORY, TAPE_LEAD };
enum { SOLID, CRUMBLE, THRESHOLD, LIFT, MOVER, WIDE };
enum { FALL=1, OVERTAKEN=2, NONE=255 };
typedef struct { uint16_t x,width; uint8_t y,kind,phase; } Rock;
#include "storm_courses.h"
#include "storm_mover.inc"
#define COUNT(a) (sizeof(a)/sizeof(*a))
typedef struct {
    const Rock *rocks;
    const uint16_t *faces;
    uint8_t count;
    uint8_t sectors[5], checkpoints[5];
} Course;
static const Course first={first_steps,first_faces,COUNT(first_steps),
    FIRST_SECTORS,FIRST_CHECKPOINTS};
static const Course last={last_steps,last_faces,COUNT(last_steps),
    LAST_SECTORS,LAST_CHECKPOINTS};
/* Lucas stands 31 pixels inside the ward. Leave one pose between
   anchors, both on a running arrival and on an owed tape ending. */
#define BESIDE_LUCAS (last_steps[COUNT(last_steps)-1].x+14u)
static const Course *course;
uint8_t finale;
volatile uint8_t run_state,run_fail,run_support,run_step;
volatile uint16_t run_x,run_gap,run_elapsed;
uint16_t view_x,left_col;
/* Velocities and the vertical foot coordinate use 1/32 pixels.
   World X uses a separate fraction so long runs stay in 16 bits. */
enum { RUN_FIRST=36, RUN_FINAL=41, TAKEOFF=84, CUT=24, GRAVITY=3,
       LEAVE=6, QUEUE=8, AHEAD=42, BACK=34 };
/* Age one is the contact field. Drop on the update after the last
   supported field, then allow the usual four-field departure grace. */
enum { FIRST_HOLD=21, FINAL_HOLD=17, SPENT=1+FIRST_HOLD+27 };
static uint8_t open_age,drop_age;
static int16_t foot_y;
static int8_t vx,vy;
static uint8_t fraction,pressed_age,air,stride,age,checkpoint,front,sector;
static uint8_t crack_time[COUNT(last_steps)];
uint8_t run_phase;
static uint8_t wide_phase;
static uint8_t clear_walk,cloud_clock,slab_fell;
static int16_t edge_col;
#include "pursuit_shape.inc"
#include "storm_mix.inc"
/* 32x18 tile and palette planes followed by the 21 mixed patterns.
   Total 1,488 bytes plus up to 31 bytes for DMA alignment. */
enum { CLOUD_ROWS=13, MAP_CELLS=32*18, SKY_CELLS=32*CLOUD_ROWS };
static uint8_t *tiles,*attrs,*mixed;
static uint8_t clear_tiles[SKY_CELLS],clear_attrs[SKY_CELLS];
uint8_t lip_inks[MIX_COUNT];
static uint8_t first_row,last_row,edge_ready,body_frame;
static uint16_t resident;

static void transfer(uint8_t bank,const uint8_t *from,uint16_t to,uint8_t count){
    StormTransfer *d=storm_dma+storm_count++;
    d->bank=bank;d->src_hi=(uint16_t)from>>8;d->src_lo=(uint8_t)(uint16_t)from;
    d->dst_hi=to>>8;d->dst_lo=(uint8_t)to;d->length=count-1;
}
static void storm_roll(void){
    uint8_t blocks=0;
    uint8_t frame=cloud_clock/10;
    if(first_row<=last_row){
        uint16_t start=(uint16_t)first_row<<5;
        blocks=(last_row-first_row+1)*2;
        transfer(0,tiles+start,0x9800+start,blocks);
        transfer(1,attrs+start,0x9800+start,blocks);
        first_row=18;last_row=0;
    }
    if(edge_ready){
        transfer(1,mixed,0x96e0,18);
        transfer(0,mixed+18*16,0x8f80,MIX_COUNT-18);
        edge_ready=0;
    }else if(blocks<=22 && frame!=body_frame){
        body_frame=frame;
        transfer(1,rolling+(uint16_t)body_frame*(BODY_CELLS*16u),0x8a10,BODY_CELLS);
    }
}
/* Lead is measured in sixteenths of a pixel. The storm stirs at
   the warning, looms for the first part of the response window, then
   reaches the actual silhouette. There is no timer-only kill. */
enum { FULL_LEAD=108, WARN_AT=88, CLOSE_AT=56 };
uint8_t run_warning;
static uint8_t warning_clock,warning_hold;
static int16_t cloud_position(void){
    uint8_t gap=run_gap>>4,head=run_x-view_x;
    uint8_t nose=16;
    if(run_gap<=WARN_AT*16u){
        nose=gap>CLOSE_AT ? 24+((WARN_AT-gap)>>2)
                          : 32+((uint16_t)(CLOSE_AT-gap)*(head+12))/CLOSE_AT;
    }
    return (view_x+nose)>>3;
}
#include "storm_inks.inc"
static uint8_t storm_contact;
static void check_storm_contact(uint8_t feet){
    storm_contact=0;
    if(run_state!=CHASING || run_gap>=CLOSE_AT*16u || (edge_col+1)*8<=(int16_t)run_x)return;
    int16_t origin=(edge_col-7)*8;
    for(uint8_t dy=12;dy<=28;dy+=4){
        int16_t row=(int16_t)feet-dy;
        if(row>=0 && row<sizeof(cloud_right) && origin+cloud_right[row]>=(int16_t)run_x){
            storm_contact=1;return;
        }
    }
}
static const Rock *rock(uint8_t i){
    return course->rocks+i;
}
/* 128 and 160 fields. Keep both clocks continuous through run_phase wrap.
   Carriage, old fringe erasure and drawing sample the very same path. */
static int8_t drift(const Rock *r,uint8_t previous){
    if(r->kind==WIDE){
        uint16_t phase=wide_phase+r->phase+160u-previous;
        if(phase>=320)phase-=320;
        else if(phase>=160)phase-=160;
        return wide_motion[phase];
    }
    return quick_motion[(run_phase+r->phase-previous)&127];
}
static uint16_t rock_x(const Rock *r){
    return r->x+(r->kind>=MOVER?drift(r,0):0);
}
static int8_t rise(const Rock *r,uint8_t now){
    return lift_motion[(now+r->phase)&127];
}
static uint8_t gone(uint8_t i){return crack_time[i]>=drop_age;}
static uint16_t cam(void){
    /* Ignore the small backward excursions of a carrier or a thumb
       correction. Tracking is exact once Max reaches either rail. */
    if(run_x>view_x+AHEAD)return run_x-AHEAD;
    if(run_x<view_x+BACK)return run_x>BACK?run_x-BACK:0;
    return view_x;
}
static void cursor(void){
    while(front+1<course->count && run_x>=course->rocks[front+1].x)++front;
    while(front && run_x<course->rocks[front].x)--front;
    while(sector<4 && front>=course->sectors[sector+1])++sector;
    while(sector && front<course->sectors[sector])--sector;
}
static void enqueue(uint16_t col,uint8_t y,uint8_t tile,uint8_t attr){
    uint16_t pos=((uint16_t)y<<5)+(col&31);
    /* Preserve the new state of a broken slab even when the storm
       moves back off it. Restore the correct wisp behind a vacated cell. */
    if(y<CLOUD_ROWS){
        clear_tiles[pos]=tile;clear_attrs[pos]=attr;
        uint16_t back=edge_col-col;
        if(tile==VOID_TILE && back<20 && back>=row_inset[y]){
            const uint8_t *pair=cloud_strip+40u*y+2*back;
            tile=pair[0];attr=pair[1];
            if(attr>=128)attr=lip_inks[attr-128];
        }
    }
    tiles[pos]=tile;attrs[pos]=attr;
    if(y<first_row)first_row=y;
    if(y>last_row)last_row=y;
}
static uint8_t fracture_flip(const Rock *r,uint8_t column){
    return ((0x69u>>(column&7))^(r->x>>4))&1?0x20:0;
}
static uint8_t fall_rows(uint8_t clock,uint8_t column){
    if(clock<drop_age)return 0;
    static const uint8_t delay[]={0,3,1,4,2,0,3};
    uint8_t elapsed=clock-drop_age+delay[column];
    if(elapsed<4)return 0;
    if(elapsed<9)return 1;
    if(elapsed<13)return 2;
    return 3+((elapsed-13)>>1);
}
static uint8_t crumble_tile(uint8_t column,uint8_t age){
    if(age>=open_age)return column&1?CRACK_OPEN_R:CRACK_OPEN_L;
    if(age)return column&1?CRACK_SPLIT_R:CRACK_SPLIT_L;
    return column&1?CRACK_FINE_R:CRACK_FINE_L;
}
/* Both the initial fill and scrolling take their geometry from these spans. */
static void paint_rock(uint8_t *p,const Rock *r,uint16_t col,uint8_t i){
    uint16_t x=col<<3;
    if(r->kind>=MOVER || r->kind==LIFT || x<r->x || x>=r->x+r->width)return;
    uint8_t y=r->y>>3;
    uint8_t offset=(x-r->x)>>3;
    if(r->kind==CRUMBLE){
        y+=fall_rows(crack_time[i],offset);
        if(y>=18)return;
        p[2*y]=crumble_tile(offset,crack_time[i]);p[2*y+1]=5|fracture_flip(r,offset);
        return;
    }
    uint8_t face=rock_profiles[course->faces[i]+offset];
    uint8_t ink=r->kind==THRESHOLD?6:3;
    for(uint8_t row=0;row<4 && y+row<18;++row){
        uint8_t tile=face_cells[face+row];
        if(tile!=VOID_TILE){
            p[2*(y+row)]=tile;p[2*(y+row)+1]=ink;
        }
    }
}
static void rock_overlay(uint8_t *p,uint16_t col){
    uint8_t lo=front>3?front-3:0;
    uint16_t right=(col+1)<<3;
    for(uint8_t i=lo;i<course->count && course->rocks[i].x<right;++i)
        paint_rock(p,course->rocks+i,col,i);
}
/* A map page covers the first 512 columns or the rest of this course.
   Map paging and the score's five districts are independent. */
static uint8_t sky_page(uint16_t col){
    return (finale<<1) + (col >= 512u);
}
static void column(uint16_t col){
    uint8_t p[36];
    uint16_t door=col-(course->rocks[course->count-1].x>>3)+2;
    storm_sky(sky_page(col),col,door<11?(uint8_t)door:NONE,p);
    rock_overlay(p,col);
    uint16_t off=col&31;
    for(uint8_t y=0;y<18;++y,off+=32){
        uint8_t id=p[2*y],ink=p[2*y+1];
        if(y<CLOUD_ROWS){
            clear_tiles[off]=id;clear_attrs[off]=ink;
        }
        tiles[off]=id;attrs[off]=ink;
    }
    first_row=0;last_row=17;
}
/* Shared by the storm and the moving platforms. A span goes
   right-to-left, wrapping on the same 32-aligned row in both planes.
   DE = first tile, BC = source pairs, stack = strictly positive length. */
static void sky_span(uint8_t *to,const uint8_t *from,uint8_t count) NAKED {
    to;from;count;
    __asm
        ldhl sp,#2
        ld a,(hl)
        ld h,b
        ld l,c
        push af
        ld a,e
        add #0x40
        ld c,a
        ld a,d
        adc #2
        ld b,a
        pop af
    span_cell$:
        push af
        ld a,(hl+)
        ld (de),a
        ld a,(hl+)
        bit 7,a
        jr z,span_attr$
        push hl
        and #127
        ld hl,#_lip_inks
        add l
        ld l,a
        jr nc,span_mixed$
        inc h
    span_mixed$:
        ld a,(hl)
        pop hl
    span_attr$:
        ld (bc),a
        ld a,e
        and #31
        jr z,span_wrap$
        dec e
        dec c
        jr span_next$
    span_wrap$:
        ld a,e
        or #31
        ld e,a
        ld a,c
        or #31
        ld c,a
    span_next$:
        pop af
        dec a
        jr nz,span_cell$
        pop hl
        inc sp
        jp (hl)
    __endasm;
}
/* The bare rows under moving platforms are always empty in the
   backing map. Only the visible cells where a wisp meets a hole in
   the current silhouette need to be restored. drift_cloud() also
   runs when the camera reverses and uncovers a new left column. */
static void wisps(uint16_t start,uint8_t y,uint8_t width){
    int8_t head=edge_col-start;
    if(head<(int8_t)row_inset[y])return;
    uint8_t j=start<left_col?left_col-start:0;
    uint8_t end=head-row_inset[y];
    if(j>end)return;
    uint16_t row=(uint16_t)y<<5;
    const uint8_t *cell=cloud_strip+40u*y+2*(head-j);
    for(;j<width && j<=end;++j,cell-=2){
        uint16_t pos=row+((start+j)&31);
        if(tiles[pos]==VOID_TILE){
            uint8_t ink=cell[1];
            tiles[pos]=cell[0];attrs[pos]=ink<128?ink:lip_inks[ink-128];
        }
    }
}
static void moving_strip(const Rock *r){
    uint16_t x=r->x+drift(r,0);
    uint16_t start=x>>3;
    uint16_t was=(r->x+drift(r,1))>>3;
    uint8_t y=r->y>>3;
    /* A drifting rock can move wholly out of the cached region.
       Clear the old fringe before deciding whether to paint the new one. */
    if(was!=start){
        uint16_t stale=was<start?was:was+6;
        if((uint16_t)(stale-resident)<SKY_WIDTH){
            enqueue(stale,y,VOID_TILE,3);enqueue(stale,y+1,VOID_TILE,3);
        }
    }
    if(start+7<left_col || start>left_col+21)return;
    /* In the last shuttle-to-lift transfer the cloud can reach the
       shuttle after it leaves the screen. Clear a trailing empty
       cell on alignment, even if the strip stayed in the same slot. */
    if(x+48<=(left_col<<3)){
        if(start+6==left_col){
            enqueue(left_col,y,VOID_TILE,3);
            enqueue(left_col,y+1,VOID_TILE,3);
        }
        return;
    }
    /* Bank 0 holds all 16 shifts and reflections. Reuse the fast
       wrapping copy, including the flip flags for the underside. */
    const uint8_t *cells=moving_cells+(((r->phase&2)?8:0)+(x&7))*28u;
    uint8_t *end=tiles+((uint16_t)y<<5)+((start+6)&31);
    sky_span(end,cells,7);
    sky_span(end+32,cells+14,7);
    if(y<CLOUD_ROWS && (int16_t)start<=edge_col){
        wisps(start,y,7);
        if(y+1<CLOUD_ROWS)wisps(start,y+1,7);
    }
    if(y<first_row)first_row=y;
    if(y+1>last_row)last_row=y+1;
}
/* Slide the four-row stamp down as the lift descends. At either seam
   both the old and new 16px silhouettes fit inside the new stamp. */
static void lift_strip(const Rock *r){
    uint16_t start=r->x>>3;
    if(start+6<=left_col || start>left_col+20)return;
    int8_t shift=rise(r,run_phase);
    /* Only a new column or a moving cloud can repaint this rectangle.
       A neighbouring shuttle alone need not refresh a stationary lift. */
    if(first_row && run_elapsed && shift==rise(r,run_phase-1))return;
    uint8_t row=shift<=-8?10:shift<=0?11:12;
    const uint8_t *cells=lift_cells+(uint8_t)(96+shift-row*8)*48u;
    /* The generator keeps all six cells on one map row. Copy the
       precomputed bank and flip bits with each half of the rock. */
    uint16_t pos=(uint16_t)row*32+(start&31);
    for(uint8_t y=0;y<4;++y,pos+=32,cells+=12){
        memcpy(tiles+pos,cells,6);
        memcpy(attrs+pos,cells+6,6);
    }
    if((int16_t)start<=edge_col){
        for(uint8_t y=row;y<CLOUD_ROWS;++y)wisps(start,y,6);
    }
    if(first_row>row)first_row=row;
    if(last_row<row+3)last_row=row+3;
}
static void animated(uint8_t i){
    const Rock *r=rock(i);
    if(r->kind>=MOVER){
        if(r->x+80>=view_x && r->x<=view_x+200)moving_strip(r);
        return;
    }
    if(r->kind==LIFT){lift_strip(r);return;}
    if(r->kind!=CRUMBLE || !crack_time[i])return;
    uint8_t t=crack_time[i];
    if(t!=1 && t!=open_age && (t<drop_age || t>=SPENT))return;
    for(uint8_t j=0;j<(r->width>>3);++j){
        uint16_t col=(r->x>>3)+j;
        /* A reversal can reveal the spare left column without calling
           column() again. Age fragments in the entire resident strip. */
        if((uint16_t)(col-resident)>=SKY_WIDTH)continue;
        uint8_t base=r->y>>3;
        uint8_t old=base+fall_rows(t-1,j),row=base+fall_rows(t,j);
        if(t>=drop_age && row==old)continue;
        if(row!=old && old<18){
            enqueue(col,old,VOID_TILE,3);
        }
        if(row<18)enqueue(col,row,crumble_tile(j,t),5|fracture_flip(r,j));
    }
}
static void drift_cloud(int16_t next){
    int8_t prior=edge_col-left_col,head=next-left_col;
    if(next!=edge_col && head>=0){
        storm_edge(sky_page(next),next,mixed);edge_ready=1;
    }
    edge_col=next;
    if(prior<0 && head<0)return;
    first_row=0;if(last_row<12)last_row=12;

    /* A shrinking or disappearing storm uncovers the stored background.
       Never repaint a platform or a door with the sky behind it. */
    const uint8_t *strip=cloud_strip;
    uint16_t row=0;
    uint8_t start=left_col&31;
    uint8_t sky_rows=(left_col+16<(course->rocks[course->count-1].x>>3))?10:8;
    for(uint8_t y=0;y<CLOUD_ROWS;++y,row+=32,strip+=40){
        uint8_t inset=row_inset[y];
        int8_t end=head-inset;
        for(int8_t i=prior-inset;i>end && i>=0;--i){
            uint16_t pos=row+((start+i)&31);
            tiles[pos]=clear_tiles[pos];attrs[pos]=clear_attrs[pos];
        }
        if(end<0)continue;
        if(y<sky_rows){
            sky_span(tiles+row+((start+end)&31),strip+2*inset,end+1);
        }else{
            for(int8_t i=end;i>=0;--i){
                uint16_t pos=row+((start+i)&31);
                if(clear_tiles[pos]!=VOID_TILE && (y>=10 || (clear_attrs[pos]&7)>=3))continue;
                const uint8_t *cell=strip+2*(head-i);
                uint8_t ink=cell[1];
                tiles[pos]=cell[0];attrs[pos]=ink<128?ink:lip_inks[ink-128];
            }
        }
    }
}
static void render(void){
    uint16_t old_left=left_col;
    view_x=cam();left_col=view_x>>3;
    int16_t edge=run_state==CLEAR?(int16_t)left_col-1:cloud_position();
    /* Keep a spare at either end. Defer the outer column on an edge
       change. At maximum speed another column is several fields away. */
    uint16_t wanted=left_col?left_col-1:0;
    if(wanted!=resident && ((edge==edge_col && left_col>=old_left) || left_col<resident || left_col+20>=resident+SKY_WIDTH)){
        if(wanted>resident){column(resident+SKY_WIDTH);++resident;}
        else column(--resident);
    }
    if(edge!=edge_col || old_left>left_col)drift_cloud(edge);
    uint8_t lo=front>2?front-2:0;
    for(uint8_t i=lo;i<course->count && course->rocks[i].x<view_x+201;++i)animated(i);
    storm_roll();
    if(++cloud_clock==120)cloud_clock=0;
    uint8_t pose=run_support==NONE ? (vy < -16 ? 21 : vy<16 ? 22 : 23)
                : vx || (clear_walk && clear_walk<20) ? 12+(stride/5) : ((age>>4)&3);
    if(run_state==RETRY && run_fail==OVERTAKEN)pose=40;
    uint8_t feet=foot_y<0?0:(foot_y>>5)>168?168:foot_y>>5;
    uint8_t shake=run_support!=NONE && crack_time[run_support]>=open_age && (crack_time[run_support]&4);
    check_storm_contact(feet);
    draw_max(pose,run_x-view_x+!!shake,feet,view_x);
}
static uint8_t coyote;
static void restart(uint8_t coda,uint8_t opening){
    tape_dim_display();
    /* Rebuild into a dark screen with the LCD still on. This avoids
       a white flash during the title handoff and every retry. */
    SPRITES_8x8;
    mind_face=mind_map_count=0;
    front=coda?course->count-1:checkpoint;
    run_step=front;sector=0;
    run_x=coda && finale?BESIDE_LUCAS:course->rocks[front].x+(front?12:32);
    run_support=front;foot_y=(int16_t)course->rocks[front].y<<5;
    vx=vy=fraction=pressed_age=air=coyote=stride=age=run_phase=wide_phase=clear_walk=0;
    slab_fell=cloud_clock=run_warning=warning_clock=warning_hold=0;run_gap=FULL_LEAD*16u;run_elapsed=0;run_fail=0;
    memset(crack_time,0,sizeof(crack_time));
    cursor();
    view_x=run_x>AHEAD?run_x-AHEAD:0;left_col=view_x>>3;
    edge_col=coda?(int16_t)left_col-1:cloud_position();
    storm_surfaces();
    tiles=(uint8_t *)(((uint16_t)scene_work+31u)&0xffe0u);
    attrs=tiles+MAP_CELLS;mixed=attrs+MAP_CELLS;
    memcpy(mixed+16*EDGE_UPPER,edge_lower,sizeof(edge_lower));
    memcpy(lip_inks+EDGE_UPPER,edge_attrs,sizeof(edge_attrs));
    first_row=18;last_row=edge_ready=0;
    body_frame=NONE;
    storm_roll();mind_still_frame();
    font_load();set_sprite_palette(0,8,pal);
    resident=left_col?left_col-1:0;
    for(uint8_t i=0;i<SKY_WIDTH;i++)column(resident+i);
    int16_t head=edge_col;edge_col=-1;drift_cloud(head);
    storm_roll();mind_still_frame();
    run_state=coda?CLEAR:SNOW_BALL;
    if(coda)field_strip(finale?STRIP_SAY_LUCAS:STRIP_SAY_LIGHT);else {HIDE_WIN;}
    SHOW_BKG;
    render();
    if(opening){intro_stage(finale?6:4);vsync();}
    const uint16_t *inks=storm_inks+(finale?32:0);
    set_bkg_palette(0,7,inks);
    set_bkg_palette(7,1,opening?tape_font_colors:inks+28);
    SHOW_SPRITES;
    if(opening && !intro_wait()){run_state=OUTSIDE;return;}
    if(opening)set_bkg_palette(7,1,inks+28);
    if(!coda){run_state=CHASING;action_start();}
}
/* The noise voice is shared. Give storm warnings priority over ordinary
   steps. A fracture on a warning beat adds a harder attack to its rumble. */
static void run_noise(uint8_t tone,uint8_t volume){
    if(!warning_hold)grit(tone,volume);
}
static void warn(void){
    if(warning_hold)--warning_hold;
    if(run_gap>=100u*16){
        run_warning=warning_clock=0;
        return;
    }
    if(run_gap>WARN_AT*16u)return;
    if(warning_clock)--warning_clock;
    if(!warning_clock){
        run_warning=1;warning_hold=6;
        warning_clock=run_gap<=CLOSE_AT*16u?24:36;
        grit(0x65,0x73);
    }
}
static void miss(uint8_t why){
    action_end();run_warning=warning_hold=0;
    if(why==FALL)HIDE_SPRITES;
    run_state=RETRY;run_fail=why;age=0;
    field_strip(why==OVERTAKEN?STRIP_RETRY_STORM:
                slab_fell?STRIP_RETRY_CRUMBLE:STRIP_RETRY_FALL);
    silence();run_noise(0x67,0x73);bell(N_G2,0x54);
}
static void finish(void){
    action_end();run_warning=warning_hold=0;
    /* A toe catch can leave a few steps. Finish them before the
       first line and consume any button held through the approach. */
    if(finale){
        mind_face=0;
        while(run_x<BESIDE_LUCAS){
            ++run_x;if(++stride==35)stride=0;
            vx=1;tape_music_tick(TAPE_FINAL_GATE);render();
        }
    }
    save_track_clear(finale?FINAL_RUN_TRACK:FIRST_RUN_TRACK);
    run_state=CLEAR;run_fail=0;age=0;clear_walk=0;
    vx=0;run_noise(0x34,0x32);
    field_strip(finale?STRIP_SAY_LUCAS:STRIP_SAY_LIGHT);
}
static uint8_t overlaps(const Rock *r){
    uint16_t l=rock_x(r);
    /* The leading shoe begins three pixels ahead of the foot anchor.
       When Max faces left, the rear sole ends exactly at the anchor. */
    return run_x+(mind_face?0:3)>=l && run_x<l+r->width+2;
}
static void try_landing(uint8_t i,int16_t old,int16_t *hit,uint8_t *found){
    const Rock *r=rock(i);
    int16_t top=(int16_t)r->y<<5;
    int16_t previous=top;
    if(r->kind==LIFT){
        previous+=rise(r,run_phase-1)*32;
        top+=rise(r,run_phase)*32;
    }
    if(old<previous && foot_y>=top && top<*hit && !gone(i) && overlaps(r)){
        *hit=top;*found=i;
    }
}
static void motion(uint8_t keys,uint8_t newly){
    ++run_phase;
    if(++wide_phase==160)wide_phase=0;

    uint8_t lo=front>2?front-2:0;
    uint8_t hi=front+4<course->count?front+4:course->count;
    for(uint8_t i=lo;i<hi;++i)if(crack_time[i] && crack_time[i]<SPENT)++crack_time[i];
    if(run_support!=NONE){
        const Rock *r=rock(run_support);
        if(r->kind>=MOVER)run_x+=drift(r,0)-drift(r,1);
        if(r->kind==LIFT)foot_y=(int16_t)(r->y+rise(r,run_phase))<<5;
        /* A grace jump or a lower landing supersedes a broken foothold. */
        if(gone(run_support)){slab_fell=1;run_support=NONE;coyote=4;air=0;}
    }
    uint16_t before=run_x; /* carriage alone never earns storm distance */
    int8_t cap=finale?RUN_FINAL:RUN_FIRST;
    if(keys&J_LEFT)vx-=vx>0?7:4;
    else if(keys&J_RIGHT)vx+=vx<0?7:4;
    else{
        int8_t brake=run_support==NONE?2:4;
        vx=vx>brake?vx-brake:vx< -brake?vx+brake:0;
    }
    if(vx>cap)vx=cap;
    if(vx< -cap)vx=-cap;
    int16_t sub=(int16_t)fraction+vx;
    if((int16_t)run_x+(sub>>5)<0){run_x=0;fraction=0;}
    else{run_x+=sub>>5;fraction=sub&31;}
    if(finale && run_x>BESIDE_LUCAS)run_x=BESIDE_LUCAS;
    if(vx>0)mind_face=0;else if(vx<0)mind_face=1;
    if(vx && ++stride==35)stride=0;
    if(run_support!=NONE && !overlaps(rock(run_support))){
        run_support=NONE;vy=0;air=0;coyote=LEAVE;
    }
    if(newly&J_A)pressed_age=QUEUE;
    if(pressed_age && (run_support!=NONE || coyote)){
        slab_fell=0;vy=-TAKEOFF;run_support=NONE;coyote=0;pressed_age=0;air=0;run_noise(0x22,0x32);
    }
    if(pressed_age)--pressed_age;
    if(coyote)--coyote;
    if(run_support==NONE){
        int16_t old=foot_y;
        if(!(keys&J_A) && air>=3 && vy < -CUT)vy=-CUT;
        foot_y+=vy;
        /* Only a lift can catch the feet near the apex while Max is
           still rising. Compare both ends of the step in its frame. */
        if(vy>-32){
            uint8_t found=NONE;
            int16_t hit=32767;
            for(uint8_t i=lo;i<hi;++i)try_landing(i,old,&hit,&found);
            if(found!=NONE){
                slab_fell=0;run_support=found;foot_y=hit;vy=0;air=0;
                const Rock *r=rock(found);
                if(r->kind==CRUMBLE && !crack_time[found])crack_time[found]=1;
                else run_noise(0x44,0x42);
                if(r->kind==THRESHOLD){finish();return;}
                run_step=found;
                uint8_t count=course_assist==MODE_EASY?4:course_assist==MODE_MEDIUM?1:0;
                for(uint8_t n=count;n;--n){
                    uint8_t site=course->checkpoints[course_assist==MODE_MEDIUM?4:n-1];
                    if(found>=site && site>checkpoint){
                        checkpoint=site;course_save_anchor(finale?FINAL_RUN_TRACK:FIRST_RUN_TRACK,n);break;
                    }
                }
            }
        }
        if(run_support==NONE){++air;if(vy<117)vy+=GRAVITY;}
    }
    cursor();
    /* Keep the opening rumble. Once it sounds, leave time to ride
       through a reversal and get running again. Never stop pursuit. */
    uint8_t pursuit=finale?14:12;
    if(run_gap<=WARN_AT*16u && run_support!=NONE){
        pursuit-=5;
        if(rock(run_support)->kind>=LIFT)pursuit=finale?7:6;
    }
    int16_t gap=(int16_t)run_gap+((int16_t)run_x-(int16_t)before)*16-pursuit;
    run_gap=gap>FULL_LEAD*16?FULL_LEAD*16:gap>0?gap:0;
    ++run_elapsed;
    if(foot_y>=152*32)miss(FALL);
    else if(storm_contact)miss(OVERTAKEN);
}
static void score(void){
    if(run_state==RETRY)return;
    uint8_t voice;
    if(run_state==CLEAR)voice=finale?TAPE_FINAL_GATE:TAPE_FALSE_LIGHT;
    else if(finale)voice=sector>=3?TAPE_FINAL_LIFT:sector>=1?TAPE_FINAL_ANSWER:TAPE_FINAL;
    else voice=sector>=3?TAPE_FIRST_REACH:sector>=1?TAPE_FIRST_ANSWER:TAPE_FIRST;
    tape_music_tick(voice);
    if(run_state==CHASING){
        warn();
        if(run_support!=NONE && crack_time[run_support]==1){
            if(warning_hold)grit(0x65,0x92);
            else grit(0x53,0x82);
        }
    }
}
static uint8_t play(const Course *selected,uint8_t recap,uint8_t tape){
    course=selected;finale=selected==&last;
    drop_age=1+(finale?FINAL_HOLD:FIRST_HOLD);
    open_age=drop_age>>1;
    run_state=SNOW_BALL;
    if(recap==1)piggy_release_recap();
    if(!tape)tape_music_begin();
    checkpoint=0;
    if(course_assist && campaign_resume && !dev_mode && recap!=2){
        uint8_t n=course_get_anchor(finale?FINAL_RUN_TRACK:FIRST_RUN_TRACK);
        if(n && n<=(course_assist==MODE_EASY?4:1))checkpoint=course->checkpoints[course_assist==MODE_MEDIUM?4:n-1];
    }
    restart(recap==2,recap!=2 && !checkpoint);
    if(run_state==OUTSIDE){tape_music_end();return FIRST_RUN_EXIT;}
    uint8_t previous=recap==2?joypad():0;
    for(;;){
        uint8_t keys,newly;
        if(run_state==CHASING){
            keys=action_read();newly=action_hit;
        }else{
            keys=joypad();newly=keys&~previous;
        }
        previous=keys;
        if(run_state==RUN_PAUSE){
            if(newly&J_B){
                run_state=OUTSIDE;tape_music_end();
                return FIRST_RUN_EXIT;
            }
            if(newly&J_START){pause_sound(1);run_state=CHASING;HIDE_WIN;font_load();warning_hold=warning_clock=0;action_start();}
            vsync();continue;
        }
        ++age;
        if(run_state==CHASING){
            if(newly&J_START){
                action_end();pressed_age=0;run_state=RUN_PAUSE;pause_sound(0);field_strip(finale?STRIP_PAUSE_6:STRIP_PAUSE_4);vsync();continue;
            }
            motion(keys,newly);
            if(run_state==CLEAR && finale)previous=joypad();
        }else if(run_state==RETRY){
            if(newly&J_B){run_state=OUTSIDE;tape_music_end();return FIRST_RUN_EXIT;}
            if(newly&J_A){
                tape_music_begin();restart(0,0);continue;
            }
        }else if(run_state==CLEAR){
            ++run_phase;
            if(finale && !clear_walk && (newly&J_A)){
                clear_walk=20;
                field_strip(STRIP_SAY_FINAL);
            }else if(!finale && clear_walk<20 && (clear_walk || (newly&J_A))){
                if(!clear_walk)field_dismiss();
                ++clear_walk;++run_x;if(++stride==35)stride=0;
                if(clear_walk==3 || clear_walk==13)grit(0x44,0x21);
                if(clear_walk==20){age=0;field_strip(STRIP_SAY_FIRST);}
            }else if(clear_walk==20 && (newly&J_A)){
                /* The film blanks the window with the world. Do not flash
                   a bare ledge between the final line and the cut. */
                field_pending=0;run_state=STORY;if(!finale)tape_music_end();return FIRST_RUN_OPENING_REACHED;
            }
        }
        score();render();
    }
}
uint8_t first_run_play(uint8_t intro) BANKED{return play(&first,intro,0);}
uint8_t final_run_play(void) BANKED{return play(&last,0,0);}
uint8_t final_run_coda(void) BANKED{return play(&last,2,0);}
uint8_t final_run_play_from_tape(void) BANKED{return play(&last,0,1);}
