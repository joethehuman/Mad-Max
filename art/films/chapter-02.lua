-- At the throw, the ball-room master has four optical in-betweens
-- where face, wrist, zipper and foot briefly double. Register clean
-- adjacent drawings at the arc's individual contact points.
local near,far,cast,first=crop(85),crop(117),crop(99),crop(91)
local function piece(source,dx,dy,x,y,r,b)
  for v=y,b do for u=x,r do pt(u+dx,v+dy,source:getPixel(u,v)) end end
end
canvas(92,"Vecna • maintain the reach")
piece(first,0,0,65,43,103,62)
local dusk,edge,deep,blue,cobalt,mid,dull=palette("0d1228 17172d 0c2551 114577 16609a 195389 505454")
local skin={o=hex(0x3c1b27),s=hex(0x71342b),b=hex(0xa44e30),m=hex(0xca7440),h=hex(0xe08d50)}
local function crown(dx,dy)
  local hair={a=hex(0x321829),b=hex(0x67241a),c=hex(0x8d3317),
    d=hex(0xa54620),e=hex(0xc35a22),f=hex(0xdc7634)}
  stamp(32+dx,17+dy,{
    "....aaaaa...............","...bcccccba.............",
    "..bcdeeedcbba.aa........",".bcdeedcccbbccccbaa.....",
    ".bcedccbccdddeeeddcba...","acddccbcdeeeddddddccba..",
    "acdccbcddedccccccddccba.","acccbbcdedccbbbcccddccb.",
    "acbbbccedcc.....bccddcba","accbbcedcc........bcdccb",
    "accbbcddc..........bccc.","acbbbcdc.............b..",
    "abcbbcd.................","abcbbcc.................",
    "abcbbc..................","abbab...................",
    ".abbb...................",".abb....................",
    ".ab.....................","..a....................."
  },hair)
end
local arc={
 -- cel, head delta, sleeve at chest, far wrist, near hand, back foot
 {95,  16,14, 55,57,77,60,38,55,54,109},
 {96,  12,10, 51,52,75,56,33,49,52,106},
 {97,   8, 6, 47,49,72,51,28,45,50,104},
 {98,   4, 3, 42,45,69,48,24,41,47,102},
}
for _,p in ipairs(arc) do
  local n,dx,dy,x,y,u,v,l,t,a,b=table.unpack(p)
  canvas(n,"Max • lift and head silhouette")
  -- Restore the empty hall above the shoulders before registering the
  -- open-mouthed pose. Preserve the gesture advancing through it.
  piece(near,0,0,35,24,52,y-4)
  piece(far,0,0,53,25,78,y-4)
  local h=n%2==1 and cast or crop(100)
  local shift=n%2==1 and 0 or 5
  piece(h,dx+shift,dy,33-shift,22,55-shift,39)
  crown(dx,dy)
  pt(dx+32,dy+37,edge);pt(dx+33,dy+38,dusk)
  -- Collar is part of the jacket, with just one zipper pull.
  shape(blue,{x+2,y-2,x+6,y-4,x+9,y-2,x+11,y-4,x+14,y-3,x+13,y+1,x+10,y+3,x+6,y+3})
  ln(x+6,y-2,x+8,y,deep);ln(x+11,y-2,x+9,y,deep)
  local bottom=n==95 and 73 or n==96 and 70 or n==97 and 66 or 63
  box(x+3,y+5,x+9,bottom,cobalt)
  ln(x+2,bottom-1,x+8,bottom,mid)
  ln(x+3,bottom-3,x+4,bottom-3,mid)
  ln(x+9,y+3,x+9,bottom,mid)
  ln(x+10,y+2,x+10,bottom,dull)
  canvas(n,"Max • open hands")
  -- Fingers spread before the arms reach full extension.
  stamp(l,t,{
    "..s.....","..mb....","b.sm....","mmbmmb..",
    ".bmhmmm.","bbmmmmm.","smmbbmb.","..ssbb.."
  },skin)
  piece(far,0,0,u,v-4,87,v+6)
  piece(far,0,0,74,34,83,60)
  piece(near,0,0,73,25,84,44)
  piece(cast,4,1,75,36,98,62)
  stamp(u-1,v-4,{
    "....b..s","...bm.b.","..bmhmbb",".bmhmbbs",
    "bmhmmb..","bmmmbs..","sbbbs..."
  },skin)
  canvas(n,"Max • rear shoe and floor")
  piece(far,0,0,a-2,b,a+9,127)
  piece(cast,a-44,b-100,42,100,54,111)
  shape(deep,{a+1,b-4,a+6,b-5,a+6,b,a+1,b+1})
end
for n=99,101 do
  canvas(n,"Max • lift and head silhouette")
  crown(n==99 and 0 or n==100 and -5 or -9,0)
end
