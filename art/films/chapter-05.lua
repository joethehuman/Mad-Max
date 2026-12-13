-- The same E-labelled tape in the bedside wide shot and the mechanical
-- insert. The spindles turn inside fixed races. The door, pressure pads,
-- alignment screws and reflected light stay still against the bedspread.
local black,deep,shade,edge,shine,blue,sea,sun,brass,cream,ivory,amber,red=
  palette("100f1b 191825 272531 47414c 72606a 1c315b 354f84 746062 ad8169 e3bf93 fce4b8 f1a257 964138")

local function small_reel(x,y)
  stamp(x-5,y-5,{
    "....ddddd..","..ddbbbbbd.",".dbbppppbbd",".dbpppdpbpd","dbppddddppd",
    "dbpdddddppd","dbppdddpbd.",".dbppppbbd.",".ddbbbbdd..","...ddddd..." },
    {d=black,b=brass,p=cream})
end

for n=87,108 do
  canvas(n,"Bedside • glass and label")
  shape(black,{107,105,143,107,138,120,100,117})
  shape(blue,{108,106,141,108,137,119,102,116})
  path(sea,{108,107,140,109})
  path(red,{104,115,136,117})
  path(sea,{118,110,119,110});path(sea,{125,110,126,110})
  stamp(120,110,{"XXXX","X...","XXX.","X...","XXXX"},{X=cream})
  small_reel(112,112);small_reel(133,114)
  path(edge,{107,104,115,104,138,106})
  path(shine,{109,104,112,104})
  path(shine,{101,118,134,121})
  ln(118,120,130,121,edge)
  -- Six transport keys in both shots. The index finger is still
  -- hovering, so the play key has a full height and bright face.
  canvas(n,"Bedside • raised transport")
  shape(deep,{107,125,133,125,131,132,106,131})
  for i=0,3 do
    local x=108+6*i;local y=125+math.floor(i/2)
    shape(edge,{x+2,y,x+5,y,x+3,y+4,x,y+4})
    ln(x+2,y,x+4,y,shine)
  end
  if n<=90 then shape(black,{102,126,104,127,102,128}) end
end

local function reel(cx,cy,phase)
  for y=-10,10 do for x=-12,12 do
    -- Elliptical bearing in the tilted plane of the plastic door.
    local a=x+.32*y
    local b=(y-.22*x)*1.12
    local r=a*a+b*b
    if r<128 then
      local c=black
      if r<107 then c=deep end
      if r<77 then c=b<1 and cream or brass end
      if r<57 then c=cream end
      local tooth=math.cos(6*(math.atan(b,a)-phase))
      if r<40 and (r<17 or tooth<.22) then c=deep end
      if r<20 and r>14 and tooth<.22 then c=black end
      if r>56 and r<79 and b< -2 and a<0 then c=ivory end
      pt(cx+x,cy+y,c)
    end
  end end
end
for n=109,148 do
  canvas(n,"Insert • smoked glass")
  shape(black,{91,34,154,48,142,70,78,56})
  shape(blue,{92,36,152,49,141,68,81,55})
  -- A stripe of reflected room light, then tape edge below printed label.
  path(sea,{94,37,148,49})
  path(red,{83,54,140,66})
  path(brass,{84,53,139,65})
  path(shine,{92,33,154,47})
  path(edge,{78,57,140,71,143,71})
  path(shine,{78,57,95,61})
  path(edge,{81,58,87,59})
  path(shine,{147,61,153,49})
  path(shine,{124,69,136,72})
  path(black,{109,54,121,57,119,61,107,58,109,54})
  path(deep,{109,55,120,58});path(black,{109,56,119,58})
  path(sun,{110,56,115,57})
  -- Cream hand-written E, laid along the slant of the cassette.
  stamp(110,43,{
    ".....XXX.....","....XXXXXXX..","....XX..XXXXX","...XX......X.",
    "...XXXX......","..XXXXXXX....","..XX..XXX....",".XX..........",
    ".XXXX........","XXXXXXX......","...XXXXXX....","......XX....."},{X=cream})
  path(sea,{109,47,111,47});path(sea,{123,50,124,51})
  canvas(n,"Insert • supply and take-up")
  local t=math.max(0,n-119)
  reel(97,50,.15+t*.071)
  reel(133,58,.15+t*.093)
  local base=canvas(n,"Insert • pressed key and hinges")
  -- The key caps are parallel to the top edge of the case.
  shape(black,{70,65,137,81,129,98,63,83})
  local function key(x,y,w,h,c,rim)
    local dy=rnd(w*.235)
    shape(shade,{x,y,x+w,y+dy,x+w-6,y+dy+13,x-6,y+13})
    shape(c,{x,y+h,x+w,y+dy+h,x+w-5,y+dy+10+h,x-5,y+10+h})
    ln(x,y+h,x+w,y+dy+h,rim)
  end
  local h=n<=113 and 0 or n<116 and 1 or n<118 and 2 or 3
  key(69,66,8,0,edge,shine)
  key(79,68,10,h,h==3 and brass or cream,h==3 and sun or ivory)
  key(91,71,9,0,edge,shine);key(102,74,9,0,edge,shine)
  key(113,77,9,0,edge,shine);key(124,79,11,0,edge,shine)
  shape(deep,{81,71+h,85,74+h,79,76+h})
  for i=0,1 do
    local x=90+3*i
    shape(deep,{x+3,75,x+1,78,x,76})
    shape(deep,{x+11,77,x+13,79,x+10,80})
  end
  shape(deep,{114,80,118,81,116,84,112,83})
  ln(126,83,124,87,deep);ln(129,84,127,88,deep)
  -- Preserve the painted finger over the sinking cap.
  local pc=app.pixelColor
  for y=62,83 do for x=60,83 do
    local c=base:getPixel(x,y)
    local r,g,b=pc.rgbaR(c),pc.rgbaG(c),pc.rgbaB(c)
    if r>g+31 and g<100 and g>b+9 and x<=79 and y<79 then pt(x,y,c) end
  end end
  -- A continuous round edge and a little reflected light on the nail.
  local d=n<=111 and 0 or n<116 and 1 or 2
  local ink,tip,light,glint=palette("391e1b 602c1a a7512a bd6840")
  stamp(74,68+d,{
    "l.....","lgll..","llgll.","tlllli",".ttlli","..ttti",
    ".tttti","tttti.","tiii..","i....."
  },{l=light,g=glint,t=tip,i=ink})
  if d==1 then pt(77,78,cream) end
  path(shine,{75,62,87,65});path(edge,{88,65,128,74})
  path(black,{130,74,137,76,136,78,129,76,130,74})
  ln(131,75,135,76,n>=118 and amber or red)
end
