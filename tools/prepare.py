"""Single source of truth for the collision marks and the native scenery master."""
from pathlib import Path
from lettering import GLYPHS

ROOT = Path(__file__).resolve().parents[1]
FINISH = 8184
# First coordinate is the leading edge. Length is both drawn and checked in pixels.
# Clear stretches retain their journal indices so existing checkpoint saves still work.
SECTORS = (
    (('lip', 232, 12), ('rough', 402, 30), ('lip', 542, 16),
     ('clear', 733, 42), ('rough', 921, 28), ('gap', 1090, 20),
     ('lip', 1284, 14), ('rough', 1450, 36), ('gap', 1644, 30),
     ('clear', 1782, 40), ('lip', 1928, 14)),
    (('rough', 2112, 36), ('gap', 2270, 34), ('lip', 2420, 14),
     ('clear', 2570, 52), ('clear', 2622, 44), ('rough', 2826, 40),
     ('lip', 3006, 18), ('gap', 3200, 32), ('clear', 3292, 44),
     ('rough', 3510, 40), ('lip', 3660, 18), ('gap', 3806, 40),
     ('clear', 3912, 38)),
    (('lip', 4134, 14), ('gap', 4284, 40), ('rough', 4458, 36),
     ('low', 4610, 52), ('lip', 4720, 20), ('low', 4820, 44),
     ('gap', 5004, 48), ('rough', 5116, 30), ('lip', 5264, 12),
     ('gap', 5380, 20), ('low', 5520, 42), ('lip', 5652, 18),
     ('rough', 5770, 32), ('gap', 5872, 48)),
    (('rough', 6070, 36), ('low', 6218, 52), ('gap', 6320, 38),
     ('lip', 6520, 16), ('low', 6630, 42), ('gap', 6728, 42),
     ('rough', 6860, 36), ('low', 7070, 40), ('lip', 7190, 16),
     ('gap', 7340, 48), ('rough', 7574, 32), ('gap', 7700, 44),
     ('low', 7800, 50), ('lip', 8032, 18)),
)
ROUTE = [(x, kind, width) for sector in SECTORS for kind, x, width in sector]
# Indices used by the historical journal reader before format migration.
V4_MARKS = (0,1,2,3,4,5,7,8,9,10,11,12,13,15,16,17,18,19,20,21,22,24,25,26,27,28,30,31,32,33,34,35,36,37,38,39,40)
V3_MARKS = (0,1,3,4,7,9,11,14,16,17,19,21,24,26,27,30,32,34,35,36,37,37,39)

def rise_at(x):
    return max(0, *(min(top, (x-start)//9, (end-x)//9) for start,end,top
                    in ((4208,4600,9), (4776,5192,13), (5392,5824,10))))

if __name__ == '__main__':
    out = ROOT/'build'
    out.mkdir(exist_ok=True)
    heights = [rise_at(x) for x in range(4032,5969)]
    csv = lambda values: ','.join(map(str, values))
    (out/'deck.lua').write_text('return {'+csv(heights)+'}')
    (ROOT/'src/deck.h').write_text('static const uint8_t deck_height[]={'+csv(heights)+'};\n')
    (out/'glyphs.lua').write_text('return {\n'+''.join(f'["{ch}"]="{bits}",\n' for ch,bits in GLYPHS.items())+'}\n')
    (ROOT/'src/course.h').write_text(
        'typedef struct {uint16_t x; uint8_t kind,width;} Mark;\n'
        'enum {GAP,LOW,ROUGH,LIP,CLEAR};\nstatic const Mark marks[]={\n'
        + ''.join(f'    {{{x},{kind.upper()},{w}}},\n' for x,kind,w in ROUTE)+'};\n'
        +'static const uint8_t v4_ride_mark[]={'+csv(V4_MARKS)+'};\n'
        +'static const uint8_t v3_ride_mark[]={'+csv(V3_MARKS)+'};\n'
        +'#define MARK_COUNT (sizeof(marks)/sizeof(marks[0]))\n'
        +f'#define FINISH {FINISH}u\n')
