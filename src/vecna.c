#pragma bank 107
#include "vecna.h"
#include "mind_boards.h"
#include "campaign.h"
#include <string.h>

enum { UPPER=64,LOWER=112,PIN=60,FAR_LIP=104 };
uint8_t vecna_room,vecna_progress,vecna_stop,vecna_x,vecna_y,vecna_holly_x;
static uint8_t partner_y,partner_pose,partner_left,last_keys,walk,climbing,readout;
static uint8_t entrance_lowered;
static uint8_t tail_x[20],tail_y[20],tail_pose[20],tail_face[20],trail;
static const char *const names[]={"CAVE MOUTH","TRESTLE FORK","ORE GALLERY","HAUL GALLERY","THE TIPPLE","RAIL CROSSING","DRUM PLATFORM","THE LOST SHAFT"};
typedef struct {uint8_t room,port;} Passage;
static const Passage passages[MINE_ROOMS][3]={
    {{PIT_MOUTH,0},{TRESTLE,TOP_NEAR},{PIT_MOUTH,0}},
    {{PIT_MOUTH,TOP_FAR},{ORE,TOP_NEAR},{HAUL,TOP_NEAR}},
    {{TRESTLE,TOP_FAR},{TIPPLE,TOP_NEAR},{0,0}},
    {{TRESTLE,FOOT_PORT},{CROSSING,FOOT_PORT},{0,0}},
    {{ORE,TOP_FAR},{DRUM,FOOT_PORT},{CROSSING,TOP_NEAR}},
    {{TIPPLE,FOOT_PORT},{DRUM,TOP_NEAR},{HAUL,TOP_FAR}},
    {{CROSSING,TOP_FAR},{DEEP_SHAFT,TOP_NEAR},{TIPPLE,TOP_FAR}},
    {{DRUM,TOP_FAR},{0,0},{0,0}}
};
static uint8_t hinge(void){
    switch(vecna_room){case TRESTLE:return 1;case TIPPLE:return 2;case CROSSING:return 4;case DRUM:return 8;default:return 0;}
}
/* The entrance deck is only a teaching prop. Its three safe resume positions
   fit the existing port field, leaving the four saved network hinges alone. */
