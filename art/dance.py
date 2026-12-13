"""The Snow Ball seen twice, first in memory and later during the fight."""
from illustration import Plate, save_layers, ART

# Common hardware colours occupy the same roles in both lights. A and B are
# the only two colours in the live path of the chest-height vine.
I,A,B,C,D,E,F,G,V,R,S,T,U,Z = range(14)


def ceiling(p):
    p.box(0,0,159,47,A)
    p.box(0,0,159,8,I)
    for x in range(0,160,32):
        p.line(B,x,0,x+8,7,x+16,0,x+24,7,x+32,0,width=2)
        p.line(A,x+16,0,x+16,7,width=2)
    p.line(B,0,7,159,7)
    p.line(I,0,8,159,8)
    # Two lamps and paired strings of small, evenly spaced bulbs.
    for x in (39,119):
        p.line(I,x,8,x,12)
        p.poly(I,x-7,15,x-3,11,x+3,11,x+7,15,x+6,16,x-6,16)
        p.line(S,x-5,14,x+5,14)
        p.line(T,x-4,15,x+4,15)
    for side in (1,-1):
        def q(u):
            return u if side==1 else 159-u
        p.line(I,q(15),10,q(26),16,q(38),20,q(46),20,q(57),17,q(68),10,q(73),8)
        for x,y in ((17,12),(22,15),(27,18),(33,20),(39,21),(45,21),
                    (51,20),(57,18),(62,15),(67,12),(71,9)):
            p.box(q(x),y,q(x)+1,y+1,T)
            p.dot(q(x),y+2,S)
    # Backboard, metal rim and hanging net.
    p.box(32,27,55,41,I)
    p.box(33,28,54,40,B)
    p.line(C,34,28,53,28)
    p.frame(39,34,48,39,A)
    p.line(I,37,40,50,40,width=2)
    for u in (39,43,47):p.line(B,u,42,u+(43-u)//2,46)
    p.line(B,41,46,45,46)
    p.line(C,38,40,49,40)
    p.line(I,40,44,46,44)
    # Hanging stars on separate threads, spaced clear of the ball.
    for x,y in ((22,31),(60,38),(100,34),(117,41),(135,28)):
        p.line(I,x,8,x,y-5)
        p.stamp(x-4,y-5,[T,S],('....0....','....0....','..1.0.1..','...000...',
                   '.0000011.','...011...','..1.1.1..','....1....','....1....'))


def globe(p):
    # Mirrored rows narrow toward the poles. Two coherent highlight bands
    # read as a sphere without substituting isolated flecks for shading.
    p.line(I,79,8,79,18,width=2)
    p.box(77,16,82,19,I)
    p.oval(67,18,92,43,I)
    p.oval(68,19,91,42,U)
    p.poly(A,89,24,91,28,91,33,89,37,86,40,82,42,77,42,73,40,
           79,39,83,37,86,34,88,29)
    p.poly(Z,70,26,74,22,79,20,82,21,78,24,75,28,74,33,71,32)
    p.poly(Z,81,32,86,31,84,35,81,36)
    for y,x in ((22,73),(27,69),(33,69),(38,72)):
        p.line(I,x,y-1,75,y,84,y,159-x,y-1)
    p.line(I,79,19,79,42)
    p.line(I,74,20,72,27,72,33,75,40)
    p.line(I,85,20,87,27,87,33,84,40)
    p.line(U,82,40,86,38)
    p.line(Z,74,21,77,20)
    p.line(Z,77,29,77,31)
    p.box(83,23,84,24,Z)
    p.line(I,73,40,76,41)
    p.line(U,87,32,89,32)


def curtains(p,memory):
    for x,d in ((0,1),(159,-1)):
        p.poly(V,x,8,x+15*d,8,x+15*d,18,x+12*d,30,x+7*d,43,
               x+8*d,47,x,47,edge=I)
        p.line(I,x+6*d,9,x+5*d,28,x+3*d,41,width=2)
        p.line(I,x+12*d,9,x+11*d,22,x+6*d,39)
        p.line(R,x+9*d,10,x+8*d,24,x+5*d,36,width=2)
        p.line(R,x+2*d,9,x+2*d,25)
        p.line(R,x,43,x+7*d,43,width=2)
        # The lower fabric falls into the shadow below the cornice.
        p.poly(D,x,48,x+8*d,48,x+14*d,86,x,86,edge=I)
        p.line(I,x+3*d,49,x+6*d,85,width=2)
        if memory:p.line(E,x+6*d,54,x+10*d,83)


def court(p,memory):
    end=127 if memory else 119
    p.box(0,88,159,end,A)
    p.line(B,0,88,159,88)
    p.line(B,0,94,159,94)
    p.oval(49,98,110,116,A,B)
    p.line(B,79,89,79,end)
    for x,d in ((0,1),(159,-1)):
        p.line(B,x+38*d,89,x+16*d,117)
        p.line(B,x,109,x+21*d,109)
        p.line(B,x,117,x+23*d,117)
        p.line(B,x+4*d,109,x+12*d,95)
        p.line(B,x+20*d,109,x+33*d,95)
    p.line(B,0,118,159,118)
    if memory:
        p.shade((0,88,159,end),(A,G),(B,F))
        for x in (39,119):
            p.line(S,x,90,x,100,width=2)
            p.line(S,x-2,92,x+3,92)
            p.line(S,x-1,111,x+1,111)
            p.line(S,x-1,107,x+2,107)
            p.line(S,x,105,x,104)
            p.line(S,x-1,116,x,116)
            p.line(S,x+2,97,x+3,97)
        for x in (3,12,17,142,148,156):
            p.line(F,x,89,x,91+(x%4))
        p.line(S,73,91,85,91)
        p.line(S,75,93,82,93,width=2)
        p.line(S,77,96,81,96)
        p.line(S,76,102,84,102)
        p.line(S,78,111,81,111)


def gym(p):
    p.box(0,0,159,127,A)
    p.layer('Dance floor')
    p.line(I,0,50,159,50,width=2)
    p.line(B,16,53,143,53)
    p.box(20,55,139,87,I)
    for y in (56,64,72,80):
        p.box(22,y,137,y+5,G)
        p.line(F,22,y+4,137,y+4,width=2)
        p.line(S,24,y,135,y)
        for u in (40,79,118):p.line(I,u,y,u,y+6,width=2)
    ceiling(p)
    p.layer('Winter decorations')
    globe(p)
    curtains(p,True)
    court(p,True)
