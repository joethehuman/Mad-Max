#pragma bank 111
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
enum { SOLID, MOVER, CRUMBLE, THRESHOLD };
enum { FALL=1, OVERTAKEN=2, NONE=255, EXTRA=64 };
typedef struct { uint16_t x,width; uint8_t y,kind,phase; } Rock;
#include "storm_courses.h"
#include "storm_mover.inc"
#define COUNT(a) (sizeof(a)/sizeof(*a))
typedef struct {
    const Rock *rocks,*shelves;
    const uint16_t *faces;
    uint8_t count,extras;
    uint8_t sectors[5], checkpoints[5];
} Course;
static const Course first={first_steps,first_shelves,first_faces,COUNT(first_steps),COUNT(first_shelves),
    {0,7,14,21,29},{6,14,21,29,17}};
static const Course last={last_steps,last_shelves,last_faces,COUNT(last_steps),COUNT(last_shelves),
    {0,8,16,25,34},{8,15,23,33,19}};
static const Course *course;
uint8_t finale;
volatile uint8_t run_state,run_fail,run_support,run_step;
volatile uint16_t run_x,run_gap,run_elapsed;
uint16_t view_x,left_col;
static int16_t foot_y;
static int8_t vx,vy;
static uint8_t fraction,pressed_age,air,stride,age,checkpoint,front,sector;
static uint8_t crack_time[COUNT(last_steps)];
uint8_t run_phase;
static uint8_t clear_walk,cloud_clock;
static int16_t edge_col;
#include "pursuit_shape.inc"
/* Cache both the tile and its palette so a receding cloud uncovers the
   exact same terrain, including the far opening. */
