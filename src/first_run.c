#pragma bank 111
#include "first_run.h"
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
    uint8_t count,extras;
    uint8_t sectors[5], checkpoints[2];
} Course;
static const Course first={first_steps,first_shelves,COUNT(first_steps),COUNT(first_shelves),
    {0,7,14,21,29},{13,24}};
static const Course last={last_steps,last_shelves,COUNT(last_steps),COUNT(last_shelves),
    {0,8,16,25,34},{15,28}};
static const Course *course;
uint8_t finale;
volatile uint8_t run_state,run_fail,run_support,run_step;
volatile uint16_t run_x,run_gap,run_elapsed;
uint16_t view_x,left_col;
static int16_t foot_y;
static int8_t vx,vy;
static uint8_t fraction,pressed_age,air,stride,age,checkpoint,front,sector,previous_sector;
static uint8_t crack_time[COUNT(last_steps)];
uint8_t run_phase;
static uint8_t clear_walk,gate_upload;
static int16_t edge_col;
static const uint16_t inks[2][8][4]={
  { /* Twilight over the school: plum clouds, warm brick, cool shadow. */
    {RGB(10,6,14),RGB(16,9,17),RGB(24,14,17),RGB(30,22,21)},
    {RGB(7,6,13),RGB(11,9,16),RGB(17,13,20),RGB(22,16,21)},
    {RGB(6,4,12),RGB(14,4,12),RGB(24,6,13),RGB(30,16,16)},
    {RGB(5,5,11),RGB(10,10,16),RGB(17,17,22),RGB(30,27,21)},
    {RGB(5,5,11),RGB(6,15,19),RGB(13,23,25),RGB(25,31,28)},
    {RGB(5,5,11),RGB(15,10,14),RGB(24,16,14),RGB(31,24,14)},
    {RGB(6,5,12),RGB(15,12,19),RGB(26,21,20),RGB(31,30,25)},
    {RGB(4,4,9),RGB(9,7,14),RGB(17,14,21),RGB(31,29,24)}
  },{
    /* The cassette return has a hot vermilion sky and black basalt. */
    {RGB(14,3,6),RGB(21,4,8),RGB(29,9,8),RGB(31,20,13)},
    {RGB(9,3,8),RGB(14,5,9),RGB(21,9,11),RGB(25,12,12)},
    {RGB(7,3,9),RGB(17,2,7),RGB(29,6,9),RGB(31,18,12)},
    {RGB(6,3,8),RGB(13,6,10),RGB(23,12,13),RGB(31,24,19)},
    {RGB(6,3,8),RGB(7,14,18),RGB(14,23,23),RGB(27,31,27)},
    {RGB(6,3,8),RGB(16,6,9),RGB(27,12,10),RGB(31,23,12)},
    {RGB(5,3,8),RGB(12,12,17),RGB(22,23,25),RGB(31,30,26)},
    {RGB(5,3,8),RGB(13,6,10),RGB(20,10,14),RGB(31,29,24)}
  }
};
static const char *const places[2][5]={
    {"SCHOOLYARD","ROOFTOPS","WATER TOWER","THE QUARRY","THE OPENING"},
    {"MINE MOUTH","BROKEN BRIDGE","CLOCK TOWER","SPLIT RIDGE","HOSPITAL LIGHT"}
};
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
static void caption(const char *s){line(0,s);move_win(7,136);SHOW_WIN;}
static void status(void){
    if(front==0)caption("RIGHT RUN  A JUMP");
    else caption(places[finale][sector]);
}
static void enqueue(uint16_t col,uint8_t y,uint8_t tile,uint8_t attr){
    MapWrite *w=mind_map_writes+mind_map_count++;
    uint16_t addr=0x9800u+(col&31)+((uint16_t)y<<5);
    w->lo=addr;w->hi=addr>>8;w->tile=tile;w->attr=attr;
}
static uint8_t crumble_tile(uint8_t column,uint8_t age){
    if(age>=24)return column&1?CRACK_OPEN_R:CRACK_OPEN_L;
    if(age>=12)return column&1?CRACK_SPLIT_R:CRACK_SPLIT_L;
    return column&1?CRACK_FINE_R:CRACK_FINE_L;
}
/* Both the initial fill and scrolling take their geometry from these spans. */
static void paint_rock(uint8_t *p,const Rock *r,uint16_t col,uint8_t i){
    uint16_t x=col<<3;
    if(r->kind==MOVER || gone(i) || x<r->x || x>=r->x+r->width)return;
    uint8_t y=r->y>>3;
    uint8_t tile=x==r->x?ROCK_L:x+8==r->x+r->width?ROCK_R:ROCK_TOP;
    uint8_t ink=3;
    if(r->kind==CRUMBLE){
        tile=crumble_tile((x-r->x)>>3,crack_time[i]);
        ink=5;
    }
    else if(r->kind==THRESHOLD){tile=PORTAL_FLOOR;ink=6;}
    p[2*y]=tile; p[2*y+1]=ink;
    if(y<16 && r->kind!=CRUMBLE){
        uint8_t offset=(x-r->x)>>3;
        uint8_t tail=(r->x+r->width-8-x)>>3;
        uint8_t edge=offset<tail?offset:tail;
        uint8_t column=(col+(r->x>>6))&7;
        if(edge){
            uint8_t depth=(y<14)?4:(18-y);
            for(uint8_t row=0;row<depth;++row){
                p[(y+row)*2]=cliff_cells[row*8+column];p[(y+row)*2+1]=ink;
            }
        }else{
            p[2*y+2]=offset?ROCK_RIGHT_FACE:ROCK_LEFT_FACE;p[2*y+3]=ink;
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
static void column(uint16_t col,uint8_t queued){
    uint8_t p[36];
    uint8_t s=sector;
    uint16_t x=col<<3;
    while(s<4 && x>=course->rocks[course->sectors[s+1]].x)++s;
    while(s && x<course->rocks[course->sectors[s]].x)--s;
    int16_t door=(int16_t)col-(int16_t)(course->rocks[course->count-1].x>>3)+2;
    if(finale)storm_last_column(col,s,(door>=0 && door<11)?door:255,p);
    else storm_first_column(col,s,(door>=0 && door<11)?door:255,p);
    rock_overlay(p,col);
    for(uint8_t y=0;y<18;++y){
        if((int16_t)col<=edge_col && y<10){
            p[2*y]=(int16_t)col==edge_col?STORM_EDGE:STORM_BODY;p[2*y+1]=2;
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
    const uint8_t *cells=moving_cells+(x&7)*10;
    for(uint8_t row=0;row<2;++row){
        if(was!=start){uint16_t stale=was<start?was:was+4;
            if(visible(stale))enqueue(stale,y+row,VOID_TILE,3);}
        for(uint8_t j=0;j<5;++j){
            uint8_t tile=*cells++;
            if(visible(start+j))enqueue(start+j,y+row,tile,4);
        }
    }
}
static void animated(uint8_t i){
    const Rock *r=rock(i);
    if(r->kind==MOVER){moving_strip(r);return;}
    if(r->kind!=CRUMBLE || !crack_time[i])return;
    uint8_t t=crack_time[i];
    if(t!=12 && t!=24 && t!=37)return;
    uint8_t width=r->width>>3;
    for(uint8_t j=0;j<width;++j){
        uint16_t col=(r->x>>3)+j;
        if(visible(col))enqueue(col,r->y>>3,t==37?VOID_TILE:crumble_tile(j,t),
                                t==37?3:5);
    }
}
static void render(void){
    view_x=cam();
    uint16_t next=view_x>>3;
    uint8_t redraw=left_col!=next;
    uint16_t exposed=next<left_col?next:next+21;
    left_col=next;
    int16_t edge=((int16_t)run_x-(int16_t)(run_gap>>4))>>3;
    if(run_state==CLEAR)edge=edge_col-1;
    if(redraw)column(exposed,1);
    uint8_t lo=front>2?front-2:0;
    for(uint8_t i=lo;i<course->count && course->rocks[i].x<view_x+194;++i)animated(i);
    for(uint8_t i=0;i<course->extras;++i)if(course->shelves[i].kind==MOVER)animated(EXTRA+i);
    /* Repaint the edge on alternate ticks. It is well behind any destination. */
    if(edge!=edge_col && !(run_phase&1) && mind_map_count<=PATCH_LIMIT-20){
        int16_t old=edge_col;
        edge_col+=edge>edge_col?1:-1;
        if(old>=0 && visible(old)){
            if(old<edge_col){
                for(uint8_t y=0;y<10;y++)enqueue(old,y,STORM_BODY,2);
            }else{
                uint8_t p[36];
                if(finale)storm_last_column(old,sector,255,p);else storm_first_column(old,sector,255,p);
                for(uint8_t y=0;y<10;y++)enqueue(old,y,p[2*y],p[2*y+1]);
            }
        }
        if(edge_col>=0 && visible(edge_col))for(uint8_t y=0;y<10;y++)enqueue(edge_col,y,STORM_EDGE,2);
    }
    uint8_t pose=run_support==NONE ? (vy < -10 ? 21 : vy<10 ? 22 : 23)
                : vx || (clear_walk && clear_walk<20) ? 12+((stride>>2)%7) : ((age>>4)&3);
    if(run_state==RETRY && run_fail==OVERTAKEN)pose=40;
    uint8_t feet=foot_y<0?0:(foot_y>>4)>168?168:foot_y>>4;
    uint8_t shake=run_support<EXTRA && crack_time[run_support] && (crack_time[run_support]&4);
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
    run_gap=84u*16;run_elapsed=0;run_fail=0;
    memset(crack_time,0,sizeof(crack_time));
    cursor();previous_sector=sector;
    view_x=cam();left_col=view_x>>3;
    edge_col=((int16_t)run_x-(int16_t)(run_gap>>4))>>3;
    if(finale)storm_last_tiles();else storm_first_tiles();
    gate_upload=0;
    if(finale && sector>=3)while(storm_last_gate_tile(gate_upload++)){}
    font_load();set_sprite_palette(0,8,pal);set_bkg_palette(0,8,(const uint16_t*)inks[finale]);
    for(uint8_t i=0;i<22;i++)column(left_col+i,0);
    SCX_REG=view_x;run_state=coda?CLEAR:CHASING;
    if(coda)caption(finale?"LUCAS / MAX?":"THE LIGHT IS HERE");else status();
    SHOW_BKG;DISPLAY_ON;
    render();SHOW_SPRITES;
}
/* Keep footsteps and the warning distinct even when they share a frame. */
static uint8_t noise_hold;
static void run_noise(uint8_t tone,uint8_t volume){
    grit(tone,volume);
    noise_hold=8;
}
static void miss(uint8_t why){
    run_state=RETRY;run_fail=why;age=0;
    caption(why==FALL?"FELL / A RETRY":"STORM / A RETRY");
    silence();run_noise(0x67,0x94);
}
static void finish(void){
    save_track_clear(finale?FINAL_RUN_TRACK:FIRST_RUN_TRACK);
    run_state=CLEAR;run_fail=0;age=0;clear_walk=0;
    vx=0;run_noise(0x34,0x52);
    caption(finale?"LUCAS / MAX?":"THE LIGHT IS HERE");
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
    for(uint8_t i=lo;i<hi;++i)if(crack_time[i] && crack_time[i]<38)++crack_time[i];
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
                    if(course_assist && found>checkpoint &&
                       (found==course->checkpoints[0] || found==course->checkpoints[1])){
                        checkpoint=found;
                        course_save_anchor(finale?FINAL_RUN_TRACK:FIRST_RUN_TRACK,1+(found==course->checkpoints[1]));
                    }
                }
            }
        }
        if(run_support==NONE){++air;if(vy<80)vy+=2;}
    }
    cursor();
    if(finale && sector>=3 && gate_upload!=255){
        if(!storm_last_gate_tile(gate_upload++))gate_upload=255;
    }
    if((!before || front==1 || sector!=previous_sector) && previous_sector!=255){
        if(front!=0 && (sector!=previous_sector || before<course->rocks[1].x)){
            status();previous_sector=sector;
        }
    }
    int16_t gap=(int16_t)run_gap+((int16_t)run_x-(int16_t)before)*16-(finale?15:13);
    run_gap=gap>92*16?92*16:gap>0?gap:0;
    ++run_elapsed;
    if(foot_y>=152*16)miss(FALL);
    else if(run_gap<=7*16)miss(OVERTAKEN);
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
        if(n && n<=2)checkpoint=course->checkpoints[n-1];
    }
    restart(recap==2);
    uint8_t previous=joypad();
    for(;;){
        uint8_t keys=joypad(),newly=keys&~previous;previous=keys;
        if(run_state==RUN_PAUSE){
            if(newly&J_B){
                run_state=OUTSIDE;tape_music_end();
                return FIRST_RUN_EXIT;
            }
            if(newly&J_START){run_state=CHASING;status();}
            vsync();continue;
        }
        ++age;
        if(run_state==CHASING){
            if(newly&J_START){
                run_state=RUN_PAUSE;silence();caption("START RESUME  B EXIT");vsync();continue;
            }
            motion(keys,newly);
        }else if(run_state==RETRY){
            if(age>=30 || (age>=6 && (newly&J_A))){
                tape_music_begin();noise_hold=0;restart(0);previous=joypad();continue;
            }
        }else if(run_state==CLEAR){
            ++run_phase;
            if(clear_walk<20 && ((keys&J_RIGHT) || age>26)){
                ++clear_walk;++run_x;++stride;
                if(clear_walk==20){age=0;caption(finale?"MAX / LUCAS?":"MAX / I MADE IT");}
            }
            if(clear_walk==20 && (age>=72 || (age>28 && (newly&(J_A|J_START))))){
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
