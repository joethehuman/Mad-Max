#pragma bank 57
#include "mind.h"
#include "campaign.h"
#include <string.h>

static uint8_t last_prompt,last_head,last_action,previous_act,menu_page,pause_return;
static uint8_t dial,tuned,tune_bad;
static uint8_t ball_age,ball_heard,hunter_memory,release_ticks,lever_taught,lever_seen,mark_ticks;
static uint8_t knock_count,reply,rhythm[2],answer_side,heard_both,last_signature,pipe_age,pipe_action;
uint8_t mind_retry;
enum {RETRY_EARLY=1,RETRY_NOISE,RETRY_LATE,RETRY_PIPE};
uint8_t beast_left,beast_listens,mind_ball_frame;
static uint16_t beat_start,reply_time;
static const char *const names[]={"CEMETERY","CROSSING","HAWKINS GYM","THE HAWK","ARC LIGHT","CLOCK ROOM","THE SPLICE","MOVIE AISLE","GYM RAFTERS","SERVICE HATCH","CONTACT"};
static uint8_t near(uint16_t x,uint8_t d){return mind_x+d>=x&&mind_x<=x+d;}
/* Real fixture reach, shared by action and hint; leave the puzzles' geometry alone. */
#define AT_WALKMAN near(86,21)
#define AT_STONE near(30,13)
#define AT_BIKE near(347,25)
#define AT_LEVER near(173,15)
#define AT_GYM near(102,23)
#define AT_HAWK near(355,23)
#define AT_CLOCK near(233,25)
#define AT_BALL near(114,15)
#define AT_TUNER (near(408,19) && mind_y<=95 && !(mind_flags&AERIAL))
#define AT_LADDER (near(463,17) && mind_y<=79 && !(mind_flags&LADDER))
#define AT_ROPE near(111,15)
#define AT_SCREEN near(434,22)
#define AT_UPPER_SCREEN (mind_y<=83)
#define AT_LAMP near(31,17)
#define AT_BOOTH_NOTE (mind_x>274 && !(mind_flags&BEAM))
#define AT_MIRROR(i) near(81+80*(i),14)
#define AT_STRIKER near(235,15)
#define AT_PIPE_L near(190,13)
#define AT_PIPE_R near(275,13)
#define AT_SERVICE near(439,22)
#define AT_ROOF (near(141,20) && (mind_flags&LADDER))
#define AT_HATCH near(183,20)
static uint16_t power_mask(uint8_t p){
    uint16_t mask=(uint16_t)mind_mirrors<<1;
    if(p || (mind_flags&BEAM)){
        mask|=17;
        if(!(mind_mirrors&1))return mask|256;
        mask|=32;
        if(mind_mirrors&2)return mask|512;
        mask|=64;
        mask|=(mind_mirrors&4)?128:1024;
    }
    return mask;
}
static void fixture_state(void){
    uint8_t acts=mind_echo|mind_real;
    switch(mind_room){
    case GRAVE:mind_mask=(acts&LEVER?1:0)|(release_ticks||(mind_flags&GATE)?2:0);break;
    case CROSS:mind_mask=(mind_flags&BEAM)?1:0;break;
    case GYM:mind_mask=((mind_flags&LADDER)?2:0)|((mind_flags&AERIAL)?4:0);break;
    case THEATER:
        mind_mask=(release_ticks||(mind_flags&BALCONY))?1:0;
        if(mind_flags&SPLICED)mind_mask|=6;
        if(mind_ground && mind_y==79 && near(373,9))mind_mask|=8;
        if(acts&ROPE)mind_mask|=16;
        break;
    case BOOTH:mind_mask=power_mask(release_ticks);break;
    case CLOCK:mind_mask=mind_rep0|(mind_rep1<<1)|((mind_flags&ESCAPED)?4:0);
        if(mind_flags&VOICE)mind_mask|=answer_side?(1u<<7)|(1u<<8):(1u<<6)|(1u<<9);
        else mind_mask|=((1u<<knock_count)-1)<<3;
        break;
    case SPLICE:mind_mask=(mind_flags&LADDER)?1:0;break;
    case CONTACT:mind_mask=mind_time>=RADIO_REPLY;break;
    case HATCH:mind_mask=mind_reel>0;break;
    default:mind_mask=0;
    }
}
void mind_puzzle_reset(void) BANKED {
    last_prompt=last_head=last_action=last_signature=255;
    mind_retry=previous_act=release_ticks=lever_taught=lever_seen=mark_ticks=0;
    ball_age=ball_heard=hunter_memory=beast_listens=mind_ball_frame=0;
    knock_count=reply=heard_both=tuned=mind_knocks=mind_rep0=mind_rep1=pipe_age=pipe_action=0;
    beast_left=mind_room!=GYM;mind_echo=mind_real=mind_reel=0;
    mind_mirrors=mind_flags&BEAM?5:2;beast_x=mind_room==CLOCK?349:182;
    answer_side=(mind_flags&RIGHT_PIPE)!=0;fixture_state();
}
void mind_note(const char *a,const char *b,const char *c) BANKED {
    mind_modal=1;line(0,a);line(1,b);line(2,c);line(3,"A  CLOSE");move_win(7,112);
}
void mind_empty_note(void) BANKED {mind_note("TAPE IS BLANK","PRESS B TO RECORD.","HOLD UP BY AN ITEM.");}
void mind_retry_note(uint8_t reason) BANKED {
    switch(reason){
    case RETRY_EARLY:mind_note("IT HEARD YOU FIRST.","WAIT FOR THE BOUNCE","AND WATCH IT TURN.");break;
    case RETRY_NOISE:mind_note("YOUR FEET GAVE YOU","AWAY. HOLD DOWN","UNDER THE BENCHES.");break;
    case RETRY_LATE:mind_note("THE BOUNCE FADED.","RECORD A LONG HOLD.","CREEP ON THE BOUNCE.");break;
    case RETRY_PIPE:mind_note("IT HEARD YOUR STEPS.","LOOP THE CLOCK PIPE","AND WATCH IT TURN.");break;
    }
}
static void map_panel(void){
    uint8_t live=!dev_mode && active_slot<SAVE_SLOTS && saves[active_slot].cleared==1;
    if(menu_page){
        /* Teach the Walkman without assigning the paused B a second action. */
        line(0,"IN PLAY: B TAPE");line(1,"UP USE / A JUMP");line(2,"DOWN CREEP");
        line(3,live?"B EXIT: SAVE + TITLE":"B EXIT: TITLE");line(4,"SELECT MAP / START");
    }else{
        line(0,names[mind_room]);line(1,mind_flags&AERIAL?"GYM  + RADIO TUNED":"GYM  FIND THE SIGNAL");
        line(2,mind_flags&BEAM?"HAWK + BEAM AIMED":"HAWK AIM THE BEAM");
        line(3,live?"B SAVE AND TITLE":"B BACK TO TITLE");line(4,"SELECT HELP / START");
    }
    move_win(7,104);
}
void mind_pause(void) BANKED {pause_return=mind_modal;mind_modal=2;menu_page=0;silence();map_panel();}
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
        if(e&J_START){
            if(pause_return==4){mind_modal=4;tuner();}
            else close_panel();
        }
        else if(e&J_SELECT){menu_page^=1;map_panel();}
        else if(e&J_B){mind_commit();return 1;}
    }else if(mind_modal==4){
        if(e&J_START){mind_pause();return 0;}
        if(e&J_B){close_panel();return 0;}
        if(e&(J_LEFT|J_RIGHT)){dial=(dial+((e&J_LEFT)?8:1))%9;tune_bad=0;mind_sound(7);tuner();}
        if(e&J_A){
            if(dial==(tuned?7:2)){
                mind_sound(3);
                if(tuned){mind_flags|=AERIAL;mind_commit();mind_note("THE VOICE IS SPLIT.","KNOCK A RHYTHM. HE","WILL KNOCK IT BACK.");}
                else{tuned=1;tune_bad=0;tuner();}
            }else{tune_bad=1;tuner();}
        }
    }else if(e&(J_A|J_START|J_B)){close_panel();}
    return 0;
}
enum {P_WALK,P_TAKE,P_REC,P_LEVER,P_GATE,P_BIKE,P_ROAD,P_BACK,P_SCHOOL,P_HAWK,P_PAINT,P_SIGNAL,P_CLOCK,P_BALL,P_LISTEN,P_CREEP,P_DESK,P_CLIMB,P_LADDER,P_UPPER,P_ROPE,P_BALCONY,P_BOOTH,P_TAPE,P_LAMP,P_MIRROR,P_PIPE,P_STRIKE,P_ANSWER,P_CHOOSE,P_DECOY,P_HATCH,P_SPEED,P_HIGH,P_JUMP,P_LOW,P_TOUCH,P_LATCH,P_END,P_WAIT,P_CLUE,P_TEACH,P_MARK,P_DESK_BELOW,P_CONSOLE,P_HEARD,P_ABOVE,P_REC_HOLD,P_GATE_LIFT,P_GYM_GO,P_FOOTLIGHT,P_TRACE,P_AGAIN,P_OUT,P_PIPE_REC,P_BOUNCE_REC,P_WAIT_LIFT,P_BIKE_LEFT,P_FIND_BOOTH,P_FIND_PEDAL,P_FIND_SERVICE,P_DESCEND,P_DIAMOND_NOTE,P_LIGHT_NOTE,P_EXIT_BOOTH,P_FIND_WALKMAN,P_FIND_GYM,P_FIND_HAWK,P_FIND_CLOCK,P_FIND_ROOF,P_FIND_HATCH,P_FIND_SHEET,P_COUNT};
static const char *const prompts[P_COUNT]={
 "LEFT/RIGHT  WALK","UP  TAKE WALKMAN","B  START RECORDING","HOLD UP  PULL LEVER","THE GATE FALLS SHUT","UP  TAKE THE WALKIE","RIGHT  TO CROSSING","LEFT  TO CROSSING",
 "UP  HAWKINS GYM","UP  HAWK CINEMA","UP  CHECK BRICKWORK","UP  CHECK SIGNAL","UP  ENTER CLOCK ROOM",
 "HOLD UP  BOUNCE BALL","IT HEARS THE FLOOR","DOWN  UNDER BENCHES","UP  TUNE THE WALKIE","A  JUMP THE BENCHES",
 "UP  DROP FIRE LADDER","LADDER TO THE ROOF","HOLD UP  LIFT DRAPE","A  CLIMB TO BALCONY","UP  PROJECTION BOOTH","UP  PLAY FOR MAX",
 "HOLD UP  LAMP PEDAL","UP  ROTATE MIRROR","A HOLLOW SOUND PIPE","UP  TAP 3 KNOCKS",
 "WATCH BOTH ANSWERS","UP  CHOOSE THIS PIPE","TAPE THE FALSE PIPE","UP  OPEN SERVICE WAY","RIGHT PUSH / A OLLIE",
 "UP  GYM ROOF EXIT","A  OLLIE THE GAP","DOWN  TUCK THE RAIL","HOLD UP  REACH IN","HOLD UP  LIFT HATCH",
 "START  CONTINUE","WAIT FOR THE REPLY","UP  BILLY'S STONE","UP  READ CUE SHEET","LIT. WATCH SCREEN","RADIO ON THE TABLE","BRASS STRIKE PLATE","IT TURNS TO THE BALL","THE EXIT IS ABOVE",
 "B  LOOP THIS ACTION","GATE UP. GO RIGHT.","DOWN + RIGHT  CREEP","STAND IN THE DIAMOND","TRACE THE LIT BEAM",
 "UP  TRY A NEW KNOCK","RIGHT  TO THE EXIT","HOLD UP  SOUND PIPE","B  TAPE THE BOUNCE","WAIT FOR THE LIFT",
 "LEFT: BIKE / WALKIE","BOOTH BY THE SCREEN","FIND THE LAMP PEDAL","FIND THE SERVICE WAY",
 "LAND TO USE IT","UP  CHECK THE MARK","UP  CHECK CURTAIN","RIGHT TO CROSSING",
 "FIND THE WALKMAN","DOOR TO HAWKINS GYM","THE HAWK ENTRANCE","CLOCK DOOR AHEAD",
 "ROOF EXIT ABOVE","FIND THE HATCH","CUE SHEET BY SCREEN"
};
static uint8_t prompt(void){
    switch(mind_room){
    case GRAVE:
        if(AT_STONE)return P_CLUE;
        if(!(mind_flags&WALKMAN))return AT_WALKMAN?P_TAKE:P_FIND_WALKMAN;
        if(AT_LEVER){
            if(!mind_ground)return P_DESCEND;
            if(mind_tape==TAPE_REC && mind_tape_action)return P_REC_HOLD;
            return (mind_mask&2)&&mind_tape==TAPE_PLAY?P_GATE_LIFT:P_LEVER;
        }
        if(near(244,24)&&!(mind_flags&GATE)){
            if(mind_mask&2)return P_GATE_LIFT;
            return mind_tape==TAPE_PLAY?P_WAIT_LIFT:P_GATE;
        }
        if(!(mind_flags&RADIO)){
            if(AT_BIKE)return P_BIKE;
            if(mind_x>372)return P_BIKE_LEFT;
        }
        return mind_x>367?P_ROAD:mind_x<163?P_REC:P_WALK;
    case CROSS:
        if(AT_GYM)return P_SCHOOL;if(AT_HAWK)return P_HAWK;
        if(AT_CLOCK)return !(mind_flags&BEAM)?P_PAINT:!(mind_flags&AERIAL)?P_SIGNAL:P_CLOCK;
        if(near(102,32))return P_FIND_GYM;
        if(near(355,32))return P_FIND_HAWK;
        if(near(233,34))return P_FIND_CLOCK;
        return P_WALK;
    case GYM:
        if(mind_x<48)return P_BACK;
        if(AT_BALL){
            if(!mind_ground)return P_DESCEND;
            if(mind_tape==TAPE_REC && mind_tape_action)return P_REC_HOLD;
            return mind_tape==TAPE_STOP&&ball_heard&&!(mind_real&BALL)?P_BOUNCE_REC:P_BALL;
        }
        if(near(408,19) && !(mind_flags&AERIAL))return AT_TUNER?P_DESK:P_DESK_BELOW;
        if(hunter_memory && mind_x<178)return mind_tape==TAPE_PLAY?P_GYM_GO:P_HEARD;
        if(near(463,17))return mind_flags&LADDER?P_UPPER:AT_LADDER?P_LADDER:P_ABOVE;
        if(mind_hunter)return P_LISTEN;
        if(mind_x>160&&mind_x<350)return P_CREEP;
        return P_CLIMB;
    case THEATER:
        if(mind_x<38)return P_BACK;
        if(AT_ROPE)return !mind_ground?P_DESCEND:mind_tape==TAPE_REC&&mind_tape_action?P_REC_HOLD:P_ROPE;
        if(AT_SCREEN){
            if(!AT_UPPER_SCREEN)return P_TAPE;
            if(mind_flags&SPLICED)return P_BOOTH;
            return mind_flags&BALCONY?P_DIAMOND_NOTE:P_LIGHT_NOTE;
        }
        if(mind_ground && mind_y==79 && near(373,9) && !(mind_flags&SPLICED))return P_MARK;
        if(mind_flags&SPLICED && mind_y==79)return P_FIND_BOOTH;
        if((mind_flags&BALCONY) && mind_y==79)return P_FOOTLIGHT;
        if(mind_y>83 && near(434,34))return P_FIND_SHEET;
        return P_BALCONY;
    case BOOTH:
        if(AT_LAMP && !(mind_flags&BEAM))return !mind_ground?P_DESCEND:mind_tape==TAPE_REC&&mind_tape_action?P_REC_HOLD:P_LAMP;
        if(mind_flags&BEAM)return P_EXIT_BOOTH;
        if(AT_MIRROR(0)||AT_MIRROR(1)||AT_MIRROR(2))return P_MIRROR;
        return AT_BOOTH_NOTE?P_TEACH:(mind_mask&1)?P_TRACE:P_FIND_PEDAL;
    case CLOCK:
        if(mind_flags&ESCAPED)return AT_SERVICE?P_HATCH:P_FIND_SERVICE;
        if(mind_flags&VOICE){
            uint8_t at_false=answer_side?AT_PIPE_L:AT_PIPE_R;
            if(at_false && mind_tape==TAPE_REC && mind_tape_action)return P_REC_HOLD;
            if(hunter_memory)return P_OUT;
            return at_false?(mind_ground?P_PIPE_REC:P_DESCEND):P_DECOY;
        }
        if(reply){
            if(heard_both && (AT_PIPE_L||AT_PIPE_R))return P_CHOOSE;
            if(heard_both&&AT_STRIKER)return P_AGAIN;
            return P_ANSWER;
        }
        if(AT_STRIKER)return P_STRIKE;
        if(AT_PIPE_L||AT_PIPE_R)return P_PIPE;
        return P_CONSOLE;
    case SPLICE:return AT_ROOF?P_HIGH:(mind_flags&LADDER)&&near(141,35)?P_FIND_ROOF:P_SPEED;
    case AISLE:case ROOF:
        if((mind_room==AISLE&&((mind_x>240&&mind_x<325)||(mind_x>486&&mind_x<559)))||
           (mind_room==ROOF&&mind_x>260&&mind_x<332))return P_LOW;
        return P_JUMP;
    case HATCH:return AT_HATCH?mind_reel?P_TOUCH:P_LATCH:P_FIND_HATCH;
    default:return P_WALK;
    }
}
static const char *tape_target(uint8_t action){
    switch(action){
    case LEVER:return "LEVER";
    case BALL:return "BALL";
    case ROPE:return "CURTAIN";
    case POWER:return "LAMP";
    case PIPE_L:return "LEFT PIPE";
    case PIPE_R:return "RIGHT PIPE";
    case PIPE_L|PIPE_R:return "BOTH PIPES";
    default:return "";
    }
}
static void knock_hud(uint8_t force){
    const char *prefix="YOU ";
    uint8_t a=rhythm[0],b=rhythm[1];
    uint8_t side=near(190,13)?1:near(275,13)?2:0;
    if(!force && side==last_signature)return;
    last_signature=side;
    if(side){
        prefix=side==2?"R   ":"L   ";
        if(side-1!=answer_side)a=b=21;
    }
    char row[21]="    +-------------- ";
    for(uint8_t i=0;i<4;++i)row[i]=prefix[i];
    a=(a+4)>>3;b=(b+4)>>3;
    row[4+a]='+';row[4+a+b]='+';
    row[5+a+b]=0;
    line(0,row);
}
void mind_hud(uint8_t force) BANKED {
    if(mind_room==CONTACT){
        if(force){
            line(0,"MAX / LUCAS?");
            line(1,"");
        }else if(mind_time==RADIO_REPLY){
            line(0,"LUCAS / MAX. I CAN");
            line(1,"HEAR YOU.");
        }else if(mind_time==RADIO_CUT){
            line(0,"LUCAS / MAX. I--");
            line(1,"");
        }
        return;
    }
    uint8_t p=prompt(),head=mind_tape;char top[21];uint8_t i=0;
    if(force||head!=last_head||mind_tape_action!=last_action){
        last_action=mind_tape_action;
        const char *a=mind_room==CONTACT?"LUCAS / MAX":mind_tape==TAPE_REC?"REC  ":mind_tape==TAPE_PLAY?"LOOP ":"";
        while(*a&&i<20)top[i++]=*a++;
        if(mind_room!=CONTACT){a=mind_tape_action?tape_target(mind_tape_action):names[mind_room];while(*a&&i<20)top[i++]=*a++;}
        top[i]=0;line(0,top);last_head=head;
    }
    if(mind_room==CLOCK&&reply&&!(mind_flags&VOICE)&&heard_both){
        /* Keep the signature to compare beside the pipe's own repeating flash. */
        knock_hud(force);
    }
    if(force||p!=last_prompt){line(1,prompts[p]);last_prompt=p;}
}
static uint8_t object_bits(uint8_t j){
    if(!(j&J_UP)||!mind_ground)return 0;
    switch(mind_room){
    case GRAVE:return AT_LEVER?LEVER:0;
    case GYM:return AT_BALL?BALL:0;
    case THEATER:return AT_ROPE?ROPE:0;
    case BOOTH:return AT_LAMP?POWER:0;
    case CLOCK:return AT_PIPE_L?PIPE_L:AT_PIPE_R?PIPE_R:0;
    default:return 0;
    }
}
static void capture(void){
    if(!mind_caught){mind_caught=32;if(mind_loss!=255)++mind_loss;mind_sound(4);}
}
static void cemetery(uint8_t up){
    if(up && AT_STONE){mind_note("BILLY HARGROVE","THE STONE IS WARM.",(mind_flags&WALKMAN)?"I HAVE MY WALKMAN.":"I SEE MY TAPE.");return;}
    if(up && AT_WALKMAN&&!(mind_flags&WALKMAN)){
        mind_flags|=WALKMAN;mind_commit();mind_sound(0);
        mind_note("SIDE B  /  WALKMAN","HOLD THE LEVER. LOOK","AT THE GATE AHEAD.");return;
    }
    if(mind_real&LEVER)lever_seen=1;
    if(!lever_taught && lever_seen && (mind_flags&WALKMAN) && !(mind_flags&GATE) &&
       near(173,15) && !release_ticks && mind_tape==TAPE_STOP){
        lever_taught=1;mind_note("LET GO. GATE SHUT.","B / HOLD UP / B","LET TAPE HOLD IT.");return;
    }
    if(mind_x>=258 && !(mind_flags&GATE)){mind_flags|=GATE;mind_commit();mind_sound(5);}
    if(up && AT_BIKE&&!(mind_flags&RADIO)){
        mind_flags|=RADIO;mind_commit();chime(5);
        mind_note("LUCAS'S WALKIE.","GYM.  NO... CINEMA.","BOTH VOICES ARE HIS.");return;
    }
    if(mind_x>=436 && (mind_flags&RADIO))mind_enter(CROSS,41);
}
static void crossing(uint8_t up){
    if(up&&AT_GYM)mind_enter(GYM,26);
    else if(up&&AT_HAWK)mind_enter(THEATER,25);
    else if(up&&AT_CLOCK){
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
        ball_heard=1;
        hunter_memory=45;
        if(!ball_age){ball_age=29;mind_sound(1);}
    }
    static const uint8_t bounce[30]={0,0,0,1,1,1,2,2,2,2,3,3,3,3,3,3,3,3,3,2,2,2,2,1,1,1,0,0,0,0};
    mind_ball_frame=bounce[ball_age];beast_listens=ball_age>=18;
    if(ball_age)--ball_age;if(hunter_memory)--hunter_memory;
    if(hunter_memory)follow_sound(114);
    else if(mind_x>150&&mind_x<365)follow_sound(mind_x);
    else if(!(mind_step&1))follow_sound(182);
    uint8_t covered=mind_duck&&mind_y>99&&mind_x>=179&&mind_x<=345;
    if(mind_x>162&&mind_x<359&&near(beast_x,covered?17:25)&&!hunter_memory){
        if(mind_hunter<22)++mind_hunter;
        if(mind_hunter==22 && mind_ground){
            mind_retry=!ball_heard?RETRY_EARLY:covered||mind_duck?RETRY_LATE:RETRY_NOISE;
            capture();
        }
    }else mind_hunter=0;
    if(up&&AT_TUNER){
        dial=tuned=tune_bad=0;mind_modal=4;tuner();return;
    }
    if(up&&AT_LADDER){
        mind_flags|=LADDER;mind_commit();mind_sound(3);
        mind_note("LADDER LATCHED.","THE UPPER EXIT NOW","REACHES THE ROOF.");return;
    }
    if(mind_x<=11)mind_enter(CROSS,91);
    else if(mind_x>=500)mind_enter(CROSS,130);
}
static void theater(uint8_t up){
    if(mind_ground && mind_y==79 && near(373,9) && !(mind_mask&8))mind_sound(8);
    if(!(mind_flags&BALCONY) && mind_x>=349 && mind_x<=365 && mind_y<=79 && (mind_mask&1)){
        mind_flags|=BALCONY;mind_commit();mind_sound(5);
    }
    if((mind_flags&BALCONY) && !(mind_flags&SPLICED)){
        if(!mind_on_mark)mark_ticks=0;
        else if(++mark_ticks==18){
            mind_flags|=SPLICED;mind_commit();mind_sound(3);
        }
    }
    if(up&&AT_SCREEN){
        if(AT_UPPER_SCREEN){
            if(mind_flags&SPLICED)mind_enter(BOOTH,22);
            else if(mind_flags&BALCONY)mind_note("THE MARK IS DARK.","STAND ON THE DIAMOND","AND WATCH SCREEN.");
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
        for(uint8_t i=0;i<3;i++)if(AT_MIRROR(i)){mind_mirrors^=1u<<i;mind_use=12;mind_sound(0);}
    }
    if(powered&&mind_mirrors==5&&!(mind_flags&BEAM)){
        mind_flags|=BEAM;mind_commit();mind_sound(3);
        mind_note("THE CLOCK DOOR LIT.","ACROSS THE STREET.","BACK TO THE CROSSING");
    }else if(up&&AT_BOOTH_NOTE){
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
        if(up&&AT_SERVICE){mind_enter(SPLICE,26);return;}
    }else if(mind_flags&VOICE){
        uint8_t decoy=answer_side?PIPE_L:PIPE_R;
        if(!pipe_age)pipe_action=mind_real|mind_echo;
        uint8_t ring=pipe_action && pulse_at(pipe_age,21,21);
        if(pipe_action && ++pipe_age==60)pipe_age=0;
        mind_rep0=ring&&(pipe_action&PIPE_L);
        mind_rep1=ring&&(pipe_action&PIPE_R);
        beast_listens=ring&&(pipe_action&decoy);
        if(ring&&(pipe_age==1||pipe_age==22||pipe_age==43)){
            mind_sound(beast_listens?9:2);
            if(beast_listens && hunter_memory<16)hunter_memory=16;
        }
        if(mind_echo&decoy)hunter_memory=180;
        if(hunter_memory)--hunter_memory;
        uint16_t target=hunter_memory?(answer_side?190:275):mind_x;
        follow_sound(target);
        if(mind_x>309 && near(beast_x,25) && !hunter_memory){if(++mind_hunter>=24){mind_retry=RETRY_PIPE;capture();}}else mind_hunter=0;
        if(mind_x>381&&hunter_memory){mind_flags|=ESCAPED;mind_commit();mind_sound(5);}
    }else{
        if(up&&AT_STRIKER){
            if(reply && !heard_both)return;
            if(reply){reply=0;last_head=255;knock_count=0;mind_rep0=mind_rep1=0;}
            if(knock_count){
                uint16_t dt=mind_time-beat_start;if(dt<8)dt=8;if(dt>56)dt=56;
                rhythm[knock_count-1]=dt;
            }
            beat_start=mind_time;++knock_count;mind_knocks=knock_count;mind_sound(2);mind_use=12;
            if(knock_count==3){
                uint8_t a=rhythm[0],b=rhythm[1];
                if((a>=15&&a<=28&&b>=15&&b<=28)||(a<=b+8&&b<=a+8)){
                    knock_count=mind_knocks=0;mind_note("BOTH COPIED THAT.","MAKE A NEW RHYTHM.","LEAVE ONE LONG GAP.");return;
                }
                answer_side=a>b;reply=1;reply_time=0;heard_both=0;last_signature=255;
            }
        }
        if(reply){
            uint16_t t=reply_time;
            if(++reply_time==354)reply_time=0;
            uint8_t a=t>=18 && t<180 && pulse_at(t-18,answer_side?21:rhythm[0],answer_side?21:rhythm[1]);
            uint8_t b=t>=180 && pulse_at(t-180,answer_side?rhythm[0]:21,answer_side?rhythm[1]:21);
            if(t>=186+(answer_side?rhythm[0]+rhythm[1]:42))heard_both=1;
            if(a&&!mind_rep0)mind_sound(answer_side?9:2);
            if(b&&!mind_rep1)mind_sound(answer_side?2:9);
            mind_rep0=a;mind_rep1=b;
            if(up && heard_both && (AT_PIPE_L||AT_PIPE_R)){
                uint8_t right=AT_PIPE_R;
                if(right==answer_side){
                    mind_flags|=VOICE;if(right)mind_flags|=RIGHT_PIPE;else mind_flags&=~RIGHT_PIPE;
                    mind_commit();mind_reset_tape();mind_sound(3);
                    mind_note("LUCAS. THE WAY OUT","IS RIGHT. LOOP THE","CLOCK TO DRAW IT OFF");
                }else{
                    mind_sound(4);mind_note("THAT IS THE CLOCK.","MATCH YOUR TIMING.","HEAR THE OTHER PIPE.");
                }
            }
        }else if(knock_count&&mind_time-beat_start>180){knock_count=mind_knocks=0;}
    }
    if(mind_x<=11)mind_enter(CROSS,245);
}
static void escape(uint8_t j,uint8_t up){
    if(mind_room==SPLICE){
        if(up&&AT_ROOF){mind_enter(ROOF,21);return;}
        if(mind_x>=307)mind_enter(AISLE,22);
    }else if(mind_room==AISLE||mind_room==ROOF){
        if(mind_y>133){capture();return;}
        uint16_t x=mind_x;
        uint8_t rail=mind_room==ROOF?(x>=302&&x<=327):((x>=292&&x<=324)||(x>=528&&x<=555));
        if(rail && (!(j&J_DOWN)||!mind_ground)){capture();return;}
        if(x>=mind_width[mind_room]-13)mind_enter(HATCH,30);
    }else if(mind_room==HATCH){
        if(AT_HATCH&&(j&J_UP)){
            if(mind_reel<65)++mind_reel;
            mind_use=12-(mind_reel>>3)%8;mind_pose=mind_reel<15?32:mind_reel<35?33:35;
            if(mind_reel==1)mind_sound(5);
            if(mind_reel==64){
                mind_flags|=FINISHED;mind_commit();mind_enter(CONTACT,80);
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
    if((act&~previous_act)&(POWER|ROPE|LEVER))mind_sound(0);
    switch(mind_room){
    case GRAVE:cemetery(up);break;case CROSS:crossing(up);break;
    case GYM:gym(up);break;case THEATER:theater(up);break;case BOOTH:booth(up);break;
    case CLOCK:clockroom(up);break;case CONTACT:break;default:escape(j,up);break;
    }
    previous_act=mind_real;
    fixture_state();
}
