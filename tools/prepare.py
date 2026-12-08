"""Build native editor interchange data and route fixtures from the same layout as the game."""
from pathlib import Path
from lettering import GLYPHS
import json

ROOT = Path(__file__).resolve().parents[1]
# Left edge, visual fixture, and playable width in world pixels.
BASE_ROUTE = [
    # School: learn each input alone, then string together the first two.
    (204,'grate',16), (418,'flag',34), (635,'cross',22),
    (856,'grate',54), (996,'flag',28), (1216,'grate',56),
    (1398,'flag',40), (1632,'cross',24), (1750,'grate',20), (1874,'flag',32),
    # Main Street: short-long pairs and fast crossings between storefronts.
    (2088,'grate',22), (2192,'flag',30), (2410,'cross',24),
    (2540,'grate',60), (2774,'flag',52), (2910,'grate',22), (3004,'flag',34),
    (3184,'cross',24), (3312,'grate',50), (3454,'flag',36),
    (3696,'grate',18), (3808,'grate',58), (3952,'flag',36),
    # Creek: downhill approaches, a chute, and the final short/low/long line.
    (4170,'log',22), (4290,'branch',40), (4502,'log',54), (4670,'branch',52),
    (4840,'cross',24), (4968,'log',22), (5054,'branch',34),
    (5210,'log',60), (5452,'branch',36), (5600,'cross',28),
    (5728,'log',20), (5814,'branch',32), (5940,'log',62)]
# Keep the old checkpoint order while inserting a few new decisions between them.
ROUTE = sorted(BASE_ROUTE + [(1110,'grate',16), (2298,'grate',50),
                             (3596,'block',30), (4400,'log',18)])
V4_MARKS = [0] + [ROUTE.index(m)+1 for m in BASE_ROUTE]
# World positions at which the v3 cartridge resumed each saved obstacle.
V3_RESUMES = (34,355,674,1018,1409,1765,2107,2415,2651,2877,3175,3447,
              3781,4017,4323,4623,4879,5175,5459,5579,5673,5741,5947)
FINISH = 6144
def rise_at(x):
    # Three shallow timber arches. The final approach descends into the trick line.
    return max(0,*(min(top,(x-start)//9,(end-x)//9)
                   for start,end,top in ((4208,4600,9),(4776,5192,13),(5392,5824,10))))
if __name__ == '__main__':
    out=ROOT/'build'
    out.mkdir(exist_ok=True)
    heights=[rise_at(x) for x in range(4032,5969)]
    (out/'deck.lua').write_text('return {'+','.join(map(str,heights))+'}')
    (ROOT/'src/deck.h').write_text('static const uint8_t deck_height[]={'+','.join(map(str,heights))+'};\n')
    (out/'glyphs.lua').write_text('return {\n'+''.join(f'["{ch}"]="{bits}",\n' for ch,bits in GLYPHS.items())+'}\n')
    (out/'course.lua').write_text('return {\n'+''.join(f'{{{x},"{kind}",{width}}},\n' for x,kind,width in ROUTE)+'}\n')
    (ROOT/'src/course.h').write_text('typedef struct {uint16_t x; uint8_t kind,width;} Mark;\n'
        'enum {GAP,LOW,YIELD,BLOCK};\nstatic const Mark marks[]={\n'+''.join(
        f'    {{{x},{dict(grate="GAP",log="GAP",flag="LOW",branch="LOW",cross="YIELD",block="BLOCK")[kind]},{w}}},\n'
        for x,kind,w in ROUTE)+'};\n'
        'static const uint8_t v4_ride_mark[]={'+','.join(map(str,V4_MARKS))+'};\n'
        'static const uint8_t v3_ride_mark[]={'+','.join(
            str(sum(x+w<=resume for x,k,w in ROUTE)) for resume in V3_RESUMES)+'};\n'
        '#define MARK_COUNT (sizeof(marks)/sizeof(marks[0]))\n'
        f'#define FINISH {FINISH}u\n')
