#pragma bank 201
#include "mind_boards.h"
#include "campaign.h"
#include <string.h>

/* A board stores geometric optical pieces, never a solution or sequence. Coordinates
   are native screen tiles. A requirement is a caught receiver bit on that floor. */
typedef struct {uint8_t x,y,requires;} Stand;
typedef struct {uint8_t x,y,bit;} Target;
typedef struct {
    uint8_t lamp_x,lamp_y,direction,nstands,ntargets,initial;
    Stand stand[5];
    Target target[3];
} Board;
static const Board boards[BOARD_COUNT]={
    {10,7,3,1,1,0,{{10,11,0}},{{16,11,4}}},
    {4,8,0,3,2,1,{{8,8,0},{8,5,0},{8,11,0}},{{16,5,1},{16,11,4}}},
    {4,8,0,4,2,1,{{8,8,0},{8,5,0},{8,11,0},{15,11,1}},{{15,5,1},{15,14,4}}},
    {17,8,2,4,2,1,{{12,8,0},{12,5,0},{6,5,1},{12,11,0}},{{6,11,1},{6,9,4}}},
    {4,5,0,3,2,1,{{8,5,0},{8,11,0},{15,11,1}},{{8,2,1},{15,14,4}}},
    {17,8,2,5,3,16,{{12,8,0},{12,5,0},{6,5,1},{12,11,0},{6,11,2}},{{16,5,1},{6,2,2},{6,14,4}}},
    {4,8,0,5,3,13,{{8,8,0},{8,5,0},{15,5,1},{8,11,0},{15,11,2}},{{5,5,1},{15,2,2},{15,14,4}}}
};
uint8_t school_faces[BOARD_COUNT],school_latches[BOARD_COUNT];
static uint8_t ray[320],shown_ray[320];
static const uint8_t room_props[]={T_PENNANT,T_LOCKER,T_CUP,T_CANVAS,T_PHOTO,T_CURTAIN,T_SNOW};
static const uint8_t dress_ink[]={4,3,5,6,4,6,4};
static uint8_t ix(void){return mind_room-1;}
static uint8_t feet(uint8_t row){return row*8+16;}
void school_restore(uint8_t resume) BANKED {
    for(uint8_t n=0;n<BOARD_COUNT;++n){
        /* The stored face bits are relative to each board's authored start. */
        uint8_t state=resume?mirror_record[active_slot][n]:0;
        school_faces[n]=(state&31)^boards[n].initial;
        school_latches[n]=state>>5;
    }
}
void school_save(void) BANKED {
    if(dev_mode || active_slot>=SAVE_SLOTS || saves[active_slot].cleared!=1)return;
    for(uint8_t n=0;n<BOARD_COUNT;++n)
        mirror_record[active_slot][n]=(school_faces[n]^boards[n].initial)|(school_latches[n]<<5);
    save_mind(mind_room,mind_x,mind_y);
}
static void trace(void){
    if(!mind_room)return;
    uint8_t n=ix(),dir=boards[n].direction,seen[5]={0};
    uint8_t x=boards[n].lamp_x,y=boards[n].lamp_y;
    const Board *b=boards+n;
    memset(ray,0,sizeof(ray));
    for(;;){
        if(dir==0)++x;else if(dir==1)--y;else if(dir==2)--x;else ++y;
        if(x<(mind_room==FOYER?2:4)||x>17||y<2||y>14)return;
        for(uint8_t i=0;i<b->ntargets;++i){
            if(x==b->target[i].x&&y==b->target[i].y){
                school_latches[n]|=b->target[i].bit;return;
            }
        }
        uint8_t i;
        for(i=0;i<b->nstands;++i)if(x==b->stand[i].x&&y==b->stand[i].y)break;
        if(i<b->nstands){
            uint8_t bit=1u<<dir;
            if(seen[i]&bit)return;
            seen[i]|=bit;
            dir^=(school_faces[n]&(1u<<i))?3:1;
        }else ray[(uint16_t)(uint8_t)y*20+(uint8_t)x]|=dir&1?2:1;
    }
}
/* A circle is an exit switch. A square or diamond operates the grille
   carrying the same mark. Ticket Hall has two exit rings. */
