#pragma bank 57
#include "music.h"
#include "score.h"
#include <string.h>

typedef struct {
    const MusicRow *rows;
    uint8_t bank, steps, bars, loop, even, odd;
} MusicCue;
typedef struct { uint8_t duty, env, scoop, depth; } Voice;
typedef struct { uint8_t poly, env, length, tail; } Drum;
#include "score_index.inc"

uint8_t music_request, hold_first, hold_second, hold_noise;
uint8_t score_cue, score_bar, score_step;
static const MusicCue *song;
static const MusicRow *cursor;
static MusicRow row;
static uint8_t wait, last;
static uint16_t low_end;
static uint8_t noise_tail, noise_wait;

typedef struct {
    uint16_t pitch;
    uint8_t age, depth, scoop;
} Modulation;
static Modulation first, second;

static void select_cue(uint8_t cue){
    score_cue=cue;
    song=&cues[cue];
    cursor=song->rows;
    score_bar=score_step=0;
}

/* All note arithmetic is done at build time. Stay in the foreground.
   The brief switch for one eight-byte row neither owns a video interrupt
   nor competes with the register queue used by the films. */
static void fetch_row(uint8_t bank, const MusicRow *src) NONBANKED {
    uint8_t old=CURRENT_BANK;
    SWITCH_ROM(bank);
    memcpy(&row,src,sizeof(row));
    SWITCH_ROM(old);
}

void music_resync(void) BANKED {
    last=(uint8_t)sys_time;
    first.age=second.age=0;
    low_end=noise_tail=0;
    hold_first=hold_second=hold_noise=0;
}
void music_start(uint8_t cue) BANKED {
    music_resync();
    music_request=cue;
    select_cue(cue);
    wait=0;
}

/* Only change period while bending. A hardware retrigger here would
   restart the envelope and put a click on every modulation point. */
static void pulse(uint16_t note, Modulation *m, uint8_t elapsed, uint8_t guard){
    uint8_t one=m==&first;
    if(guard){m->age=0;return;}
    if(note==1){
        m->age=0;
        if(one)rest_bell();
        else{NR21_REG=0x3f;NR22_REG=0x08;NR24_REG=0xc0;}
        return;
    }
    uint16_t pitch;
    uint8_t fire=0;
    if(note){
        const Voice *v=&sounds[note>>11];
        pitch=m->pitch=note&2047u;
        m->depth=v->depth;
        m->scoop=((2048u-pitch)*v->scoop)>>8;
        m->age=(m->depth||m->scoop)?1:0;
        pitch-=m->scoop;
        /* Cap a rising envelope at 64 length clocks. A scene cut may
           arrive just before its written release. */
        fire=(v->env&8)?0xc0:0x80;
        if(one){
            NR10_REG=0;NR11_REG=v->duty;NR12_REG=v->env;
        }else{
            NR21_REG=v->duty;NR22_REG=v->env;
        }
    }else{
        if(!m->age)return;
        uint8_t age=m->age+elapsed;
        m->age=age;
        pitch=m->pitch;
        if(m->scoop){
            if(age==2)pitch-=m->scoop>>2;
            else m->scoop=0;
        }else if(age<13)return;
        else if(age>=32 || !m->depth)m->age=0;
        else{
            static const int8_t vibrato[]={0,1,2,2,1,0,-1,-2,-2,-1};
            int8_t amount=vibrato[(age-13)%10];
            if(m->depth==1)amount/=2;
            pitch+=amount;
        }
    }
    if(one){
        NR13_REG=pitch;NR14_REG=fire|(pitch>>8);
    }else{
        NR23_REG=pitch;NR24_REG=fire|(pitch>>8);
    }
}

static void bass(uint16_t note){
    if(!note){
        if(low_end){
            NR33_REG=low_end;
            NR34_REG=0x40|(low_end>>8);
            low_end=0;
        }
        return;
    }
    uint16_t f=note&2047u;
    low_end=0;
    /* A one-field pitched attack gives the downbeat weight, even when
       the noise channel has gone to a wheel, a vine or a moving stone. */
    if(note&0x4000u){
        low_end=f;
        f=1024u+(f>>1);
    }
    NR31_REG=0-row.gate;
    NR32_REG=(note&0x8000u)?SOFT:FULL;
    NR33_REG=f;
    NR34_REG=0xc0|(f>>8);
}

static void advance(void){
    if(++score_step==song->steps){
        score_step=0;
        if(++score_bar==song->bars){
            score_bar=song->loop;
            cursor=song->rows+(uint16_t)score_bar*song->steps;
        }
    }
}

static uint8_t remaining(uint8_t count,uint8_t n){
    return count>n?count-n:0;
}

void music_tick(void) BANKED {
    uint8_t now=(uint8_t)sys_time,elapsed=now-last;
    last=now;
    if(!elapsed && wait)return;
    /* Resume resets the clock. Retry starts a new cue. Count render stalls
       and hit stops in displayed fields. Never fire overdue notes in a burst. */
    if(elapsed>24)elapsed=1;
    uint8_t due=elapsed>=wait;
    if(due){
        uint8_t late=wait?elapsed-wait:0;
        for(;;){
            if(!score_step && music_request!=score_cue)select_cue(music_request);
            uint8_t duration=score_step&1?song->odd:song->even;
            const MusicRow *src=cursor++;
            if(late<duration){
                wait=duration-late;
                fetch_row(song->bank,src);
                advance();
                break;
            }
            late-=duration;
            advance();
        }
    }else wait-=elapsed;
    if(due || first.age)pulse(due?row.first:0,&first,elapsed,hold_first);
    if(due || second.age)pulse(due?row.second:0,&second,elapsed,hold_second);
    if(due || low_end)bass(due?row.bass:0);
    if(hold_noise)noise_tail=0;
    else if(due && row.drum){
        const Drum *d=&kit[row.drum];
        NR41_REG=d->length;NR42_REG=d->env;
        NR43_REG=d->poly;NR44_REG=0xc0;
        noise_tail=d->tail;
        noise_wait=2;
    }else if(noise_tail){
        noise_wait=remaining(noise_wait,elapsed);
        if(!noise_wait){NR43_REG=noise_tail;noise_tail=0;}
    }
    hold_first=remaining(hold_first,elapsed);
    hold_second=remaining(hold_second,elapsed);
    hold_noise=remaining(hold_noise,elapsed);
}
