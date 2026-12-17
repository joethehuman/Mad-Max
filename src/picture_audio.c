#pragma bank 199
#include "story_film.h"
#include "score.h"

/* Spotting sheet in displayed fields. A note, a little percussion or
   moving air, never two attacks on the same scanline. Each voice decays
   in hardware while we wait for a caption to be acknowledged. */
enum { END, MELODY, ANSWER, PEDAL, BASS, NOISE };
typedef struct { uint16_t at, period; uint8_t voice, shape; } Cue;
#define M(t,n,e) {t,N_##n,MELODY,e}
#define A(t,n,e) {t,N_##n,ANSWER,e}
#define W(t,n,l) {t,N_##n,PEDAL,l}
#define B(t,n,l) {t,N_##n,BASS,l}
#define X(t,p,e) {t,p,NOISE,e}
#define STOP {0,0,END,0}

static const Cue cemetery[]={
    /* The skating refrain pulls up out of the bass. On each new close-up
       take the floor a semitone lower. Withhold C5 until after the storm. */
    W(0,Eb4,230),M(10,Eb4,0x37),A(26,Bb3,0x25),
    M(42,G4,0x37),A(58,Eb4,0x25),W(66,Ab3,230),
    M(74,Bb4,0x37),A(90,G4,0x25),M(106,G4,0x36),
    X(114,0x64,0x24),B(122,C4,230),A(124,Eb4,0x35),
    M(138,G4,0x36),A(154,Bb4,0x35),M(170,D5,0x37),
    W(184,G4,62),A(186,Bb4,0x25),B(200,B3,180),
    M(202,Eb5,0x37),A(218,G4,0x35),M(234,D5,0x36),
    B(246,Bb3,205),X(251,0x73,0x24),A(254,Ab4,0x25),
    M(266,Bb4,0x37),A(282,F4,0x25),M(298,G4,0x36),
    B(310,A3,213),A(314,Eb4,0x36),M(330,Gb4,0x36),
    A(346,Eb4,0x35),M(362,D4,0x36),
    X(374,0x64,0x74),B(375,C4,165),M(380,C4,0x53),
    A(394,D4,0x43),X(402,0x55,0x52),B(405,D4,171),
    /* Ground, then the first slow peal from the other side. */
    X(442,0x63,0x33),W(458,D4,221),A(475,A3,0x25),
    M(488,D5,0x26),A(506,D4,0x25),W(514,Bb3,224),
    M(530,Bb4,0x26),A(548,F4,0x24),W(571,G3,121),
    M(573,G4,0x25),STOP
};
static const Cue dance[]={
    /* The last dance is still coming through the radio. Keep its eight
       fields per sixteenth until the bulbs go out. Leave MAXINE hanging. */
    X(0,0x32,0x33),W(2,F4,211),M(4,C5,0x36),A(18,F4,0x33),
    X(28,0x63,0x24),M(36,A4,0x36),A(42,C4,0x23),
    W(50,C4,63),M(60,F4,0x35),W(66,Bb3,167),A(74,D4,0x24),
    M(84,G4,0x35),A(98,F4,0x33),W(100,F4,151),
    M(108,A4,0x34),X(112,0x24,0x42),A(121,D4,0x33),
    X(135,0x24,0x42),M(143,F5,0x33),M(150,C5,0x33),X(151,0x24,0x53),
    B(160,Ab3,237),M(168,D5,0x36),A(184,D4,0x34),
    M(200,Bb4,0x36),A(216,F3,0x35),W(222,D4,187),
    M(232,Ab4,0x36),A(248,Ab3,0x35),M(264,D4,0x45),
    B(335,Bb3,159),M(351,Gb3,0x34),X(365,0x62,0x32),
    M(374,G2,0x64),W(381,C4,130),A(405,Db4,0x43),
    X(422,0x46,0x74),B(423,C4,203),M(432,Ab3,0x44),
    A(450,D3,0x33),W(475,D4,172),X(488,0x74,0x24),STOP
};
static const Cue arrival[]={
    /* A fragment of Eleven's four-note call, a whole step below the
       school. The answer comes back in E from behind the gym doors. */
    W(0,D4,232),A(15,A3,0x35),M(40,A4,0x36),
    M(64,G4,0x35),W(66,F4,199),M(80,F4,0x34),
    M(88,D4,0x37),A(103,A3,0x26),M(128,F4,0x34),
    A(140,C4,0x25),M(152,A4,0x35),W(163,Ab3,131),
    X(192,0x65,0x42),B(193,D4,155),A(201,Ab3,0x35),
    X(224,0x54,0x53),B(225,E4,152),M(227,Gb4,0x44),
    X(250,0x74,0x33),A(257,D4,0x34),
    W(285,C4,163),M(289,B4,0x44),X(303,0x43,0x21),
    M(309,A4,0x34),M(322,G4,0x33),X(323,0x43,0x21),
    B(328,E4,190),M(329,E4,0x46),X(344,0x43,0x21),
    A(351,B3,0x34),X(364,0x43,0x21),W(374,B3,72),STOP
};
static const Cue release[]={
    /* The first full Eb major answer. Let the melody hang in the air
       as Eleven holds the chord. Pick up Max's pulse as she runs. */
    X(0,0x64,0x44),B(1,Ab3,210),M(9,Eb4,0x45),
    A(25,C4,0x34),A(41,Eb4,0x34),X(52,0x53,0x44),
    W(55,Eb4,241),M(73,G4,0x46),A(89,Bb3,0x34),A(105,Eb4,0x34),
    M(121,Bb4,0x36),W(123,Ab3,228),M(145,C5,0x46),
    A(161,G4,0x35),M(177,Bb4,0x35),
    B(188,Bb3,220),M(193,G4,0x35),A(209,D4,0x35),
    M(225,F4,0x36),A(241,Bb3,0x24),
    B(244,C4,149),M(249,G4,0x45),A(266,Eb4,0x34),
    X(277,0x43,0x21),W(280,G4,51),B(284,C4,115),
    A(297,G4,0x33),X(301,0x43,0x21),M(312,Bb4,0x45),
    B(324,Ab3,141),X(329,0x43,0x21),A(343,Eb4,0x33),
    X(352,0x53,0x21),B(364,Bb3,138),M(373,G4,0x45),
    X(383,0x54,0x21),A(393,D4,0x34),B(404,C4,178),
    M(411,C4,0x46),A(437,G3,0x34),W(444,C4,89),STOP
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
        }
    }
    while(t++<length)story_emit(0);
}
