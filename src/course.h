typedef struct {uint16_t x; uint8_t kind,width;} Mark;
enum {GAP,LOW,YIELD};
static const Mark marks[]={
    {340,GAP,12},
    {655,GAP,16},
    {991,YIELD,24},
    {1380,LOW,26},
    {1744,GAP,18},
    {2080,YIELD,24},
    {2380,LOW,32},
    {2632,GAP,16},
    {2856,GAP,18},
    {3140,LOW,32},
    {3420,YIELD,24},
    {3760,GAP,18},
    {3984,LOW,30},
    {4304,GAP,16},
    {4584,LOW,36},
    {4856,GAP,20},
    {5136,LOW,36},
    {5432,YIELD,24},
    {5560,GAP,16},
    {5640,LOW,30},
    {5720,GAP,18},
    {5912,LOW,32},
};
#define MARK_COUNT (sizeof(marks)/sizeof(marks[0]))
#define FINISH 6144u