static uint8_t has_deck(void){return vecna_room==PIT_MOUTH||hinge();}
static uint8_t flat(void){
    if(vecna_room==PIT_MOUTH)return !entrance_lowered;
    return !!((vecna_progress^3)&hinge());
}
static uint8_t wheel_down(void){return vecna_room==CROSSING||vecna_room==DRUM;}
static uint8_t near(uint8_t a,uint8_t b,uint8_t range){return a+range>=b && b+range>=a;}
static uint8_t at_wheel(void){
    return has_deck()&&vecna_y==(wheel_down()?LOWER:UPPER)&&near(vecna_x,wheel_down()?84:43,10);
}
static uint8_t rung(void){
    return near(vecna_x,PIN,7)&&(vecna_room==DEEP_SHAFT||(has_deck()&&!flat()));
}
static void say(uint8_t force){
    enum { WHEEL, RUNG_TOP, RUNG_FOOT, CAVE_TOP, CAVE_FOOT, GAP, SHAFT, NORMAL_ROOM };
    uint8_t next=NORMAL_ROOM;
    if(at_wheel())next=WHEEL;
    else if(rung())next=vecna_y==LOWER?RUNG_FOOT:RUNG_TOP;
    else if(vecna_room==PIT_MOUTH)next=vecna_y==UPPER?CAVE_TOP:CAVE_FOOT;
    else if(wheel_down()&&!flat()&&vecna_y==UPPER&&near(vecna_x,FAR_LIP+2,12))next=GAP;
    else if(vecna_room==DEEP_SHAFT)next=SHAFT;
    if(!force&&readout==next)return;
    readout=next;
    line(0,names[vecna_room]);
    switch(next){
        case WHEEL:line(1,flat()?"A  LOWER INTO LADDER":"A  RAISE INTO BRIDGE");break;
        case RUNG_TOP:line(1,"DOWN  CLIMB LADDER");break;
        case RUNG_FOOT:line(1,"UP  CLIMB LADDER");break;
        case CAVE_TOP:line(0,"HOLLY: TUNNEL BELOW");line(1,"FIND THE LOST SHAFT");break;
        case CAVE_FOOT:line(1,"MINE FORK AHEAD  >");break;
        case GAP:line(1,"THE WINCH IS BELOW");break;
        case SHAFT:line(1,"THE TRACK ENDS HERE");break;
        default:line(1,"SELECT  MINE MAP");
    }
}
void vecna_load_holly(void) BANKED {
    set_sprite_data(HOLLY_TILE,HOLLY_TILES,holly_tiles);
    memcpy(holly_props,holly_attrs,HOLLY_TILES);
}
static void partner(void){
    uint8_t tile=partner_pose*HOLLY_PARTS,slot=HOLLY_OAM;
    for(uint8_t row=0;row<3;++row)for(uint8_t col=0;col<2;++col,++slot,++tile){
        move_sprite(slot,vecna_holly_x+(partner_left?1-col:col)*8,partner_y-8+row*8);
        set_sprite_tile(slot,HOLLY_TILE+tile);set_sprite_prop(slot,holly_props[tile]|(partner_left?S_FLIPX:0));
    }
}
static void reset_tail(uint8_t holly_x){
    vecna_holly_x=holly_x;partner_y=vecna_y;
    partner_left=mind_face;partner_pose=H_IDLE;trail=0;
    /* Seed a line of real positions along the entrance so a companion who
       arrived just behind Max walks forward instead of jumping to her trail. */
    for(uint8_t i=0;i<sizeof(tail_x);++i)
        tail_x[i]=holly_x+((int16_t)vecna_x-holly_x)*i/(int16_t)sizeof(tail_x);
    memset(tail_y,vecna_y,sizeof(tail_y));memset(tail_pose,H_IDLE,sizeof(tail_pose));
    memset(tail_face,mind_face,sizeof(tail_face));
}
static void draw(uint8_t moving){
    uint8_t pose=(walk>>4)&3;
    if(moving){
        vecna_holly_x=tail_x[trail];partner_y=tail_y[trail];partner_pose=tail_pose[trail];partner_left=tail_face[trail];
        tail_x[trail]=vecna_x;tail_y[trail]=vecna_y;tail_face[trail]=mind_face;
        tail_pose[trail]=climbing?((vecna_y&4)?H_CLIMB_ALT:H_CLIMB):holly_walk_pose(walk);
        if(++trail==sizeof(tail_x))trail=0;
        pose=climbing?((vecna_y&4)?38:36):4+((walk>>2)&7);
        ++walk;
    }else if(!climbing)partner_pose=H_IDLE;
    if(climbing)pose=(vecna_y&4)?38:36;
    say(0);DISABLE_OAM_DMA;partner();draw_max(pose,vecna_x,vecna_y,0);
}
static uint8_t badge(uint8_t room,uint8_t port){
    const Passage *p=&passages[room][port];
    if(room==DEEP_SHAFT||p->room==DEEP_SHAFT)return T_BOULDER;
    if(room==HAUL||p->room==HAUL||room==CROSSING&&port==TOP_FAR||room==DRUM&&port==TOP_NEAR)return T_RAIL;
    if(room==DRUM||p->room==DRUM)return T_DRUM;
    if(room==ORE||p->room==ORE)return T_BIN;
    if(room==TIPPLE||p->room==TIPPLE)return T_CHAIN;
    return T_ARCH_L;
}
static void tile(uint8_t x,uint8_t y,uint8_t angle){
    uint8_t deep=vecna_room==DEEP_SHAFT;
    uint8_t t=T_DARK,ink=0;
    if(y<2 || x==0||x==19){t=((x*7+y*3)&3)?T_ROCK:T_STONE;ink=vecna_room>=TIPPLE?2:0;}
    if(y==2&&x%3==(vecna_room&1)){t=T_TOOTH;ink=vecna_room>=TIPPLE?2:0;}
    /* Small near-black facets leave the upper trestle and moving ladder in silhouette. */
    if((x*11+y*7+vecna_room*3)%17<4 && y>=3 && y<14){t=T_STONE;ink=0;}
    if(y==1&&x>=2&&x<=17){t=T_BEAM;ink=3;}
    if((x==3||x==16)&&y>1&&y<14){t=T_POST;ink=1;}
    if(y==2&&x>4&&x<15){t=T_CABLE;ink=1;}
    if(vecna_room>=TIPPLE && (x+y*3)%19==0){t=T_VEIN;ink=6;}
    if(y==3&&(x==4||x==12)){t=T_BULB;ink=5;}
    if((vecna_room==ORE||vecna_room==TIPPLE)&&y==5&&x>=9&&x<=13){t=T_BIN;ink=3;}
    if(vecna_room==DRUM&&x>=12&&x<=14&&y==4){t=T_DRUM;ink=3;}
    if(vecna_room==HAUL&&x>=2&&x<=6&&y==5){t=x==2?T_ARCH_L:x==6?T_ARCH_R:T_DARK;ink=3;}
    if(vecna_room==HAUL && x>=3&&x<=5&&(y==6||y==7)){
        t=y==6 && (!(vecna_progress&1)||x==3)?T_PLANK:x==3 && (vecna_progress&1)?T_STAIR:T_DARK;ink=4;
    }
    if(has_deck()||deep){
        if(y==8&&(x<=7||(!deep&&x>=13))){t=T_RAIL;ink=3;}
        if(y>=14&&x>=7){t=y==14?T_RAIL:T_GROUND;ink=3;}
        if(x==7&&y==8){t=T_PIVOT;ink=5;}
        if(angle==0 && has_deck() && y==8&&x>=8&&x<=12){t=T_PLANK;ink=5;}
        if(angle==1&&x>=8&&x<=11 && y==8+(x-7)/2){t=T_PLANK;ink=5;}
        if(angle==2&&x>=7&&x<=10 && y==8+(x-7)){t=T_PLANK;ink=5;}
        if(angle==3 && x==7&&y>8&&y<14){t=T_STAIR;ink=5;}
        if(has_deck()){
            uint8_t wx=wheel_down()?10:4,wy=wheel_down()?12:6;
            if(x>=wx&&x<=wx+1&&y>=wy&&y<=wy+1){t=T_WHEEL_UL+((y-wy)*2)+(x-wx);ink=5;}
            if(x==wx&&y>2&&y<wy){t=T_CHAIN;ink=3;}
        }
        if(vecna_room!=PIT_MOUTH&&y>=6&&y<=7&&x<=1){t=x?badge(vecna_room,TOP_NEAR):T_DARK;ink=4;}
        if(!deep&&vecna_room!=PIT_MOUTH&&y>=6&&y<=7&&x>=18){t=x==18?badge(vecna_room,TOP_FAR):T_DARK;ink=4;}
        if(!deep&&y>=12&&y<=13&&x>=18){t=x==18?badge(vecna_room,FOOT_PORT):T_DARK;ink=4;}
        if(vecna_room==PIT_MOUTH&&x>=13&&y>=5&&y<=8){t=T_ROCK;ink=3;}
        if(deep&&x>=16&&y>=11&&y<14){t=T_BOULDER;ink=2;}
    }else{
        if(y>=14){t=y==14?T_RAIL:T_GROUND;ink=3;}
        if(y==12&&(x<2||x>=18)){t=x==1?badge(vecna_room,TOP_NEAR):x==18?badge(vecna_room,TOP_FAR):T_DARK;ink=4;}
    }
    puzzle_tile(x,y,t,ink);
}
/* Room signs and the plan use the same short station names. */
static const char *const station[]={"CAVE","FORK","ORE","HAUL","TIPPLE","CROSS","DRUM","SHAFT"};
static void sign(uint8_t port,uint8_t y){
    const char *s=station[passages[vecna_room][port].room];
    uint8_t x=port==TOP_NEAR?1:19-strlen(s);
    while(*s)puzzle_tile(x++,y,font_id(*s++),12);
}
static void background(void){
    uint8_t angle=flat()&&vecna_room!=DEEP_SHAFT?0:3;
    puzzle_scene(1);vecna_load_holly();
    for(uint8_t y=0;y<16;++y)for(uint8_t x=0;x<20;++x)tile(x,y,angle);
    if(vecna_room==PIT_MOUTH)sign(TOP_FAR,10);
    else if(vecna_room!=DEEP_SHAFT){
        uint8_t y=hinge()?4:10;
        sign(TOP_NEAR,y);sign(TOP_FAR,y);
        if(hinge())sign(FOOT_PORT,10);
    }
    puzzle_flush();
}
static void checkpoint(uint8_t port){
    vecna_stop=port;save_vecna(vecna_room,vecna_progress,port);
}
static void enter(uint8_t room,uint8_t port){
    vecna_room=room;vecna_stop=port;climbing=walk=0;
    vecna_x=port==TOP_NEAR?30:130;
    vecna_y=hinge()||room==DEEP_SHAFT?(port==FOOT_PORT?LOWER:UPPER):LOWER;
    if(room==PIT_MOUTH){
        entrance_lowered=port!=TOP_NEAR;
        vecna_y=port==TOP_FAR?LOWER:UPPER;
        if(port==FOOT_PORT)vecna_x=43;
        if(port==TOP_NEAR)vecna_x=20;
    }
    if(room==DEEP_SHAFT&&port==FOOT_PORT)vecna_x=81;
    mind_face=port!=TOP_NEAR && !(room==PIT_MOUTH&&port==FOOT_PORT);reset_tail(mind_face?vecna_x+20:vecna_x>=28?vecna_x-20:8);
    background();say(1);draw(0);puzzle_show(1);
    checkpoint(port);last_keys=joypad();
}
static void cross(uint8_t port){
    const Passage *p=&passages[vecna_room][port];enter(p->room,p->port);
}
static void pivot(void){
    uint8_t previous=flat();
    /* Both operators stand on rock while the crossbar swings. */
    if(!wheel_down() && partner_y==UPPER && vecna_holly_x>PIN-6){
        while(vecna_holly_x>PIN-10){
            --vecna_holly_x;partner_left=1;partner_pose=holly_walk_pose(vecna_holly_x);
            DISABLE_OAM_DMA;partner();draw_max(32,vecna_x,vecna_y,0);
        }
        reset_tail(vecna_holly_x);
    }
    for(uint8_t stage=1;stage<=3;++stage){
        uint8_t angle=previous?stage:3-stage;
        for(uint8_t y=8;y<14;++y)for(uint8_t x=7;x<=12;++x)tile(x,y,angle);
        puzzle_flush();draw(0);for(uint8_t hold=0;hold<5;++hold)vsync();
    }
    if(vecna_room==PIT_MOUTH){
        entrance_lowered^=1;checkpoint(entrance_lowered?FOOT_PORT:TOP_NEAR);
    }else{
        vecna_progress^=hinge();checkpoint(wheel_down()?FOOT_PORT:TOP_NEAR);
    }
    grit(0x45,0x82);say(1);
}
/* Use the existing window tilemap for a map overlay. The room and its
   actors stay resident, so closing the map always returns to the same step. */
