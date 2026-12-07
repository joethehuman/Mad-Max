#pragma bank 58
#include "mind.h"
#include <string.h>
/* The scrolling world owns BG memory. Moving actors use transparent objects. */
static const Room *room;
static uint16_t left_col,live_mask;
static uint8_t ball_display;
static uint8_t cached_attr[32][16];
static uint8_t tile_base(uint8_t col){return (col%12)*16;}
static uint8_t col_bank(uint8_t col){return col%24>=12;}
/* These small routines execute from fixed ROM while another data bank is visible. */
static void upload_strip(uint8_t bank,const uint8_t *src,uint8_t vb,uint8_t tile,
                         uint8_t n,uint8_t *attrs) NONBANKED {
    uint8_t old=CURRENT_BANK;SWITCH_ROM(bank);VBK_REG=vb;set_bkg_data(tile,n,src);
    src+=(uint16_t)n*16;
    for(uint8_t i=0;i<n;i++)attrs[i]=src[i]|(vb<<3);
    SWITCH_ROM(old);
}
static void load_patterns(uint8_t bank,const uint8_t *src,uint8_t first,uint8_t n) NONBANKED {
    uint8_t old=CURRENT_BANK;SWITCH_ROM(bank);
    uint8_t available=(uint8_t)(256u-first);
    uint8_t low=n>available?available:n;
    VBK_REG=0;set_bkg_data(first,low,src);
    if(n>low){VBK_REG=1;set_bkg_data(192,n-low,src+(uint16_t)low*16);VBK_REG=0;}
    SWITCH_ROM(old);
}
static const uint8_t *base_col(uint8_t col){return room->chunks[col/40]+(uint16_t)(col%40)*272;}
static void queue_cell(uint8_t x,uint8_t y,uint8_t tile,uint8_t attr){
    MapWrite *w=&mind_map_writes[mind_map_count++];
    uint16_t addr=0x9800u+((uint16_t)y<<5)+(x&31);
    w->lo=(uint8_t)addr;w->hi=(uint8_t)(addr>>8);w->tile=tile;w->attr=attr;
}
static uint8_t ball_tile(uint8_t offset){return 192+(ball_display&1)*8+offset;}
static void column(uint8_t col){
    if(col>=room->cols)return;
    uint8_t ids[16],attrs[16],base=tile_base(col),vb=col_bank(col);
    upload_strip(room->first+col/40,base_col(col),vb,base,16,cached_attr[col&31]);
    for(uint8_t y=0;y<16;y++){ids[y]=base+y;attrs[y]=cached_attr[col&31][y];}
    for(uint8_t i=0;i<room->count;i++){
        const Fixture *f=room->fixtures+i;
        if(!(live_mask&(1u<<f->bit)))continue;
        for(uint8_t j=0;j<f->count;j++){
            const PatchCell *c=&f->cells[j];
            if(c->x==col){ids[c->y]=c->tile;attrs[c->y]=c->attr;}
        }
    }
    if(mind_room==GYM && (col==13||col==14)){
        for(uint8_t row=0;row<4;row++){
            uint8_t offset=row*2+col-13;
            ids[11+row]=ball_tile(offset);attrs[11+row]=ball_attr[ball_display*8+offset];
        }
    }
    VBK_REG=1;set_bkg_tiles(col&31,0,1,16,attrs);
    VBK_REG=0;set_bkg_tiles(col&31,0,1,16,ids);
}
static const uint8_t projection_tiles[]={
    0,0x18,0x24,0x3c,0x60,0x18,0,0x18,0x20,0x1c,0,0x18,0,0x24,0,0x24,
    0,0x18,0x24,0x3c,0x60,0x18,0x20,0x18,0,0x1c,0,0x18,0,0x24,0,0x42,
    0,0,0,0x18,0x24,0x3c,0x60,0x18,0x62,0x3c,0,0x1c,0,0x26,0,0x30
};
void mind_load(uint8_t id,uint16_t cam,uint16_t mask) BANKED {
    static const uint16_t dark[32]={0};
    vsync();HIDE_SPRITES;set_bkg_palette(0,8,dark);blanks();flags();SPRITES_8x8;
    room=rooms+id;live_mask=mask;left_col=cam>>3;ball_display=mind_ball_frame;
    mind_map_count=0;
    if(room->tile_count)load_patterns(room->patchbank,room->patterns,room->first_tile,room->tile_count);
    if(id==GYM){
        VBK_REG=0;set_bkg_data(192,16,ball_tiles);
        VBK_REG=1;set_bkg_data(192,16,ball_tiles+256);VBK_REG=0;
    }
    for(uint8_t i=0;i<22;i++)column(left_col+i);
    set_sprite_palette(0,8,pal);
    VBK_REG=0;set_sprite_data(68,3,projection_tiles);
    if(id==GYM || id==CLOCK)set_sprite_data(72,30,listener_tiles);
    font_load();move_win(7,128);SCX_REG=cam;vsync();set_bkg_palette(0,8,room->colors);SHOW_WIN;SHOW_BKG;
}
void mind_scroll(uint16_t cam,uint16_t mask) BANKED {
    uint16_t next=cam>>3,changed=live_mask^mask;live_mask=mask;
    while(left_col<next){++left_col;column(left_col+21);}
    while(left_col>next){--left_col;column(left_col);}
    if(mind_room==GYM && mind_ball_frame!=ball_display){
        ball_display=mind_ball_frame;
        for(uint8_t offset=0;offset<8;offset++){
            uint8_t col=13+(offset&1);
            if(col>=left_col && col<=left_col+21)
                queue_cell(col,11+(offset>>1),ball_tile(offset),ball_attr[ball_display*8+offset]);
        }
    }
    for(uint8_t i=0;changed && i<room->count;i++){
        const Fixture *f=room->fixtures+i;uint16_t bit=1u<<f->bit;
        if(!(changed&bit))continue;
        for(uint8_t j=0;j<f->count;j++){
            const PatchCell *c=&f->cells[j];
            if(c->x<left_col || c->x>left_col+21)continue;
            if(mask&bit)queue_cell(c->x,c->y,c->tile,c->attr);
            else queue_cell(c->x,c->y,tile_base(c->x)+c->y,cached_attr[c->x&31][c->y]);
        }
    }
}
/* Six objects in slots 32..37. Max uses at most 27 slots. At flight height
   only two Listener objects intersect any one of Max's airborne scanlines. */
