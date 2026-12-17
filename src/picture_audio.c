#pragma bank 199
#include "story_film.h"
#include "score.h"

/* Spotting sheet in displayed fields. Write at most one cue per field.
   A sustained 0x10 pulse must give way to a decaying note on that same
   channel before any caption hold or cut. */
enum { END, MELODY, ANSWER, PEDAL, BASS, NOISE, PITCH };
typedef struct { uint16_t at, period; uint8_t voice, shape; } Cue;
#define M(t,n,e) {t,N_##n,MELODY,e}
#define A(t,n,e) {t,N_##n,ANSWER,e}
#define W(t,n,l) {t,N_##n,PEDAL,l}
#define B(t,n,l) {t,N_##n,BASS,l}
#define X(t,p,e) {t,p,NOISE,e}
/* Change the first pulse period without restarting the envelope. */
#define P(t,n,d) {t,N_##n+(d),PITCH,0}
#define STOP {0,0,END,0}

static const Cue cemetery[]={
    /* The red door and the grave share a tritone. A low D is already
       under her when the close-up cuts in. The Ab stays behind. */
    B(0,D3,243),M(1,Ab3,0x10),A(2,D3,0x46),X(4,0x65,0x34),
    A(34,Eb4,0x26),W(56,D3,195),M(66,Ab3,0x26),A(73,D4,0x26),
    /* Lift. Bend one held D up a semitone against a fixed low D.
       The pitch reaches Eb at full extension without a second attack. */
    B(103,D3,236),M(104,D4,0x10),A(106,D3,0x36),
    P(128,D4,1),P(136,D4,2),A(139,Ab3,0x26),P(143,D4,3),P(149,D4,5),
    B(157,D3,232),P(158,D4,7),P(165,D4,9),P(172,D4,11),
    P(178,D4,13),A(181,D4,0x26),P(184,D4,15),P(190,D4,17),
    P(196,D4,19),P(202,D4,21),P(208,D4,23),W(211,D3,145),
    P(214,Eb4,0),M(219,Eb4,0x36),
    /* Lucas reaches. The low end slips a half-step at a time. */
    B(247,Bb3,183),X(248,0x64,0x33),M(254,F3,0x36),
    A(281,Ab3,0x25),B(296,A3,193),M(301,Eb4,0x36),
    A(324,D4,0x25),B(343,Ab3,119),M(349,D3,0x47),
    X(374,0x64,0x64),B(375,D3,127),A(376,Ab3,0x43),
    X(394,0x54,0x52),M(397,Eb4,0x33),
    /* Blue. The first notes of the clock in the other cemetery. */
    W(434,D3,246),M(459,D4,0x37),A(479,D4,0x16),
    W(501,Bb3,223),M(511,Bb3,0x37),W(559,G3,161),M(563,G3,0x36),STOP
};
static const Cue dance[]={
    /* A dance heard from the far end of the room. Take it apart
       with the lights, one voice at a time. */
    W(0,F4,218),M(4,C5,0x27),A(25,F4,0x15),
    M(36,A4,0x36),W(57,C4,168),M(68,F4,0x27),
    A(92,C4,0x25),W(103,D4,157),M(107,E4,0x25),
    X(118,0x23,0x21),X(139,0x24,0x31),
    /* The same D and Ab as the first possession. */
    B(151,D3,242),M(152,Ab3,0x10),A(153,D3,0x46),
    W(207,D3,198),A(211,Eb4,0x26),M(221,Ab3,0x26),
    B(259,Ab3,159),M(264,D3,0x37),
    /* Let everything decay before the dialogue can hold. */
    W(324,D3,171),A(343,Ab3,0x25),X(365,0x62,0x32),
    M(374,G2,0x54),B(382,C4,159),A(386,Db4,0x33),
    X(409,0x46,0x54),B(414,C4,166),M(421,Ab3,0x44),
    A(450,D3,0x26),W(465,D4,184),X(482,0x74,0x24),STOP
};
static const Cue arrival[]={
    /* Eleven's B A G E an octave down. Give her first note a
       faint echo, then let "Max?" go unanswered. */
    W(0,E3,245),M(6,B3,0x37),A(22,B3,0x17),
    M(48,A3,0x37),W(57,E3,237),
    W(119,E3,225),M(131,G3,0x37),A(155,D4,0x17),
    M(174,E3,0x37),
    /* A low vibration behind the doors. Carry it onto the first
       steps down the hall, leaving the beat for the fight. */
    W(213,D3,244),M(214,Ab3,0x10),A(217,D3,0x26),
    X(224,0x65,0x22),A(242,Eb4,0x17),M(262,Ab3,0x25),
    W(285,E3,232),M(292,B3,0x37),A(316,G3,0x16),
    W(339,B3,170),M(342,A3,0x26),A(369,E3,0x16),STOP
};
static const Cue release[]={
    /* Eleven is still holding him back. Don't resolve at the fall.
       Give Max a low answer as she looks up. */
    B(0,C4,195),M(3,G3,0x37),A(25,Ab3,0x26),
    X(49,0x63,0x34),B(50,Ab3,209),M(59,Eb4,0x27),A(86,C4,0x25),
    W(104,G3,239),M(117,G3,0x37),A(141,D4,0x26),
    B(163,C4,221),M(169,Eb4,0x37),A(201,G3,0x26),
    W(218,G3,135),
    /* Max takes over when she turns to run. */
    B(244,C4,141),M(249,Eb4,0x37),M(273,G4,0x36),
    W(282,G4,68),B(295,Ab3,152),M(297,Bb4,0x36),
    A(315,Eb4,0x25),M(321,G4,0x36),B(336,Bb3,121),
    M(345,C5,0x46),X(358,0x43,0x21),A(369,Bb4,0x25),
    B(376,C4,182),M(390,G4,0x36),X(396,0x43,0x21),
    M(416,Eb4,0x36),W(431,G3,115),A(446,C4,0x25),STOP
};
static const Cue capture[]={
    /* A false resolution. Let the light die out before the line,
       then double the pulse as the root tightens around her shoes. */
    W(0,Ab3,223),X(8,0x54,0x32),M(14,Bb4,0x35),A(42,G4,0x36),
    W(65,D4,229),M(83,B3,0x35),X(115,0x74,0x33),
    B(152,D4,242),A(155,Ab3,0x36),M(192,E3,0x45),
    B(228,Db4,200),M(230,G3,0x46),X(255,0x74,0x23),
    B(282,C4,144),X(301,0x35,0x53),A(309,Db4,0x35),
    B(324,C4,97),M(336,Gb3,0x44),X(350,0x66,0x33),
    X(361,0x46,0x74),B(362,C4,124),A(373,Ab3,0x44),
    B(394,B3,99),M(401,D4,0x45),X(419,0x53,0x43),
    B(426,Bb3,99),M(437,Db4,0x44),X(442,0x45,0x43),
    B(451,A3,77),A(460,Gb3,0x34),B(477,Ab3,67),X(482,0x65,0x44),
    B(501,G3,72),M(505,C3,0x54),X(529,0x36,0x32),
    W(537,G3,170),X(572,0x34,0x21),
    X(611,0x55,0x53),M(627,Gb3,0x32),W(628,D4,165),X(635,0x77,0x22),
    A(669,G3,0x25),W(705,C4,183),M(722,Eb4,0x35),
    A(761,C4,0x34),W(788,Ab3,214),M(818,G4,0x35),STOP
};