enum { CLOUD_ROWS=13 };
static uint8_t clear_field[24][CLOUD_ROWS][2],lip_inks[MIX_COUNT];
static void cloud_pair(int16_t local,uint8_t y,const uint8_t *base,uint8_t *out){
    out[0]=base[0];out[1]=base[1];
    if(local>=8 || (y>=8 && base[0]!=VOID_TILE && (y>=10 || (base[1]&7)>=3)))return;
    uint8_t flip=0;
    if(local<0){
        uint8_t width=rear_width[y];
        uint8_t fold=(uint8_t)(-local-1)%(2*width);
        local=fold<width?fold:2*width-1-fold;
        flip=fold<width?0x20:0;
    }
    uint8_t cell=cloud_cells[8*y+local];
    if(cell==255)return;
    if(cell<128){out[0]=161+cell;out[1]=10|flip;}
    else {cell-=128;out[0]=mix_slots[cell];out[1]=lip_inks[cell];}
}
static int16_t cloud_position(void){
    uint8_t gap=run_gap>>4;
    uint8_t head=run_x-view_x;
    uint8_t advance=gap>=48?0:48-gap;
    return (view_x+24+(uint16_t)advance*(head+38)/48)>>3;
}
#include "storm_inks.inc"
static uint8_t storm_contact;
static void check_storm_contact(uint8_t feet){
    storm_contact=0;
    if(run_state!=CHASING)return;
    int16_t origin=(edge_col-7)*8;
    for(uint8_t dy=12;dy<=28;dy+=4){
        int16_t row=(int16_t)feet-dy;
        if(row>=0 && row<sizeof(cloud_right) && origin+cloud_right[row]>=(int16_t)run_x){
            storm_contact=1;return;
        }
    }
}
static const Rock *rock(uint8_t i){
    return i&EXTRA?course->shelves+(i-EXTRA):course->rocks+i;
}
static int8_t drift(const Rock *r,uint8_t now){
    uint8_t p=(now+r->phase)&63;
    return (p<32?p:63-p)-16;
}
static uint16_t rock_x(const Rock *r,uint8_t now){
    return r->x+(r->kind==MOVER?drift(r,now):0);
}
static uint8_t gone(uint8_t i){return i<EXTRA && crack_time[i]>=37;}
static uint16_t cam(void){return run_x>58?run_x-58:0;}
static void cursor(void){
    while(front+1<course->count && run_x>=course->rocks[front+1].x)++front;
    while(front && run_x<course->rocks[front].x)--front;
    while(sector<4 && front>=course->sectors[sector+1])++sector;
    while(sector && front<course->sectors[sector])--sector;
}
static void enqueue(uint16_t col,uint8_t y,uint8_t tile,uint8_t attr){
    MapWrite *w=mind_map_writes+mind_map_count++;
    uint16_t addr=0x9800u+(col&31)+((uint16_t)y<<5);
    w->lo=addr;w->hi=addr>>8;w->tile=tile;w->attr=attr;
}
static uint8_t fracture_flip(const Rock *r,uint8_t column){
    return ((0x69u>>(column&7))^(r->x>>4))&1?0x20:0;
}
static uint8_t fall_rows(uint8_t clock,uint8_t column){
    if(clock<37)return 0;
    uint8_t elapsed=clock-37+(column*3%5);
    if(elapsed<4)return 0;
    if(elapsed<9)return 1;
    if(elapsed<13)return 2;
    return 3+((elapsed-13)>>1);
}
/* Fragments disappear behind a lower shelf when the two routes overlap. */
static uint8_t fall_limit(uint16_t x,uint8_t y){
    uint8_t row=18;
    for(uint8_t i=0;i<course->extras;++i){
        const Rock *s=course->shelves+i;
        if(s->kind==SOLID && s->y>y && x>=s->x && x<s->x+s->width && s->y/8<row)row=s->y/8;
    }
    return row;
}
static uint8_t crumble_tile(uint8_t column,uint8_t age){
    if(age>=24)return column&1?CRACK_OPEN_R:CRACK_OPEN_L;
    if(age>=12)return column&1?CRACK_SPLIT_R:CRACK_SPLIT_L;
    return column&1?CRACK_FINE_R:CRACK_FINE_L;
}
/* Both the initial fill and scrolling take their geometry from these spans. */
static void paint_rock(uint8_t *p,const Rock *r,uint16_t col,uint8_t i){
    uint16_t x=col<<3;
    if(r->kind==MOVER || x<r->x || x>=r->x+r->width)return;
    uint8_t y=r->y>>3;
    uint8_t offset=(x-r->x)>>3;
    if(r->kind==CRUMBLE){
        y+=fall_rows(crack_time[i],offset);
        if(y>=18 || (gone(i) && y>=fall_limit(x,r->y)))return;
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
    for(uint8_t j=0;j<course->extras;++j)paint_rock(p,course->shelves+j,col,EXTRA+j);
}
static void scenery(uint16_t col,uint8_t edge,uint8_t *p){
    uint8_t s=sector;
    uint16_t x=col<<3;
    while(s<4 && x>=course->rocks[course->sectors[s+1]].x)++s;
    while(s && x<course->rocks[course->sectors[s]].x)--s;
    int16_t door=(int16_t)col-(int16_t)(course->rocks[course->count-1].x>>3)+2;
    uint8_t opening=(door>=0 && door<11)?door:255;
    switch(s+(finale?5:0)){
        case 0:storm_sector_0(col,opening,edge,p);break;
        case 1:storm_sector_1(col,opening,edge,p);break;
        case 2:storm_sector_2(col,opening,edge,p);break;
        case 3:storm_sector_3(col,opening,edge,p);break;
        case 4:storm_sector_4(col,opening,edge,p);break;
        case 5:storm_sector_5(col,opening,edge,p);break;
        case 6:storm_sector_6(col,opening,edge,p);break;
        case 7:storm_sector_7(col,opening,edge,p);break;
        case 8:storm_sector_8(col,opening,edge,p);break;
        case 9:storm_sector_9(col,opening,edge,p);break;
    }
}
static void column(uint16_t col,uint8_t queued){
    uint8_t p[36];scenery(col,0,p);
    rock_overlay(p,col);
    for(uint8_t y=0;y<18;++y){
        if(y<CLOUD_ROWS){
            uint8_t *base=clear_field[col%24][y];
            base[0]=p[2*y];base[1]=p[2*y+1];
            cloud_pair((int16_t)col-edge_col+7,y,base,p+2*y);
        }
        if(queued)enqueue(col,y,p[2*y],p[2*y+1]);
    }
    if(!queued){
        uint8_t slice[18];
        for(uint8_t y=0;y<18;y++)slice[y]=p[2*y];
        VBK_REG=0;set_bkg_tiles(col&31,0,1,18,slice);
        for(uint8_t y=0;y<18;y++)slice[y]=p[2*y+1];
        VBK_REG=1;set_bkg_tiles(col&31,0,1,18,slice);VBK_REG=0;
    }
}
static uint8_t visible(uint16_t col){return col>=left_col && col<=left_col+21;}
static void moving_strip(const Rock *r){
    uint16_t x=r->x+drift(r,run_phase);
    uint16_t old=r->x+drift(r,run_phase-1);
    uint16_t start=x>>3,was=old>>3;
    if(start+5<left_col || start>left_col+21)return;
    uint8_t y=r->y>>3;
    uint8_t mirror=(r->phase&2)!=0;
    uint8_t shift=x&7;
    const uint8_t *cells=moving_cells+(r->phase&1)*80+(mirror?(8-shift)&7:shift)*10;
    for(uint8_t row=0;row<2;++row){
        if(was!=start){uint16_t stale=was<start?was:was+4;
            if(visible(stale))enqueue(stale,y+row,VOID_TILE,3);}
        for(uint8_t j=0;j<5;++j){
            int8_t index=mirror?(shift?4:3)-j:j;
            uint8_t tile=index<0?VOID_TILE:cells[row*5+index];
            if(visible(start+j))enqueue(start+j,y+row,tile,mirror?0x24:4);
        }
    }
}
static void animated(uint8_t i){
    const Rock *r=rock(i);
    if(r->kind==MOVER){moving_strip(r);return;}
    if(r->kind!=CRUMBLE || !crack_time[i])return;
    uint8_t t=crack_time[i];
    if(t!=12 && t!=24 && (t<37 || t>=64))return;
    for(uint8_t j=0;j<(r->width>>3);++j){
        uint16_t col=(r->x>>3)+j;
        if(!visible(col))continue;
        uint8_t base=r->y>>3;
        uint8_t old=base+fall_rows(t-1,j),row=base+fall_rows(t,j);
        if(t>=37 && row==old)continue;
        uint8_t limit=t>=37?fall_limit(col<<3,r->y):18;
        if(row!=old && old<limit){
            enqueue(col,old,VOID_TILE,3);
        }
        if(row<limit)enqueue(col,row,crumble_tile(j,t),5|fracture_flip(r,j));
    }
}
/* Upload just the contiguous part of each scanline swept by the bank.
   Native GBDK block writes observe LCD access windows. Split at the map
   seam, so a long run cannot carry the last column into the following row. */
static void field_row(uint8_t x,uint8_t y,uint8_t count,const uint8_t *row){
    uint8_t first=32-x;
    if(count<=first){set_bkg_tiles(x,y,count,1,row);return;}
    set_bkg_tiles(x,y,first,1,row);set_bkg_tiles(0,y,count-first,1,row+first);
}
static void drift_cloud(int16_t next){
    int16_t right=edge_col>next?edge_col:next;
    edge_col=next;
    if(right<(int16_t)left_col)return;
    if(next>=0)scenery(next,1,lip_inks);
    uint8_t start=left_col%24;
    int16_t first=(int16_t)left_col-next+7;
    for(uint8_t y=0;y<CLOUD_ROWS;++y){
        int16_t last=right-row_inset[y];
        if(last<(int16_t)left_col)continue;
        uint8_t count=last-left_col+1;if(count>22)count=22;
        uint8_t ids[22],attrs[22],ring=start;
        for(uint8_t col=0;col<count;++col){
            uint8_t pair[2];
            cloud_pair(first+col,y,clear_field[ring][y],pair);
            ids[col]=pair[0];attrs[col]=pair[1];
            if(++ring==24)ring=0;
        }
        VBK_REG=1;field_row(left_col&31,y,count,attrs);
        VBK_REG=0;field_row(left_col&31,y,count,ids);
    }
}
static void render(void){
    view_x=cam();
    uint16_t next=view_x>>3;
    uint8_t redraw=left_col!=next;
    uint16_t exposed=next<left_col?next:next+21;
    left_col=next;
    int16_t edge=cloud_position();
    if(run_state==CLEAR)edge=(int16_t)left_col-1;
    if(redraw)column(exposed,1);
    uint8_t lo=front>2?front-2:0;
    for(uint8_t i=lo;i<course->count && course->rocks[i].x<view_x+194;++i)animated(i);
    for(uint8_t i=0;i<course->extras;++i)if(course->shelves[i].kind==MOVER)animated(EXTRA+i);
    if(edge!=edge_col)drift_cloud(edge);
    storm_roll(cloud_clock);
    if(++cloud_clock==96)cloud_clock=0;
    uint8_t pose=run_support==NONE ? (vy < -10 ? 21 : vy<10 ? 22 : 23)
                : vx || (clear_walk && clear_walk<20) ? 12+((stride>>2)%7) : ((age>>4)&3);
    if(run_state==RETRY && run_fail==OVERTAKEN)pose=40;
    uint8_t feet=foot_y<0?0:(foot_y>>4)>168?168:foot_y>>4;
    uint8_t shake=run_support<EXTRA && crack_time[run_support] && (crack_time[run_support]&4);
    check_storm_contact(feet);
    draw_max(pose,run_x-view_x+!!shake,feet,view_x);
}
static uint8_t coyote;
static void restart(uint8_t coda){
    tape_dim_display();
    DISPLAY_OFF;
    blanks();flags();SPRITES_8x8;
    mind_face=mind_map_count=0;
    front=coda?course->count-1:checkpoint;
    run_step=front;sector=0;
    run_x=course->rocks[front].x+(front?12:32);
    run_support=front;foot_y=(int16_t)course->rocks[front].y<<4;
    vx=vy=fraction=pressed_age=air=coyote=stride=age=run_phase=clear_walk=0;
    cloud_clock=0;run_gap=84u*16;run_elapsed=0;run_fail=0;
    memset(crack_time,0,sizeof(crack_time));
    cursor();
    view_x=cam();left_col=view_x>>3;
    edge_col=coda?(int16_t)left_col-1:cloud_position();
    storm_surfaces();
    if(edge_col>=0)scenery(edge_col,1,lip_inks);
    font_load();set_sprite_palette(0,8,pal);set_bkg_palette(0,8,storm_inks+(finale?32:0));
    for(uint8_t i=0;i<22;i++)column(left_col+i,0);
    SCX_REG=view_x;run_state=coda?CLEAR:CHASING;
    if(coda)field_prompt(finale?FIELD_LUCAS:FIELD_MAX,finale?"MAX?":"THE LIGHT IS HERE.","");else {HIDE_WIN;}
    SHOW_BKG;DISPLAY_ON;
    render();SHOW_SPRITES;
    if(!coda)action_start();
}
/* Keep footsteps and the warning distinct even when they share a frame. */
static uint8_t noise_hold;
static void run_noise(uint8_t tone,uint8_t volume){
    grit(tone,volume);
    noise_hold=8;
}
static void miss(uint8_t why){
    action_end();
    if(why==FALL)HIDE_SPRITES;
    run_state=RETRY;run_fail=why;age=0;
    field_card(FIELD_RETRY,why==FALL?"MISSED THE LEDGE":"CAUGHT BY THE STORM","a RETRY  b TITLE");
    silence();run_noise(0x67,0x94);
}
static void finish(void){
    action_end();
    save_track_clear(finale?FINAL_RUN_TRACK:FIRST_RUN_TRACK);
    run_state=CLEAR;run_fail=0;age=0;clear_walk=0;
    vx=0;run_noise(0x34,0x52);
    field_prompt(finale?FIELD_LUCAS:FIELD_MAX,finale?"MAX?":"THE LIGHT IS HERE.","");
}
static uint8_t overlaps(const Rock *r){
    uint16_t l=rock_x(r,run_phase);
    return run_x+2>=l && run_x<l+r->width+2;
}
static void try_landing(uint8_t i,int16_t old,int16_t *hit,uint8_t *found){
    const Rock *r=rock(i);
    if(gone(i) || !overlaps(r))return;
    int16_t top=(int16_t)r->y<<4;
    if(old<=top && foot_y>=top && top<*hit){*hit=top;*found=i;}
}
static void motion(uint8_t keys,uint8_t newly){
    ++run_phase;
    uint16_t before=run_x;
    uint8_t lo=front>2?front-2:0;
    uint8_t hi=front+4<course->count?front+4:course->count;
    for(uint8_t i=lo;i<hi;++i)if(crack_time[i] && crack_time[i]<64)++crack_time[i];
    if(run_support!=NONE){
        const Rock *r=rock(run_support);
        if(r->kind==MOVER)run_x+=drift(r,run_phase)-drift(r,run_phase-1);
        if(gone(run_support)){run_support=NONE;coyote=0;}
    }
    int8_t cap=finale?24:20;
    if(keys&J_LEFT){if(vx>-cap)vx-=2;}
    else if(keys&J_RIGHT){if(vx<cap)vx+=2;}
    else if(vx>0)--vx;else if(vx<0)++vx;
    int16_t sub=(int16_t)fraction+vx;
    if((int16_t)run_x+(sub>>4)<0){run_x=0;fraction=0;}
    else{run_x+=sub>>4;fraction=sub&15;}
    if(vx>cap)vx=cap;
    if(vx< -cap)vx=-cap;
    if(vx>0)mind_face=0;else if(vx<0)mind_face=1;
    if(vx)++stride;
    if(run_support!=NONE && !overlaps(rock(run_support))){
        run_support=NONE;vy=0;coyote=4;
    }
    if(newly&J_A)pressed_age=6;
    if(pressed_age && (run_support!=NONE || coyote)){
        vy=-48;run_support=NONE;coyote=0;pressed_age=0;air=0;run_noise(0x22,0x52);
    }
    if(pressed_age)--pressed_age;
    if(coyote)--coyote;
    if(run_support==NONE){
        int16_t old=foot_y;
        if(!(keys&J_A) && air>=3 && vy < -12)vy=-12;
        foot_y+=vy;
        if(vy>=0){
            uint8_t found=NONE;
            int16_t hit=32767;
            for(uint8_t i=lo;i<hi;++i)try_landing(i,old,&hit,&found);
            for(uint8_t j=0;j<course->extras;++j)try_landing(EXTRA+j,old,&hit,&found);
            if(found!=NONE){
                run_support=found;foot_y=hit;vy=0;air=0;
                const Rock *r=rock(found);
                if(r->kind==CRUMBLE && !crack_time[found]){crack_time[found]=1;run_noise(0x55,0x73);}
                else run_noise(0x44,0x52);
                if(r->kind==THRESHOLD){finish();return;}
                if(found<EXTRA){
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
        }
        if(run_support==NONE){++air;if(vy<80)vy+=2;}
    }
    cursor();
    int16_t gap=(int16_t)run_gap+((int16_t)run_x-(int16_t)before)*16-(finale?15:13);
    run_gap=gap>92*16?92*16:gap>0?gap:0;
    ++run_elapsed;
    if(foot_y>=152*16)miss(FALL);
    else if(storm_contact)miss(OVERTAKEN);
}
static void score(void){
    if(run_state==RETRY)return;
    uint8_t voice;
    if(run_state==CLEAR)voice=finale?TAPE_FINAL_GATE:TAPE_FALSE_LIGHT;
    else if(finale)voice=sector>=3?TAPE_FINAL_LIFT:sector>=1?TAPE_FINAL_ANSWER:TAPE_FINAL;
    else voice=sector>=3?TAPE_FIRST_REACH:sector>=1?TAPE_FIRST_ANSWER:TAPE_FIRST;
    tape_music_tick(voice);
    if(noise_hold)--noise_hold;
    else if(run_state==CHASING && run_gap<40*16 && !(age&31))grit(0x65,0x53);
}
static uint8_t play(const Course *selected,uint8_t recap,uint8_t tape){
    course=selected;finale=selected==&last;
    run_state=SNOW_BALL;
    if(recap==1)piggy_release_recap();
    if(!tape)tape_music_begin();
    noise_hold=0;
    checkpoint=0;
    if(course_assist && campaign_resume && !dev_mode && recap!=2){
        uint8_t n=course_get_anchor(finale?FINAL_RUN_TRACK:FIRST_RUN_TRACK);
        if(n && n<=(course_assist==MODE_EASY?4:1))checkpoint=course->checkpoints[course_assist==MODE_MEDIUM?4:n-1];
    }
    restart(recap==2);
    uint8_t previous=joypad();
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
            if(newly&J_START){run_state=CHASING;HIDE_WIN;action_start();}
            vsync();continue;
        }
        ++age;
        if(run_state==CHASING){
            if(newly&J_START){
                action_end();pressed_age=0;run_state=RUN_PAUSE;silence();field_card(FIELD_PAUSE,"r RUN  a JUMP","s RESUME  b TITLE");vsync();continue;
            }
            motion(keys,newly);
        }else if(run_state==RETRY){
            if(newly&J_B){run_state=OUTSIDE;tape_music_end();return FIRST_RUN_EXIT;}
            if(newly&J_A){
                tape_music_begin();noise_hold=0;restart(0);previous=joypad();continue;
            }
        }else if(run_state==CLEAR){
            ++run_phase;
            if(clear_walk<20 && (clear_walk || (newly&J_A))){
                if(!clear_walk)field_dismiss();
                ++clear_walk;++run_x;++stride;
                if(clear_walk==20){age=0;field_prompt(FIELD_MAX,finale?"LUCAS?":"I MADE IT.","");}
            }else if(clear_walk==20 && (newly&J_A)){
                field_dismiss();
                run_state=STORY;if(!finale)tape_music_end();return FIRST_RUN_OPENING_REACHED;
            }
        }
        score();render();
    }
}
uint8_t first_run_play(uint8_t intro) BANKED{return play(&first,intro,0);}
uint8_t final_run_play(void) BANKED{return play(&last,0,0);}
uint8_t final_run_coda(void) BANKED{return play(&last,2,0);}
uint8_t final_run_play_from_tape(void) BANKED{return play(&last,0,1);}