void mind_monster(uint16_t world,uint8_t frame,uint8_t top) BANKED {
    static const uint8_t offset_x[]={0,16,4,12,4,12};
    int16_t x=(int16_t)world-(int16_t)mind_camera-12;
    for(uint8_t i=0;i<6;i++){
        int16_t left=x+(beast_left?16-offset_x[i]:offset_x[i]);
        volatile OAM_item_t *part=&shadow_OAM[32+i];
        if(left<=-8 || left>=160){part->y=0;continue;}
        part->x=left+8;part->tile=72+frame*6+i;
        part->prop=(i==3?6:0)|(beast_left?S_FLIPX:0);
        part->y=16+top+((i>>1)<<3);
    }
}
static void project_sprite(uint8_t slot,int16_t world,uint8_t top,uint8_t tile){
    int16_t px=world-(int16_t)mind_camera;
    if(px<=-8 || px>=160){shadow_OAM[slot].y=0;return;}
    shadow_OAM[slot].x=px+8;shadow_OAM[slot].y=16+top;
    shadow_OAM[slot].tile=tile;shadow_OAM[slot].prop=4;
}
void mind_project(uint8_t x,uint8_t feet,uint8_t pose) BANKED {
    uint8_t tile=68+pose;
    int16_t local=(int16_t)x-186;
    /* Keep each entire silhouette inside the physical screen bezel. */
    if(local< -90)local=-90;
    if(local>90)local=90;
    project_sprite(37,26+x/3,23+feet/8,tile);
    project_sprite(38,271+x/7,21+feet/9,tile);
    project_sprite(39,388+local/8,30+feet/11,tile);
}
