"""Build native editor interchange data and route fixtures from the same layout as the game."""
from pathlib import Path
from lettering import GLYPHS
import json

ROOT = Path(__file__).resolve().parents[1]
# Left edge in world pixels, type, width. The intersection speed check follows the yield sign.
ROUTE = [
    (340,'grate',12), (655,'grate',16), (991,'cross',24), (1380,'flag',26), (1744,'grate',18),
    (2080,'cross',24), (2380,'flag',32), (2632,'grate',16), (2856,'grate',18), (3140,'flag',32),
    (3420,'cross',24), (3760,'grate',18), (3984,'flag',30),
    (4304,'log',16), (4584,'branch',36), (4856,'log',20), (5136,'branch',36),
    (5432,'cross',24), (5560,'log',16), (5640,'branch',30), (5720,'log',18),
    (5912,'branch',32)]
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
        'enum {GAP,LOW,YIELD};\nstatic const Mark marks[]={\n'+''.join(
        f'    {{{x},{dict(grate="GAP",log="GAP",flag="LOW",branch="LOW",cross="YIELD")[kind]},{w}}},\n'
        for x,kind,w in ROUTE)+'};\n#define MARK_COUNT (sizeof(marks)/sizeof(marks[0]))\n'
        f'#define FINISH {FINISH}u\n')
