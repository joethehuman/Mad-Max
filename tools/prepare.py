"""Single source of truth for the collision marks and the native scenery master."""
from pathlib import Path
from lettering import GLYPHS

ROOT = Path(__file__).resolve().parents[1]
FINISH = 8184
# Ground marks specify their drawn and checked span. Bird marks locate each flight.
# Clear stretches retain their journal indices so existing checkpoint saves still work.
SECTORS = (
    # Learn each action in isolation. After the second gravel bed,
    # tuck on landing and come up in time for the next small pop.
    (('rubble', 232, 12), ('bird', 438, 22), ('rough', 610, 30),
     ('rubble', 799, 16), ('rough', 990, 28), ('bird', 1160, 22),
     ('rubble', 1290, 14), ('rough', 1446, 36), ('rubble', 1636, 22),
     ('clear', 1782, 40), ('rubble', 1864, 14)),
    # Two low flights framing a stone, then room to build speed.
    (('rough', 2070, 36), ('bird', 2220, 22), ('rubble', 2328, 14),
     ('bird', 2478, 22), ('clear', 2622, 44), ('rough', 2760, 40),
     ('rubble', 3006, 18), ('bird', 3216, 22), ('clear', 3292, 44),
     ('rough', 3464, 40), ('bird', 3616, 22), ('rubble', 3728, 22),
     ('clear', 3912, 38)),
    # Leave the deck's four openings intact. Separate the launches on
    # both sides of each swoop and allow a full landing before the last gap.
    (('cones', 4056, 32), ('gap', 4284, 40), ('rough', 4428, 36),
     ('bird', 4576, 22), ('rubble', 4680, 20), ('bird', 4830, 22),
     ('gap', 5004, 48), ('rough', 5132, 30), ('rubble', 5256, 12),
     ('gap', 5380, 20), ('bird', 5510, 22), ('rubble', 5616, 18),
     ('rough', 5740, 32), ('gap', 5872, 48)),
    # Tighten the rhythm beyond the last checkpoint. The final bird
    # reveals a small jump with a clear runout to the gate.
    (('rough', 6082, 36), ('bird', 6264, 22), ('rubble', 6370, 22),
     ('rubble', 6506, 16), ('bird', 6676, 22), ('rubble', 6784, 22),
     ('rough', 6958, 36), ('bird', 7112, 22), ('rubble', 7228, 16),
     ('bird', 7396, 22), ('rubble', 7500, 22), ('rough', 7740, 32),
     ('bird', 7888, 22), ('rubble', 7992, 16)),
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
        'enum {GAP,BIRD,ROUGH,RUBBLE,CLEAR,CONES};\nstatic const Mark marks[]={\n'
        + ''.join(f'    {{{x},{kind.upper()},{w}}},\n' for x,kind,w in ROUTE)+'};\n'
        +'static const uint8_t v4_ride_mark[]={'+csv(V4_MARKS)+'};\n'
        +'static const uint8_t v3_ride_mark[]={'+csv(V3_MARKS)+'};\n'
        +'#define MARK_COUNT (sizeof(marks)/sizeof(marks[0]))\n'
        +f'#define FINISH {FINISH}u\n')