static const Cue reunion[]={
    /* The gale subsides. The bedside player answers Bb-G-C with the
       original Bb-G-Eb / G-C figure as Max opens her eyes. */
    X(0,0x64,0x32),W(1,Eb4,236),M(3,Bb4,0x36),X(15,0x64,0x22),
    M(33,G4,0x36),A(46,Eb4,0x26),M(63,Eb4,0x36),X(78,0x54,0x12),
    W(90,Ab3,209),M(120,G4,0x36),A(144,Eb4,0x26),
    M(165,C4,0x36),W(166,C4,212),A(195,G4,0x25),
    W(223,Ab3,229),M(240,C4,0x36),A(262,Eb4,0x36),
    M(284,G4,0x36),W(300,Bb3,221),A(312,F4,0x36),
    M(335,Bb4,0x36),W(362,Eb4,240),A(364,G4,0x36),
    M(382,Eb4,0x47),A(406,Bb4,0x26),W(429,Ab3,212),
    M(448,C5,0x36),A(476,G4,0x26),W(502,C4,223),
    M(521,Eb4,0x37),A(544,G4,0x25),W(568,Eb4,224),
    M(591,Bb3,0x27),A(629,Eb4,0x26),STOP
};

void story_emit(uint8_t value) NONBANKED;
void picture_score(uint8_t scene,uint16_t length){
    static const Cue *const score[STORY_COUNT]={
        cemetery,dance,release,capture,0,reunion,arrival
    };
    const Cue *cue=score[scene];
    uint16_t t=0;
    for(;cue->voice;cue++){
        while(t<cue->at){story_emit(0);++t;}
        uint16_t pitch=cue->period;
        uint8_t shape=cue->shape;
        switch(cue->voice){
            case MELODY:bell(pitch,shape);break;
            case ANSWER:pluck(pitch,shape);break;
            case PEDAL: round_note(pitch,shape,SOFT);break;
            case BASS:  round_note(pitch,shape,FULL);break;
            case NOISE: grit(pitch,shape);break;
            case PITCH:
                APU_WRITE(NR13_REG,pitch);
                APU_WRITE(NR14_REG,pitch>>8);
                break;
        }
    }
    while(t++<length)story_emit(0);
}
