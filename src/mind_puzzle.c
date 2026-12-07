#pragma bank 57
#include "mind.h"
#include <string.h>

static uint8_t last_prompt,last_head,previous_act,ball_age,knock_count,reply,dial,tuned,tune_bad,menu_page;
uint8_t beast_left,beast_listens,mind_ball_frame;
static uint8_t hunter_memory,rhythm[2],answer_side,heard_both,release_ticks;
static uint16_t beat_start,reply_time;
static const char *const names[]={"CEMETERY","CROSSING","HAWKINS GYM","THE HAWK","ARC LIGHT","CLOCK ROOM","THE SPLICE","MOVIE AISLE","GYM RAFTERS","SERVICE HATCH","CONTACT"};
static uint8_t near(uint16_t x,uint8_t d){return mind_x+d>=x&&mind_x<=x+d;}
static uint16_t power_mask(uint8_t p){
    uint16_t mask=(uint16_t)mind_mirrors<<1;
    if(p || (mind_flags&BEAM)){
        mask|=17;
        if(mind_mirrors&1){
            mask|=32;
            if(!(mind_mirrors&2)){mask|=64;if(mind_mirrors&4)mask|=128;}
        }
    }
    return mask;
}
static void fixture_state(void){
    uint8_t acts=mind_echo|mind_real;
    switch(mind_room){
    case GRAVE:mind_mask=(acts&LEVER?1:0)|(release_ticks||(mind_flags&GATE)?2:0);break;
    case CROSS:mind_mask=(mind_flags&BEAM)?1:0;break;
    case GYM:mind_mask=((mind_flags&LADDER)?2:0)|((mind_flags&AERIAL)?4:0);break;
    case THEATER:mind_mask=(release_ticks||(mind_flags&BALCONY))?1:0;mind_mask|=(mind_on_mark?2:0)|(mind_flags&SPLICED?4:0);
        if(mind_ground && mind_y==79 && near(373,9))mind_mask|=8;break;
    case BOOTH:mind_mask=power_mask(release_ticks);break;
    case CLOCK:mind_mask=mind_rep0|(mind_rep1<<1)|((mind_flags&ESCAPED)?4:0);
        if(!(mind_flags&VOICE))mind_mask|=((1u<<knock_count)-1)<<3;break;
    case SPLICE:mind_mask=(mind_flags&LADDER)?1:0;break;
    case CONTACT:mind_mask=mind_time>=45;break;
    case HATCH:mind_mask=mind_reel>0;break;
    default:mind_mask=0;
    }
}
void mind_puzzle_reset(void) BANKED {
    last_prompt=last_head=255;previous_act=ball_age=knock_count=reply=tuned=mind_knocks=mind_rep0=mind_rep1=0;
    hunter_memory=heard_both=beast_listens=mind_ball_frame=release_ticks=0;beast_left=1;mind_echo=mind_real=mind_reel=0;
    mind_mirrors=mind_flags&BEAM?5:2;beast_x=mind_room==CLOCK?349:182;
    answer_side=(mind_flags&RIGHT_PIPE)!=0;fixture_state();
}
void mind_note(const char *a,const char *b,const char *c) BANKED {
    mind_modal=1;line(0,a);line(1,b);line(2,c);line(3,"A  CLOSE");move_win(7,112);
}
void mind_empty_note(void) BANKED {mind_note("EMPTY RECORDING","HOLD UP ON AN OBJECT","WHILE REC IS LIT.");}
static void map_panel(void){
    if(menu_page){
        line(0,"WALKMAN / FIELD NOTE");line(1,"B  RECORD THEN PLAY");line(2,"UP  USE / A  JUMP");
        line(3,"DOWN  CREEP");line(4,"SELECT MAP / START");
    }else{
        line(0,names[mind_room]);line(1,mind_flags&AERIAL?"GYM  + RADIO TUNED":"GYM  FIND THE SIGNAL");
        line(2,mind_flags&BEAM?"HAWK + BEAM AIMED":"HAWK AIM THE BEAM");
        line(3,"B SAVE AND TITLE");line(4,"SELECT HELP / START");
    }
    move_win(7,104);
}
void mind_pause(void) BANKED {mind_modal=2;menu_page=0;silence();map_panel();}
static void close_panel(void){mind_modal=0;move_win(7,128);mind_hud(1);}
static void tuner(void){
    char band[]="88  .........  108";char bars[]="SIGNAL  ....";
    int8_t distance=(int8_t)dial-(tuned?7:2);if(distance<0)distance=-distance;
    band[4+dial]='+';for(uint8_t k=0;k<4;k++)if(distance<4-k)bars[8+k]='+';
    line(0,tuned?"2/2  FIND HIS REPLY":"1/2  FIND THE VOICE");line(1,band);line(2,bars);
    line(3,tune_bad?"STATIC. TURN AGAIN.":distance==0?(tuned?"...CAN YOU HEAR ME?":"MAX? THIS IS LUCAS."):"LEFT/RIGHT  TUNE");
    line(4,"A LOCK / B LEAVE");move_win(7,104);
}
uint8_t mind_overlay(uint8_t j,uint8_t e) BANKED {
    (void)j;
    if(mind_modal==2){
        if(e&J_START)close_panel();
        else if(e&J_SELECT){menu_page^=1;map_panel();}
        else if(e&J_B){mind_commit();return 1;}
    }else if(mind_modal==4){
        if(e&J_B){close_panel();return 0;}
        if(e&(J_LEFT|J_RIGHT)){dial=(dial+((e&J_LEFT)?8:1))%9;tune_bad=0;mind_sound(7);tuner();}
        if(e&J_A){
            if(dial==(tuned?7:2)){
                mind_sound(3);
                if(tuned){mind_flags|=AERIAL;mind_commit();mind_note("THE VOICE IS SPLIT.","TWO PIPES. ONE BOY.","FIND THE CLOCK DOOR.");}
                else{tuned=1;tune_bad=0;tuner();}
            }else{tune_bad=1;tuner();}
        }
    }else if(e&(J_A|J_START|J_B)){close_panel();}
    return 0;
}
enum {P_WALK,P_TAKE,P_REC,P_LEVER,P_GATE,P_BIKE,P_ROAD,P_BACK,P_SCHOOL,P_HAWK,P_PAINT,P_SIGNAL,P_CLOCK,P_BALL,P_LISTEN,P_CREEP,P_DESK,P_CLIMB,P_LADDER,P_UPPER,P_ROPE,P_BALCONY,P_BOOTH,P_TAPE,P_LAMP,P_MIRROR,P_BEAM,P_PIPE,P_STRIKE,P_ANSWER,P_CHOOSE,P_DECOY,P_HATCH,P_SPEED,P_HIGH,P_BRAKE,P_JUMP,P_LOW,P_TOUCH,P_LATCH,P_END,P_WAIT,P_WALL,P_CLUE,P_PLAY,P_TEACH,P_MARK,P_SPLICE,P_DESK_BELOW,P_CONSOLE,P_HEARD,P_ABOVE,P_COUNT};
static const char *const prompts[P_COUNT]={
 "LEFT/RIGHT  WALK","UP  TAKE WALKMAN","B  START RECORDING","HOLD UP  PULL LEVER","THE GATE FALLS SHUT","UP  TAKE THE WALKIE","RIGHT  TO CROSSING","LEFT  TO CROSSING",
 "UP  HAWKINS GYM","UP  HAWK CINEMA","PAINTED BRICKWORK","NEED A RADIO SIGNAL","UP  ENTER CLOCK ROOM",
 "HOLD UP  BOUNCE BALL","IT HEARS THE FLOOR","DOWN  UNDER BENCHES","UP  TUNE THE WALKIE","A  JUMP THE BENCHES",
 "UP  DROP FIRE LADDER","LADDER TO THE ROOF","HOLD UP  LIFT DRAPE","A  CLIMB TO BALCONY","UP  PROJECTION BOOTH","UP  PLAY FOR MAX",
 "HOLD UP  LAMP PEDAL","UP  ROTATE MIRROR","A BEAM TO HAWKINS","A HOLLOW SOUND PIPE","UP  TAP THREE KNOCKS",
 "WATCH BOTH ANSWERS","UP  CHOOSE THIS PIPE","TAPE THE FALSE PIPE","UP  OPEN SERVICE WAY","RIGHT PUSH / A OLLIE",
 "UP  GYM ROOF EXIT","LEFT BRAKE/RIGHT GO","A  OLLIE THE GAP","DOWN  TUCK THE RAIL","HOLD UP  REACH IN","HOLD UP  LIFT HATCH",
 "START  END OF SIDE","WAIT FOR THE REPLY","UP  READ THE WALL","UP  BILLY'S STONE","B  PLAY THIS MEMORY","UP  READ CUE SHEET","THE FOOTLIGHT CLICKS","UP  CUT THE FRAME","RADIO ON THE TABLE","BRASS STRIKE PLATE","IT TURNS TO THE BALL","THE EXIT IS ABOVE"
};
static uint8_t prompt(void){
    switch(mind_room){
    case GRAVE:
        if(!(mind_flags&WALKMAN))return near(86,22)?P_TAKE:near(30,13)?P_CLUE:P_WALK;
        if(near(173,19))return mind_tape==TAPE_REC&&mind_len>35?P_PLAY:P_LEVER;
        if(near(244,24)&&!(mind_flags&GATE))return P_GATE;
        if(near(347,25)&&!(mind_flags&RADIO))return P_BIKE;
        return mind_x>367?P_ROAD:mind_x<163?P_REC:P_WALK;
    case CROSS:
        if(near(102,24))return P_SCHOOL;if(near(355,25))return P_HAWK;
        if(near(233,27))return !(mind_flags&BEAM)?P_PAINT:!(mind_flags&AERIAL)?P_SIGNAL:P_CLOCK;
        return P_WALK;
    case GYM:
        if(mind_x<48)return P_BACK;if(near(114,23))return P_BALL;
        if(near(408,19) && !(mind_flags&AERIAL))return mind_y<=95?P_DESK:P_DESK_BELOW;
        if(hunter_memory && mind_x<174 && !near(114,16))return P_HEARD;
        if(near(463,17))return mind_flags&LADDER?P_UPPER:mind_y<=79?P_LADDER:P_ABOVE;
        if(mind_hunter)return P_LISTEN;
        if(mind_x>160&&mind_x<350)return P_CREEP;
        return P_CLIMB;
    case THEATER:
        if(mind_x<38)return P_BACK;if(near(111,17))return P_ROPE;
        if(near(433,25))return mind_y<=83?(mind_flags&SPLICED?P_BOOTH:P_SPLICE):P_TAPE;
        if(mind_ground && mind_y==79 && near(373,9) && !(mind_flags&SPLICED))return P_MARK;
        return P_BALCONY;
    case BOOTH:
        if(near(30,22))return P_LAMP;
        if(near(82,17)||near(162,17)||near(242,17))return P_MIRROR;
        return mind_x>274?((mind_flags&BEAM)?P_ROAD:P_TEACH):P_WALK;
    case CLOCK:
        if(mind_flags&ESCAPED)return P_HATCH;
        if(mind_flags&VOICE)return P_DECOY;
        if(reply){
            if(heard_both && (near(190,13)||near(275,13)))return P_CHOOSE;
            return P_ANSWER;
        }
        if(near(235,15))return P_STRIKE;
        if(near(190,13)||near(275,13))return P_PIPE;
        return P_CONSOLE;
    case SPLICE:return near(141,24)&&(mind_flags&LADDER)?P_HIGH:P_SPEED;
    case AISLE:case ROOF:
        if((mind_room==AISLE&&((mind_x>240&&mind_x<325)||(mind_x>486&&mind_x<559)))||
           (mind_room==ROOF&&mind_x>260&&mind_x<332))return P_LOW;
        return P_JUMP;
    case HATCH:return near(183,24)?mind_reel?P_TOUCH:P_LATCH:P_WALK;
    default:return mind_time>96?P_END:P_WAIT;
    }
}
void mind_hud(uint8_t force) BANKED {
    uint8_t p=prompt(),head=mind_tape;char top[21];uint8_t i=0;
    if(force||head!=last_head){
        const char *a=mind_room==CONTACT?"LUCAS / MAX":mind_tape==TAPE_REC?"REC  ":mind_tape==TAPE_PLAY?"LOOP ":"";
        while(*a&&i<20)top[i++]=*a++;
        if(mind_room!=CONTACT){a=names[mind_room];while(*a&&i<20)top[i++]=*a++;}
        top[i]=0;line(0,top);last_head=head;
    }
    if(force||p!=last_prompt){line(1,prompts[p]);last_prompt=p;}
    if(mind_room==CONTACT){
        if(force||mind_time==45)line(0,mind_time<45?"MAX / THAT'S YOU.":"LUCAS / YEAH.");
        if(force||mind_time==45||mind_time==100)line(1,mind_time<45?"...":mind_time<100?"DON'T LET GO.":"CHAPTER CLEAR  START");
    }
}
static uint8_t object_bits(uint8_t j){
    if(!(j&J_UP)||!mind_ground)return 0;
    switch(mind_room){
    case GRAVE:return near(173,15)?LEVER:0;
    case GYM:return near(114,15)?BALL:0;
    case THEATER:return near(111,15)?ROPE:0;
    case BOOTH:return near(31,17)?POWER:0;
    case CLOCK:return near(190,13)?PIPE_L:near(275,13)?PIPE_R:0;
    default:return 0;
    }
}
static void capture(void){
    if(!mind_caught){mind_caught=32;if(mind_loss!=255)++mind_loss;mind_sound(4);}
}
static void cemetery(uint8_t e,uint8_t up){
    if(up && near(30,13)){mind_note("BILLY MAYFIELD","THE STONE IS WARM.","I SEE MY TAPE.");return;}
    if(up && near(86,21)&&!(mind_flags&WALKMAN)){
        mind_flags|=WALKMAN;mind_commit();mind_sound(0);
        mind_note("SIDE B  /  WALKMAN","B RECORDS. HOLD UP","ON LEVER. B REPLAYS.");return;
    }
    if(mind_x>=258 && !(mind_flags&GATE)){mind_flags|=GATE;mind_commit();mind_sound(5);}
    if(up && near(347,25)&&!(mind_flags&RADIO)){
        mind_flags|=RADIO;mind_commit();chime(5);
        mind_note("LUCAS'S WALKIE.","GYM.  NO... CINEMA.","BOTH VOICES ARE HIS.");return;
    }
    if(mind_x>=436){if(mind_flags&RADIO)mind_enter(CROSS,41);else if(e&J_UP)mind_note("THE WHEEL IS TURNING","HIS WALKIE IS STILL","ON THE HANDLEBARS.");}
}
static void crossing(uint8_t up){
    if(up&&near(102,23))mind_enter(GYM,26);
    else if(up&&near(355,23))mind_enter(THEATER,25);
    else if(up&&near(233,25)){
        if(!(mind_flags&BEAM))mind_note("A WALL WITH A HANDLE","LIGHT LEAKS THROUGH","FROM THE HAWK.");
        else if(!(mind_flags&AERIAL))mind_note("TWO VOICES IN HERE.","I NEED TO TUNE IN.","THE GYM HAS A RADIO.");
        else mind_enter(CLOCK,40);
    }else if(mind_x<=11)mind_enter(GRAVE,402);
}
static void follow_sound(uint16_t target){
    if(beast_x<target){++beast_x;beast_left=0;}
    else if(beast_x>target){--beast_x;beast_left=1;}
}
static void gym(uint8_t up){
    if((mind_real|mind_echo)&BALL){
        hunter_memory=45;
        if(!ball_age){ball_age=29;mind_sound(1);}
    }
    static const uint8_t bounce[30]={0,0,0,1,1,1,2,2,2,2,3,3,3,3,3,3,3,3,3,2,2,2,2,1,1,1,0,0,0,0};
    mind_ball_frame=bounce[ball_age];beast_listens=ball_age>=24;
    if(ball_age)--ball_age;if(hunter_memory)--hunter_memory;
    if(hunter_memory)follow_sound(114);
    else if(mind_x>150&&mind_x<365)follow_sound(mind_x);
    else if(!(mind_step&1))follow_sound(182);
    if(mind_x>162&&mind_x<359&&near(beast_x,mind_duck?17:25)&&!hunter_memory){
        if(mind_hunter<29)++mind_hunter;
        if(mind_hunter==29 && mind_ground)capture();
    }else mind_hunter=0;
    if(up&&near(408,19)&&mind_y<=95 && !(mind_flags&AERIAL)){
        dial=tuned=tune_bad=0;mind_modal=4;tuner();return;
    }
    if(up&&near(463,17)&&mind_y<=79 && !(mind_flags&LADDER)){
        mind_flags|=LADDER;mind_commit();mind_sound(3);
        mind_note("LADDER LATCHED.","THE UPPER EXIT NOW","REACHES THE ROOF.");return;
    }
    if(mind_x<=11)mind_enter(CROSS,91);
    else if(mind_x>=500)mind_enter(CROSS,130);
}
static void theater(uint8_t up){
    if(mind_ground && mind_y==79 && near(373,9) && !(mind_mask&8))mind_sound(8);
    if(!(mind_flags&BALCONY) && near(348,6) && mind_y<=79 && (mind_echo&ROPE)){
        mind_flags|=BALCONY;mind_commit();mind_sound(5);
    }
    if(up&&near(434,22)){
        if(mind_y<=83){
            if(mind_flags&SPLICED)mind_enter(BOOTH,22);
            else if((mind_flags&BALCONY)&&mind_on_mark){
                mind_flags|=SPLICED;mind_commit();mind_sound(3);mind_note("THE FRAME CATCHES.","BOOTH LOCK RELEASED.","UP  GO INSIDE.");
            }else if(mind_flags&BALCONY)mind_note("THE FRAME SLIPS.","THE FOOTLIGHT WENT","OUT. THE FILM HELD.");
            else mind_note("THE CURTAIN IS HEAVY","LOOP THE ROPE. CROSS","ON THE BALCONY.");
            return;
        }
        if(!(mind_flags&BONUS)){mind_flags|=BONUS;mind_commit();}
        mind_note("FOR MAX / TRACK 01","DUSTIN: I COUNT IN!","LUCAS: YOU JUST DID.");mind_modal=3;mind_sound(6);
    }else if(mind_x<=11)mind_enter(CROSS,342);
}
static void booth(uint8_t up){
    uint8_t powered=release_ticks;
    if(up && !(mind_flags&BEAM)){
        for(uint8_t i=0;i<3;i++)if(near(81+80*i,14)){mind_mirrors^=1u<<i;mind_use=12;mind_sound(0);}
    }
    if(powered&&mind_mirrors==5&&!(mind_flags&BEAM)){
        mind_flags|=BEAM;mind_commit();mind_sound(3);
        mind_note("THE PICTURE HOLDS.","ACROSS THE STREET...","A CLOCK ON THE WALL.");
    }else if(up&&mind_x>274 && !(mind_flags&BEAM)){
        mind_note("PROJECTIONIST'S NOTE","LIGHT THE ARC. TRACE","EACH REFLECTION.");
    }
    if(mind_x<=11)mind_enter(THEATER,429);
    else if(mind_x>=324 && (mind_flags&BEAM))mind_enter(CROSS,315);
}
static uint8_t pulse_at(uint16_t t,uint8_t a,uint8_t b){
    return t<6 || (t>=a&&t<a+6) || (t>=a+b&&t<a+b+6);
}
static void clockroom(uint8_t up){
    if(mind_flags&ESCAPED){
        if(up&&near(439,22)){mind_enter(SPLICE,26);return;}
    }else if(mind_flags&VOICE){
        uint8_t decoy=answer_side?PIPE_L:PIPE_R;
        if(mind_echo&decoy)hunter_memory=180;
        beast_listens=(mind_echo&decoy) && (mind_step&15)<5;
        if(hunter_memory)--hunter_memory;
        uint16_t target=hunter_memory?(answer_side?190:275):mind_x;
        follow_sound(target);
        if(mind_x>309 && near(beast_x,25) && !hunter_memory){if(++mind_hunter>=24)capture();}else mind_hunter=0;
        if(mind_x>381&&hunter_memory){mind_flags|=ESCAPED;mind_commit();mind_sound(5);}
        mind_rep0=((mind_echo|mind_real)&PIPE_L)&&!(mind_step&8);mind_rep1=((mind_echo|mind_real)&PIPE_R)&&!(mind_step&8);
        if((mind_rep0||mind_rep1)&&!(mind_step&15))mind_sound(2);
    }else{
        if(up&&near(235,15)){
            if(reply && !heard_both)return;
            if(reply){reply=0;knock_count=0;mind_rep0=mind_rep1=0;}
            if(knock_count){
                uint16_t dt=mind_time-beat_start;if(dt<8)dt=8;if(dt>67)dt=67;
                rhythm[knock_count-1]=dt;
            }
            beat_start=mind_time;++knock_count;mind_knocks=knock_count;mind_sound(2);mind_use=12;
            if(knock_count==3){
                if(rhythm[0]>=15&&rhythm[0]<=28&&rhythm[1]>=15&&rhythm[1]<=28){
                    knock_count=mind_knocks=0;mind_note("BOTH COPIED THAT.","MAKE A NEW RHYTHM.","LEAVE ONE LONG GAP.");return;
                }
                answer_side=rhythm[0]>rhythm[1];reply=1;reply_time=0;heard_both=0;
            }
        }
        if(reply){
            uint16_t t=reply_time;
            if(++reply_time==354)reply_time=0;
            uint8_t a=t>=18 && t<180 && pulse_at(t-18,answer_side?21:rhythm[0],answer_side?21:rhythm[1]);
            uint8_t b=t>=180 && pulse_at(t-180,answer_side?rhythm[0]:21,answer_side?rhythm[1]:21);
            if(t>=186+(answer_side?rhythm[0]+rhythm[1]:42))heard_both=1;
            if((a&&!mind_rep0)||(b&&!mind_rep1))mind_sound(2);
            mind_rep0=a;mind_rep1=b;
            if(up && heard_both && (near(190,13)||near(275,13))){
                uint8_t right=near(275,13);
                if(right==answer_side){
                    mind_flags|=VOICE;if(right)mind_flags|=RIGHT_PIPE;else mind_flags&=~RIGHT_PIPE;
                    mind_commit();mind_reset_tape();mind_sound(3);
                    mind_note("THAT ONE ANSWERED.","TAPE THE FALSE PIPE.","TO DRAW IT AWAY.");
                }else{
                    mind_sound(4);mind_note("SAME THREE KNOCKS.","THAT IS THE CLOCK.","HEAR THE OTHER PIPE.");
                }
            }
        }else if(knock_count&&mind_time-beat_start>180){knock_count=mind_knocks=0;}
    }
    if(mind_x<=11)mind_enter(CROSS,245);
}
static void escape(uint8_t j,uint8_t up){
    if(mind_room==SPLICE){
        if(up&&near(141,20)&&(mind_flags&LADDER)){mind_enter(ROOF,21);return;}
        if(mind_x>=307)mind_enter(AISLE,22);
    }else if(mind_room==AISLE||mind_room==ROOF){
        if(mind_y>133){capture();return;}
        uint16_t x=mind_x;
        uint8_t rail=mind_room==ROOF?(x>=302&&x<=327):((x>=292&&x<=324)||(x>=528&&x<=555));
        if(rail && (!(j&J_DOWN)||!mind_ground)){capture();return;}
        if(x>=mind_width[mind_room]-13)mind_enter(HATCH,30);
    }else if(mind_room==HATCH){
        if(near(183,20)&&(j&J_UP)){
            if(mind_reel<65)++mind_reel;
            mind_use=12-(mind_reel>>3)%8;mind_pose=mind_reel<15?32:mind_reel<35?33:35;
            if(mind_reel==1)mind_sound(5);
            if(mind_reel==64){
                mind_flags|=FINISHED;mind_commit();mind_enter(CONTACT,80);mind_sound(3);
            }
        }else if(mind_reel>0)--mind_reel;
    }
}
void mind_puzzle(uint8_t j,uint8_t e) BANKED {
    uint8_t up=e&J_UP,act=object_bits(j);mind_tape_sample(act);
    /* Mechanical release travel bridges a short neutral seam in a tape. */
    if((mind_real|mind_echo)&(LEVER|ROPE|POWER))release_ticks=6;
    else if(release_ticks)--release_ticks;
    if(act){mind_use=8;mind_pose=33;}
    if((act&~previous_act)&(POWER|ROPE|LEVER))mind_sound(0);previous_act=act;
    switch(mind_room){
    case GRAVE:cemetery(e,up);break;case CROSS:crossing(up);break;
    case GYM:gym(up);break;case THEATER:theater(up);break;case BOOTH:booth(up);break;
    case CLOCK:clockroom(up);break;case CONTACT:break;default:escape(j,up);break;
    }
    fixture_state();
}