static void map_text(uint8_t x,uint8_t y,uint8_t ink,const char *text){
    uint8_t ids[20],length=0;
    while(*text)ids[length++]=font_id(*text++);
    VBK_REG=1;fill_win_rect(x,y,length,1,ink|8);
    VBK_REG=0;set_win_tiles(x,y,length,1,ids);
}
typedef struct { uint8_t x,y,w,h; } MapRail;
static const MapRail rails[]={
    {4,4,5,1},{8,2,1,5},{8,2,12,1},{15,2,1,7},
    {8,6,8,1},{19,2,1,7},{15,8,5,1},{15,8,1,3}
};
static const uint8_t station_x[]={1,7,7,5,13,12,13,13};
static const uint8_t station_y[]={4,4,2,6,2,6,8,10};
static void mine_map(void){
    vsync();HIDE_WIN;HIDE_SPRITES;
    VBK_REG=1;fill_win_rect(0,0,20,18,15);
    VBK_REG=0;fill_win_rect(0,0,20,18,208);
    map_text(3,0,7,"MINE RAIL MAP");
    for(uint8_t i=0;i<sizeof(rails)/sizeof(rails[0]);++i){
        const MapRail *r=rails+i;
        VBK_REG=1;fill_win_rect(r->x,r->y,r->w,r->h,4);
        VBK_REG=0;fill_win_rect(r->x,r->y,r->w,r->h,r->w==1?T_RAY_V:T_RAY_H);
    }
    for(uint8_t i=0;i<MINE_ROOMS;++i){
        uint8_t here=i==vecna_room;
        map_text(station_x[i],station_y[i],here?5:7,station[i]);
        if(here)map_text(station_x[i]-1,station_y[i],5,">");
    }
    /* The branch from Haul enters Cross underneath. The outer track from
       Tipple reaches Drum underneath. Neither is a walk-through shortcut. */
    map_text(10,6,5,"W");
    map_text(18,8,5,"W");
    map_text(0,11,5,"W  WINCH BELOW");
    map_text(0,12,7,"CROSS:");
    map_text(6,12,5,(vecna_progress&4)?"BRIDGE":"LADDER");
    map_text(0,13,7,"DRUM:");
    map_text(6,13,5,(vecna_progress&8)?"BRIDGE":"LADDER");
    map_text(0,14,4,"RAISE BOTH BRIDGES");
    map_text(0,15,4,"THEN CROSS ON TOP.");
    map_text(0,17,7,"> YOU     B TO CLOSE");
    move_win(7,0);SHOW_WIN;
    uint8_t last=joypad(),key;
    do{vsync();key=joypad();if((key&~last)&(J_B|J_SELECT))break;last=key;}while(1);
    HIDE_WIN;VBK_REG=1;fill_win_rect(0,0,20,2,15);VBK_REG=0;
    move_win(7,128);say(1);SHOW_WIN;SHOW_SPRITES;last_keys=key;
}
void vecna_draw_threshold(void) BANKED {
    chapter_state=12;vecna_room=DEEP_SHAFT;vecna_x=123;vecna_y=LOWER;
    mind_face=0;climbing=0;reset_tail(102);background();say(1);draw(0);puzzle_show(1);
}
uint8_t vecna_play(uint8_t resume) BANKED {
    chapter_state=12;silence();const SaveGame *s=saves+active_slot;
    uint8_t room=resume?s->vecna_room:PIT_MOUTH,port=resume?s->vecna_stop:TOP_NEAR;
    vecna_progress=resume?s->vecna_progress:0;
    if(room>=MINE_ROOMS||port>FOOT_PORT){room=PIT_MOUTH;port=TOP_NEAR;vecna_progress=0;}
    enter(room,port);
    for(;;){
        uint8_t k=joypad(),e=k&~last_keys;last_keys=k;
        if(e&J_SELECT){mine_map();continue;}
        if(e&J_START){
            line(0,"START  RESUME");line(1,"B  BACK TO TITLE");
            do{vsync();k=joypad();e=k&~last_keys;last_keys=k;}while(!(e&(J_START|J_B)));
            if(e&J_B)return VECNA_TITLE;
            say(1);continue;
        }
        if((e&J_A)&&at_wheel()){pivot();continue;}
        if((climbing||rung()) && (((k&J_DOWN)&&vecna_y<LOWER)||((k&J_UP)&&vecna_y>UPPER))){
            vecna_x=PIN;vecna_y+=(k&J_DOWN)?1:-1;climbing=1;mind_face=0;
            draw(1);
            if(vecna_y==UPPER||vecna_y==LOWER){
                climbing=0;
                if(vecna_room==PIT_MOUTH)checkpoint(vecna_y==UPPER?FOOT_PORT:TOP_FAR);
                else checkpoint(vecna_y==UPPER?TOP_NEAR:FOOT_PORT);
            }
            continue;
        }
        uint8_t moved=0;
        if(!climbing&&(k&(J_LEFT|J_RIGHT))){
            int8_t dx=k&J_RIGHT?1:-1;uint8_t nx=vecna_x+dx;mind_face=dx<0;
            if(dx<0&&nx<=6&&vecna_room!=PIT_MOUTH && (!hinge()||vecna_y==UPPER)){
                cross(TOP_NEAR);continue;
            }
            if(dx>0&&nx>=153 && vecna_room!=DEEP_SHAFT){
                cross(hinge()&&vecna_y==LOWER?FOOT_PORT:TOP_FAR);continue;
            }
            uint8_t blocked=nx<6||nx>153;
            if(vecna_room==PIT_MOUTH&&vecna_y==UPPER&&nx>FAR_LIP-3)blocked=1;
            if(has_deck()||vecna_room==DEEP_SHAFT){
                if(vecna_y==UPPER&&(!flat()||vecna_room==DEEP_SHAFT)&&nx>PIN+2&&nx<FAR_LIP+2)blocked=1;
                if(vecna_y==LOWER&&nx<PIN-4)blocked=1;
            }
            if(!blocked){
                vecna_x=nx;moved=1;
                if(hinge()&&vecna_y==UPPER&&flat() && (nx==PIN||nx==FAR_LIP+6))checkpoint(nx==PIN?TOP_NEAR:TOP_FAR);
                if(vecna_room==DEEP_SHAFT&&vecna_y==LOWER&&nx>=123){
                    draw(1);save_track_clear(VECNA_TRACK);return VECNA_THRESHOLD;
                }
            }
        }
        draw(moved);
    }
}
