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

-- The two bottom rows of the old shaft footage still held the toe
-- after Max turned, even in the empty room. Carry the live ground into
-- the lower edge and the last dark rock through the stray red notch.
for n=0,291 do
  if n<87 or n>=149 then
    local base=canvas(n,"Wall • clean floor and sill")
    for y=140,143 do for x=117,126 do
      pt(x,y,base:getPixel(x+1+(y-140)//2,139))
    end end
    if n>=200 then
      for y=142,143 do for x=0,116 do
        pt(x,y,base:getPixel(x,141))
      end end
    end
  end
end

-- The first running step turns on the far foot. Show both shoes
-- before the left heel lifts, then the tread as it swings toward us.
local cold,fold,leg,jean,band,flash=palette("0c172c 101f3b 17294a 1b3157 725d32 c89346")
local hollow,sand,shoe,toe,hot,sole,rubber=palette("491f1c 7b6660 ab9787 d4bd9e f5ca77 907c70 5f4e49")
local chalk={o=hollow,d=rubber,s=sand,b=sole,a=shoe,l=toe,h=hot}
local rock=crop(287)
local function clear(x,y,r,b)
  for v=y,b do for u=x,r do pt(u,v,rock:getPixel(u,v)) end end
end
local function print_sole(x,y,pose)
  -- A rounded heel and a wider forefoot. The dark bars follow the
  -- angle of the sole rather than cutting across the ankle.
  local tread={
    "......oooo..",".....dbball.","....dbbaaalh","....dabadbah",
    "...odbbbbbah","...obaaabahl","...dbbbbahh.","...dbbaaalh.",
    "..dbbaaablh.","..baaabbbah.",".dbbbbbbal..",".baaaabhal..",
    ".babbbbalh..","dbbbbbahl...","dbaaaallh...","dbbbbalh....",
    "obbaaal.....",".daaab......","..odd......."}
  for index,r in ipairs(tread) do
    local shift=pose==1 and (index-10)//4 or pose==2 and (10-index)//7 or pose==3 and (index-10)//5 or 0
    local row=index
    if pose==1 or pose==3 then row=index-math.floor(index/7) end
    stamp(x+shift,y+row-1,{r},chalk)
  end
end
local function plant(x,y)
  stamp(x,y,{
    ".odddddo.....",".bsssaah.....","sbsbaaahl....","sbbaabaallh..",
    "sbbbaalalahh.","sbaaaallllllh","dsbbbbbaaaalh","daaaalllllllh",
    ".dsaaaaaahlh.","..oddddddoo.."},chalk)
end
for n=244,249 do
  canvas(n,"Stride • the pivot")
  clear(76,101,97,140)
  -- Far calf above the planted right shoe. Leave a clear notch of
  -- red between the two ankles, even in the most foreshortened pose.
  shape(cold,{84,97,95,97,94,105,94,111,93,126,90,131,86,129,87,110})
  shape(leg,{86,95,95,95,92,105,93,112,92,125,87,126,88,113})
  path(jean,{93,98,91,105,92,110,91,122})
  path(band,{95,95,93,105,94,112,93,126})
  path(flash,{94,109,94,113,93,119})
  shape(fold,{78,93,86,94,87,104,84,112,82,124,76,124,77,114,79,106})
  shape(leg,{78,95,84,95,85,104,82,110,80,121,77,121,80,105})
  path(cold,{86,97,86,104,84,111,82,124})
  path(band,{78,98,78,106,76,114,76,122})
  path(jean,{77,120,81,119,82,120})
  -- Warm ground shadow across the toes.
  shape(hollow,{62,138,73,133,88,132,97,134,93,137,78,140,63,140})
  path(rubber,{83,133,87,131,95,131,97,133})
  path(hex(0x612317),{62,138,74,134,83,134})
  path(hex(0x8a2718),{70,139,74,139,78,140,86,138})
  path(cold,{83,103,85,105,82,108})
  ln(80,106,83,106,fold)
  path(jean,{88,110,90,109,92,109})
  path(fold,{87,121,88,124,91,123,93,123})
  ln(78,121,82,121,cold)
  plant(86,125)
  stamp(73,121,{
    "....oddddo..","...dbbbaas..","...daaaabsh.","...dabbashh.",
    "...dbbbbahh.","...sbaaaalh.","...sbbaaalh.","..dsbbbbaal.",
    "..sabbbaalh.","..baaaalllh.","..sbbaaaalh.",".sbbbbbaalh.",
    ".dbbaaaallh.",".daallllhh..",".dbbbbaaa...","..oddddd...."},chalk)
end
for n=250,251 do
  canvas(n,"Stride • first lift")
  clear(73,106,92,135)
  shape(hollow,{63,139,83,134,92,131,96,134,89,137,72,139})
  shape(fold,{84,100,95,97,94,107,93,119,93,126,87,127,85,120,84,110})
  shape(leg,{90,100,94,99,92,110,92,124,89,122,87,114})
  path(jean,{92,104,91,108,90,118})
  path(cold,{86,117,87,126,92,126})
  path(band,{94,112,93,118,93,122})
  -- Knee is now just clear of the weight-bearing calf.
  shape(leg,{81,99,89,96,89,106,86,112,79,113,77,109})
  path(fold,{77,109,82,104,88,105})
  path(cold,{80,113,86,113,90,105})
  path(band,{78,105,83,108,87,108})
  plant(86,125)
  print_sole(73,108,1)
end
for n=252,256 do
  canvas(n,"Stride • raised sole")
  clear(66,98,83,124)
  clear(82,118,102,135)
  local y=n==252 and 102 or n<255 and 99 or 100
  local x=n==252 and 69 or n<255 and 68 or 70
  local far=n==252 and 87 or 89
  -- Retain the bent knee over the far leg as the leg swings up.
  local h=n==252 and 0 or 2
  shape(cold,{88,106,92,107,far+7,116,far+6,125-h,far,126-h,far-1,119})
  shape(fold,{89,107,92,108,far+6,117,far+5,124-h,far+1,124-h,far,118})
  path(leg,{far+3,110,far+4,112,far+4,119,far+3,122-h})
  path(band,{far+7,116,far+6,122-h})
  shape(fold,{x+8,y+1,x+14,y+1,90,y+3,94,y+1,92,y+9,88,y+10,x+10,y+7})
  shape(leg,{x+10,y,x+14,y,90,y+3,92,y+1,91,y+6,84,y+5,x+10,y+3})
  path(fold,{81,y-1,87,y+1,90,y+1,92,y-1})
  path(band,{x+10,y+1,x+14,y+1,89,y+5,91,y+3})
  ln(x+13,y+1,x+14,y+1,flash)
  path(jean,{x+12,y+4,84,y+5,89,y+7})
  path(cold,{x+11,y+7,86,y+9,89,y+9,91,y+8})
  print_sole(x,y,n==252 and 0 or 2)
  path(hollow,{77,136,87,133,94,133,98,132})
  if n==252 then
    stamp(86,124,{
      ".ddbddds.....","sbbbaaah.....","sbsbaaalh....","sbbbaababah..",
      "dsbaaalllalh.","dbaaaallllllh",".daaabbaaallh",".dsaaallllhh.",
      "...dsaaaalh..","....oddddo..."},chalk)
  else
    stamp(88,122,{
      "..ddds......",".sbbbah.....","sbbbaahh....","sbsbaalh....",
      "sbaaabaah...","dbbaalllah..",".daaaallllh.","..sbbbaaallh",
      "..daaaallllh","...dsaaalhh.",".....oddso.."},chalk)
  end
end
for n=257,259 do
  canvas(n,"Stride • passing the knee")
  clear(94,106,101,120)
  clear(90,119,100,133)
  shape(fold,{95,115,99,117,98,126,91,127,91,123})
  ln(95,120,94,124,leg)
  plant(90,123)
  shape(leg,{94,104,101,103,106,106,104,111,96,112})
  path(fold,{96,111,102,112,108,110})
  path(band,{100,105,103,107,108,106})

  print_sole(95,105,3)
end
for n=260,265 do
  canvas(n,"Stride • firelight on tread")
  -- Tread loses contrast in the bright opening.
  if n<=261 then
    path(sand,{89,117,91,118,97,126})
    ln(90,120,94,117,shoe);ln(92,123,95,120,shoe)
    ln(94,125,97,122,shoe)
    path(hot,{94,117,95,119,96,122})
    path(sole,{111,111,114,112,115,111})
  elseif n<=264 then
    path(sole,{89,96,91,95,94,96,95,98})
    ln(87,102,92,103,sand);ln(86,106,91,107,sole)
    path(toe,{91,109,93,104,94,99})
  else
    path(shoe,{94,98,98,94,100,93})
    ln(95,98,99,102,sole);ln(94,101,97,103,sand)
    path(toe,{95,106,98,104,101,99,102,96})
  end
end