static uint8_t symbol(uint8_t bit,uint8_t lit){
    if(bit==4 || mind_room==TICKETS)return lit?T_CAUGHT:T_RECEIVER;
    if(bit==1)return lit?T_SQUARE_LIT:T_SQUARE;
    return lit?T_DIAMOND_LIT:T_DIAMOND;
}
static void scenic(uint8_t x,uint8_t y,uint8_t *tile,uint8_t *ink){
    uint8_t n=mind_room?ix():0;
    *tile=T_DARK;*ink=0;
    if(!mind_room){
        if(y<6){if((x*11+y*7)%31==0){*tile=T_SPARK;*ink=1;}}
        else if(y<14 && x>9){*tile=y==6?T_FRAME:y==8&&x%3?T_WINDOW:T_BRICK;*ink=1;}
        if(y==10 && x>1&&x<9&&x%3==0){*tile=T_BOULDER;*ink=2;}
        if(y==11 && x>1&&x<9&&x%3==0){*tile=T_POST;*ink=2;}
        if(x==17 && y>=10&&y<14){*tile=y==10?T_SNOW:y==12?T_DOOR_LIT:T_JAMB_LIT;*ink=4;}
        if(y>=14){*tile=y==14?T_GROUND:T_STONE;*ink=2;}
        return;
    }
    if(y==0){*tile=T_FRAME;*ink=1;}
    else if(y==1){*tile=x%4==0?T_BULB:T_PENNANT;*ink=dress_ink[n];}
    else if(y==15){*tile=T_GROUND;*ink=1;}
    else if(x<=1||x==19){*tile=T_BRICK;*ink=1;}
    else if((x==4||x==17)&&y==3){*tile=room_props[n];*ink=dress_ink[n];}
    else if(y==3&&x>8&&x<13){*tile=n==4?T_PHOTO:n==5?T_CURTAIN:T_WINDOW;*ink=1;}
    if(y==13||(mind_room!=FOYER&&(y==7||y==10))){*tile=T_DECK;*ink=2;}
    if(mind_room!=FOYER&&x==3&&y>=6&&y<=12){*tile=T_STAIR;*ink=3;}
    if((x==17||x==18) && ((y>=10&&y<=12) || (mind_room==TICKETS&&y>=4&&y<=6))){
        uint8_t open=school_latches[n]&(y<8?1:4);
        if(y==4||y==10)*tile=x==17?T_SHUTTER_TOP_L:T_SHUTTER_TOP_R;
        else if(open)*tile=x==17?T_FRAME_L:T_FRAME_R;
        else *tile=x==17?T_SHUTTER_L:T_SHUTTER_R;
        *ink=open?5:4;
    }
}
static void cell(uint8_t x,uint8_t y){
    uint8_t tile,ink;
    scenic(x,y,&tile,&ink);
    if(mind_room){
        uint8_t n=ix(),r=ray[(uint16_t)y*20+x];const Board *b=boards+n;
        if(r){tile=r==3?T_RAY_X:r==2?T_RAY_V:T_RAY_H;ink=5;}
        if(x==b->lamp_x&&y==b->lamp_y){tile=b->direction==3?T_LAMP_DOWN:b->direction==2?T_LAMP_LEFT:T_LAMP_RIGHT;ink=5;}
        for(uint8_t i=0;i<b->nstands;++i){
            const Stand *s=b->stand+i;
            if(s->x==x&&s->y==y){tile=school_faces[n]&(1u<<i)?T_BACKSLASH:T_SLASH;
                /* The bright diagonal stays readable while Max reaches across it. */
                ink=4|S_PRIORITY;}
            if(s->x==x&&s->y+1==y&&!r){tile=T_PEDESTAL;ink=3;}
            if(s->requires && (x==s->x-1||x==s->x+1)){
                uint8_t open=school_latches[n]&s->requires;
                if(x==s->x-1&&y==s->y-1){tile=symbol(s->requires,open);ink=(open?5:6)|S_PRIORITY;}
                if((y==s->y||y==s->y+1)&&!r){
                    if(!open){tile=T_GRILLE;ink=6|S_PRIORITY;}
                    else if(y==s->y){tile=T_OPEN;ink=3;}
                }
            }
        }
        for(uint8_t i=0;i<b->ntargets;++i){
            const Target *t=b->target+i;
            if(t->x==x&&t->y==y){
                tile=symbol(t->bit,school_latches[n]&t->bit);
                ink=school_latches[n]&t->bit?5:4;
            }
        }
    }
    puzzle_tile(x,y,tile,ink);
}
void school_load(void) BANKED {
    puzzle_scene(0);trace();
    for(uint8_t y=0;y<16;++y)for(uint8_t x=0;x<20;++x)cell(x,y);
    puzzle_flush();memcpy(shown_ray,ray,sizeof(ray));
}
void school_turn(uint8_t i) BANKED {
    uint8_t n=ix(),before=school_latches[n];
    school_faces[n]^=1u<<i;trace();
    const Board *b=boards+n;
    for(uint8_t y=2;y<15;++y){
        for(uint8_t x=2;x<=18;++x){
            uint16_t at=(uint16_t)y*20+x;
            if(shown_ray[at]!=ray[at]){cell(x,y);shown_ray[at]=ray[at];}
        }
    }
    cell(b->stand[i].x,b->stand[i].y);
    if(before!=school_latches[n]){
        for(uint8_t t=0;t<b->ntargets;++t)cell(b->target[t].x,b->target[t].y);
        for(uint8_t s=0;s<b->nstands;++s)if(b->stand[s].requires){
            for(int8_t dy=-1;dy<=1;++dy)cell(b->stand[s].x-1,b->stand[s].y+dy);
            cell(b->stand[s].x+1,b->stand[s].y);cell(b->stand[s].x+1,b->stand[s].y+1);
        }
        for(uint8_t x=17;x<=18;++x){
            for(uint8_t y=10;y<=12;++y)cell(x,y);
            if(mind_room==TICKETS)for(uint8_t y=4;y<=6;++y)cell(x,y);
        }
    }
    puzzle_flush(); mind_sound(before==school_latches[n]?8:3);school_save();
}
uint8_t school_stand(void) BANKED {
    if(!mind_room)return 255;
    const Board *b=boards+ix();
    for(uint8_t i=0;i<b->nstands;++i){
        const Stand *s=b->stand+i;
        uint8_t x=s->x*8+4;
        if(mind_y==feet(s->y) && mind_x+8>=x && mind_x<=x+8 &&
            (!s->requires||(school_latches[ix()]&s->requires)))return i;
    }
    return 255;
}
uint8_t school_blocked(uint8_t x,uint8_t y) BANKED {
    if(!mind_room)return 0;
    if(x>134 && ((y==104&&!(school_latches[ix()]&4))||
       (mind_room==TICKETS&&y==56&&!(school_latches[ix()]&1))))return 1;
    const Board *b=boards+ix();
    for(uint8_t i=0;i<b->nstands;++i){
        const Stand *s=b->stand+i;
        if(s->requires && !(school_latches[ix()]&s->requires) &&
           y==feet(s->y) && x>=(s->x-1)*8-6 && x<=(s->x+2)*8+3)return 1;
    }
    return 0;
}
uint8_t school_exit(void) BANKED {
    if(!mind_room)return FOYER;
    const uint8_t latch=school_latches[ix()];
    if(mind_room==TICKETS && mind_y==56 && (latch&1))return TROPHIES;
    if(mind_y!=104||!(latch&4))return 0;
    switch(mind_room){
        case FOYER:return TICKETS;
        case TICKETS:return ART_ROOM;
        case TROPHIES:case ART_ROOM:return PHOTOS;
        case PHOTOS:return BACKSTAGE;
        case BACKSTAGE:return DANCE_GYM;
        default:return CONTACT;
    }
}
