local root=app.params.root
dofile(root.."/art/draw.lua")
glyph=dofile(root.."/build/glyphs.lua")
local marks=dofile(root.."/build/course.lua")
-- Four colours per tile are selected from these families during cartridge packing.
local sky,cloud,sun,haze=palette("f4bd93 ffe3af ffecc1 dc9c93")
local mauve,ridge,far,cedar=palette("b991a1 937f91 787e8b 537b80")
local ice,leaf,petrol,deep=palette("bfd0ac 80a79a 477d80 335665")
local brick,light,shade,ink=palette("bd7363 e29c72 884e5a 39364a")
local cream,gold,red=palette("ffe6ba f2ac56 b85246")
local road,seam,edge,dark=palette("c9baa0 b2a893 85858a 555c6a")
local W=6336
sprite=Sprite(W,136,ColorMode.RGB);img=sprite.cels[1].image;sprite.layers[1].name="Sky and distant hills"
img:clear(sky)
math.randomseed(1986)
local function rnd(a,b) return math.random(a,b) end
-- Worn, wind-stretched sunset clouds share one light direction.
local cloud_x=3
while cloud_x<W do
 local x=cloud_x;local y=rnd(7,36);local w=rnd(14,30)
 if x%3==0 then
  poly({x,y+2,x+3,y,x+9,y,x+12,y-3,x+18,y-3,x+21,y-2,x+w+2,y-2,x+w+7,y,x+w+16,y+1,x+w+13,y+2,x+6,y+2},cloud)
  ln(x+9,y+5,x+w-1,y+5,haze)
 elseif x%3==1 then
  ln(x,y,x+w,y,cloud);ln(x+7,y-1,x+w-3,y-1,cloud);ln(x+w+6,y+3,x+w+13,y+3,haze)
 else
  poly({x,y+3,x+6,y+1,x+14,y+1,x+17,y-2,x+23,y-2,x+26,y-5,x+34,y-5,x+39,y-2,x+46,y-1,x+46,y+1,x+w+39,y+2,x+w+27,y+3},cloud)
  ln(x+17,y+5,x+37,y+5,haze)
 end
 cloud_x=cloud_x+rnd(95,181)
end
for i,c in ipairs({haze,mauve,ridge}) do local p={-8,90}
 for x=-8,W+16,8 do p[#p+1]=x;p[#p+1]=math.floor(48+i*8+7*math.sin(x/(95+i*20)+i)+4*math.sin(x/31+i)) end
 p[#p+1]=W+16;p[#p+1]=95;poly(p,c)
end
-- A small native brush for asymmetric crowns and hand-pixelled figures.
local function shape(x,y,points,c)
 local p={}
 for i=1,#points,2 do p[i]=x+points[i];p[i+1]=y+points[i+1] end
 poly(p,c)
end
local function stamp(x,y,rows,colors,flip)
 for dy,row in ipairs(rows) do
  for dx=1,#row do
   local c=colors[row:sub(dx,dx)]
   if c then pt(x+(flip and #row-dx or dx-1),y+dy-1,c) end
  end
 end
end
local function pine(x,y,h,c,lit)
 local w=h//4
 local function tuft(points,color)
  local p={}
  for i=1,#points,2 do
   p[i]=x+points[i]*w//15;p[i+1]=y-h+points[i+1]*h//60
  end
  poly(p,color)
 end
 ln(x,y-h+3,x,y,c,2)
 tuft({0,0,2,9,5,17,2,16,8,25,4,24,9,32,6,31,13,41,7,39,15,47,8,47,6,46,3,48,-2,46,-7,49,-14,50,-9,44,-15,45,-8,37,-12,39,-6,30,-9,31,-4,23,-6,23,-1,13,-3,14},c)
 if lit then
  tuft({0,6,-1,17,-4,22,-1,21,1,20,0,26,-5,30,-7,30,-2,24,-4,25,-1,18},lit)
  tuft({-4,32,-5,36,-10,40,-7,40,-6,39,-2,36},lit)
 end
end
for x=-8,W,21 do pine(x+rnd(0,6),87,rnd(12,27),far) end
layer("Lawns / architecture / landmarks")
box(0,85,W,107,leaf);box(0,92,W,103,ice)
local function window(x,y,w,h)
 box(x-1,y-1,x+w,y+h,shade);box(x,y,x+w-1,y+h-1,deep)
 shape(x,y,{0,0,w-1,0,w-1,2,w-5,4,w-7,7,0,7},petrol)
 box(x+1,y+1,x+math.min(4,w-2),y+2,leaf)
 ln(x+w//2,y,x+w//2,y+h-1,shade);ln(x,y+7,x+w-1,y+7,shade)
 ln(x-2,y+h,x+w+1,y+h,light)
end
local function roof(x,y,w)
 box(x-3,y,x+w+3,y+3,shade);ln(x-3,y-1,x+w+3,y-1,light)
end
local crown={-25,-2,-23,-7,-17,-8,-17,-13,-13,-16,-6,-16,-5,-21,2,-23,8,-22,10,-18,15,-18,20,-13,19,-9,25,-7,27,-1,25,4,20,7,14,7,11,11,5,11,0,10,-3,13,-9,13,-13,9,-19,9,-21,6,-24,5}
local function tree(x,h)
 local cy=98-h
 local lean=x%3-1
 local facing=x%5<2 and -1 or 1
 local function crownshape(points,color)
  local p={}
  for i=1,#points,2 do
   local dx,dy=points[i],points[i+1]
   p[i]=x+dx*facing+(lean*(h-dy))//9
   p[i+1]=cy+dy+(dx*lean)//10
  end
  poly(p,color)
 end
 crownshape({-3,8,1,7,3,17,11,10,15,7,13,12,4,23,3,h-5,7,h,1,h-1,-5,h,0,h-6,-1,24,-12,16,-17,10,-12,12,-1,20},shade)
 crownshape(crown,petrol)
 crownshape({-25,0,-23,-7,-17,-8,-17,-13,-13,-16,-6,-16,-5,-21,2,-23,8,-22,10,-18,14,-18,18,-14,15,-10,8,-9,3,-5,-4,-4,-6,0,-13,1,-14,5,-20,5},leaf)
 crownshape({-16,-10,-15,-13,-10,-15,-7,-14,-8,-12,-13,-10},ice)
 crownshape({-4,-17,-2,-20,4,-21,6,-19,2,-19,0,-16},ice)
 crownshape({3,3,8,-1,12,-1,15,-5,19,-5,18,-1,14,1,9,2,7,4},leaf)
end
local function fence(x,w)
 for k=0,w-1,12 do
  shape(x+k,83,{0,2,2,0,4,2,4,14,0,14},leaf);ln(x+k+1,85,x+k+1,94,ice)
 end
 ln(x,88,x+w,88,leaf);ln(x,94,x+w,94,leaf)
end
local bike_wheel={
 "....kkkk....","..kk....kk..",".k........k.",".k........k.",
 "k..........k","k..........k","k..........k","k..........k",
 ".k........k.",".k........k.","..kk....kk..","....kkkk...."
}
local function bike(x)
 -- The open wheel centres retain the pale concrete behind the frame.
 for _,u in ipairs({x,x+18}) do
  stamp(u-5,88,bike_wheel,{k=deep});ln(u-2,95,u+2,91,petrol)
 end
 ln(x,94,x+5,86,deep);ln(x+5,86,x+10,94,deep);ln(x+1,94,x+10,94,deep)
 ln(x+10,94,x+15,85,deep);ln(x+5,86,x+15,85,deep)
 ln(x+14,82,x+18,94,deep);ln(x+14,82,x+18,82,deep)
 ln(x+2,84,x+7,84,deep,2);ln(x+4,87,x+9,93,petrol)
end
local function building(x,y,w,label)
 box(x,y,x+w,97,brick);roof(x,y,w)
 -- Brickwork shows in patches, particularly around the window reveals.
 for k=y+7,94,7 do
  for j=x+((k-y)%3)*9,x+w-10,25 do ln(j,k,j+7,k,light);pt(j+3,k+1,shade) end
 end
 for j=x+7,x+w-14,21 do window(j,y+10,12,19) end
 if label then
  local a=x+(w-#label*6)//2
  box(a-4,64,a+#label*6+2,75,shade);txt(a,66,label,cream)
  local d=x+w//2
  box(d-13,77,d+12,97,shade);box(d-11,79,d+10,95,deep)
  box(d-9,81,d-2,88,petrol);box(d+1,81,d+8,88,petrol)
  ln(d,79,d,96,brick);pt(d-2,91,cream);pt(d+2,91,cream)
  ln(d-15,97,d+14,97,edge);ln(d-17,99,d+16,99,edge)
 end
end
local function clock(x,y,r)
 oval(x,y,r+2,r+2,ink);oval(x,y,r,r,cream)
 for _,p in ipairs({{0,-1},{1,0},{0,1},{-1,0}}) do box(x+p[1]*(r-2),y+p[2]*(r-2),x+p[1]*(r-2)+1,y+p[2]*(r-2)+1,shade) end
 ln(x,y,x-1,y-r+3,ink);ln(x,y,x+r-3,y+1,ink)
end
-- School entrance, bike lot, fieldhouse, diamond and departing buses.
building(-30,48,121,nil);building(85,46,222,nil);building(35,34,83,"HAWKINS")
poly({28,34,76,13,125,34},shade);ln(26,34,76,11,cream,2);ln(76,11,126,34,cream,2);clock(76,36,10)
ln(33,36,63,36,light);ln(89,36,121,36,light)
for _,x in ipairs({34,117}) do
 box(x,42,x+3,97,shade);ln(x,42,x,95,light)
 box(x-1,40,x+4,43,light);box(x-2,95,x+5,97,light)
end
-- A chimney, gym banners and a curbside bicycle rack anchor the school yard.
box(193,33,203,45,brick);box(192,32,204,34,shade)
-- A low concrete retaining wall separates the bicycle frames from brick.
box(150,80,322,99,leaf);ln(150,80,322,80,ice)
for _,x in ipairs({158,198,254,291}) do bike(x) end
local function bus(x)
 for _,u in ipairs({x+16,x+77}) do oval(u,94,8,8,ink);oval(u,94,4,4,edge);pt(u,93,cream) end
 poly({x,89,x,65,x+6,59,x+72,59,x+82,69,x+95,75,x+97,90,x+90,93,x+84,89,x+70,89,x+66,94,x+25,94,x+20,87,x+9,88,x+6,93},gold)
 box(x+66,66,x+77,89,shade);box(x+68,67,x+75,79,deep);ln(x+72,67,x+72,89,light)
 for j=x+5,x+62,10 do box(j,65,j+7,76,ink);box(j+1,66,j+6,72,ice) end
 ln(x+3,80,x+88,80,shade,2);ln(x+3,84,x+92,84,red);ln(x+6,60,x+69,60,cream);box(x+91,77,x+95,79,cream)
end
local function pennants(x,w,y)
 for j=0,w,12 do local a=math.floor(3*math.sin(j/w*math.pi));ln(x+j,y+a,x+j+11,y+a,deep)
 poly({x+j+1,y+a+1,x+j+8,y+a+1,x+j+3,y+a+9},j%24==0 and gold or red) end
end
local function bleachers(x)
 for i=0,4 do local y=92-i*6;box(x+i*5,y,x+107-i*2,y+2,deep);ln(x+i*5,y-1,x+106-i*2,y-1,cream)
 ln(x+20+i*15,y+2,x+22+i*15,97,petrol) end
end
fence(330,290);tree(388,38);bus(466);tree(608,45);building(675,52,120,"FIELD HOUSE");pennants(670,135,42)
bleachers(807);bleachers(1186)
-- Outfield wall with a diamond and a marked foul pole replaces duplicate stands.
box(1270,83,1468,98,petrol);ln(1270,82,1468,82,leaf)
shape(1320,76,{0,5,8,0,16,5,8,10},ice);ln(1275,63,1275,98,gold,2)
-- Three steps up to the little press box in the back of the athletic grounds.
box(1540,66,1580,83,brick);roof(1538,65,44)
for x=1545,1573,12 do window(x,68,8,8) end
ln(1542,83,1542,98,shade,3);ln(1576,83,1576,98,shade,3);bleachers(1592)
for _,x in ipairs({844,1200,1518}) do ln(x,32,x,95,petrol,2);box(x-12,29,x+13,34,deep);for j=-9,9,6 do box(x+j,30,x+j+3,32,cream) end end
box(1122,43,1200,70,deep);txt(1129,47,"TIGERS",cream);txt(1132,58,"02  03",gold)
for _,x in ipairs({925,1352,1458,1660,1785,1864}) do tree(x,rnd(36,53)) end
bus(1758);fence(1870,177)
-- Covered bus stop with an open seat and posted timetable.
shape(1902,56,{0,6,7,0,53,0,60,6},petrol)
ln(1906,62,1906,98,deep,2);ln(1956,62,1956,98,deep,2)
box(1912,87,1946,90,shade);ln(1918,90,1918,98,shade,2);ln(1941,90,1941,98,shade,2)
box(1947,64,1955,78,leaf);ln(1949,67,1953,67,deep);ln(1949,70,1952,70,deep)
local function shop(x,w,y,label,style)
 building(x,y,w,nil)
 local mid=x+w//2
 if label=="PALACE" then
  -- A stepped, neon-trimmed parapet and a row of arcade cabinets.
  box(x+14,y-9,x+w-14,y+2,shade);box(x+24,y-14,x+w-24,y+1,shade)
  ln(x+24,y-14,x+w-24,y-14,light);ln(x+15,y-9,x+23,y-9,light)
  box(x+3,y+2,x+w-3,y+21,deep);txt(mid-18,y+7,label,cream)
  for j=x+8,x+w-28,24 do
   box(j,y+26,j+17,94,petrol)
   shape(j+3,78,{0,-1,9,-1,9,3,6,7,11,10,11,16,-1,16,-1,9,1,6},shade)
   box(j+4,79,j+10,82,leaf);pt(j+8,87,light)
  end
 elseif label=="RECORDS" then
  box(x+2,y+5,x+w-2,y+24,deep)
  oval(x+18,y+13,8,8,ink);oval(x+18,y+13,3,3,light);pt(x+18,y+13,shade)
  ln(x+11,y+10,x+14,y+7,leaf);txt(x+34,y+10,label,cream)
  box(x+6,y+30,x+w-27,91,petrol)
  for j=x+10,x+w-43,14 do
   box(j,78,j+10,88,shade);oval(j+5,83,3,3,light)
  end
 elseif label=="DINER" then
  shape(x,y,{0,7,8,-3,w-8,-3,w,6,w,28,0,28},leaf)
  ln(x+5,y+2,x+w-5,y+2,ice);ln(x+2,y+24,x+w-3,y+24,petrol)
  box(mid-23,y+3,mid+23,y+17,shade);txt(mid-15,y+6,label,cream)
  for j=x+7,x+w-36,21 do window(j,y+30,16,18) end
  ln(x+4,93,x+w-24,93,petrol,2)
 elseif label=="BIKES" or label=="HARDWARE" then
  box(x+6,y+6,x+w-6,y+23,style);txt(mid-#label*3,y+10,label,cream)
  roof(x,y+28,w)
  for j=x+8,x+w-45,27 do window(j,y+33,22,14) end
  if label=="BIKES" then bike(x+19) end
 else
  box(x+3,y+7,x+w-3,y+22,style);txt(mid-#label*3,y+11,label,cream)
  for i=0,w-6,13 do
   shape(x+i,y+26,{0,0,12,0,14,6,-2,6},i%26==0 and light or style)
  end
  for j=x+5,x+w-42,23 do window(j,y+35,16,12) end
 end
 box(x+w-22,y+31,x+w-7,97,shade);box(x+w-20,y+33,x+w-9,96,deep)
 box(x+w-18,y+35,x+w-11,82,petrol);pt(x+w-12,89,light)
end
local function marquee(x)
 shop(x,154,35,"CINEMA",shade)
 -- Art Deco fins and a stepped pediment rise above the horizontal marquee.
 shape(x+50,34,{0,0,0,-4,8,-4,8,-7,17,-7,17,-11,55,-11,55,-7,65,-7,65,-4,73,-4,73,0},shade)
 ln(x+68,25,x+104,25,light)
 for j=0,2 do ln(x+82+j*4,25,x+82+j*4,32,brick) end
 box(x+3,17,x+20,78,ink);box(x+5,18,x+17,73,shade);ln(x+4,18,x+4,63,light)
 for i,c in ipairs({"H","A","W","K"}) do txt(x+9,20+(i-1)*12,c,cream) end
 poly({x-5,65,x+150,65,x+140,80,x+3,80},ink);box(x-2,64,x+147,76,cream);txt(x+24,67,"NOW SHOWING",shade)
 for i=0,139,7 do box(x+i,78,x+i+2,79,gold) end
end
local function tower(x)
 for _,a in ipairs({-22,19}) do ln(x+a,48,x+a*1.6//1,94,deep,3) end
 ln(x-22,52,x+28,85,petrol,2);ln(x+20,52,x-30,85,petrol,2)
 box(x-25,29,x+24,53,petrol);oval(x,52,24,6,petrol);oval(x,29,25,6,ice)
 poly({x-28,28,x-5,16,x+4,15,x+28,28},deep);ln(x-26,27,x-4,15,ice)
 txt(x-17,37,"HAWK",cream)
end
local shoplist={{2070,105,42,"RECORDS",petrol},{2200,125,48,"BIKES",red},{2397,112,45,"PALACE",shade},{2560,115,45,"PHARMACY",petrol},{2742,100,41,"RADIO",red},{3064,105,44,"TICKETS",shade},{3295,150,43,"DINER",red},{3580,104,49,"HARDWARE",petrol},{3810,128,51,"MELVALDS",shade}}
for _,a in ipairs(shoplist) do shop(table.unpack(a)) end
marquee(2888);tower(3505)
for _,x in ipairs({2024,2186,2351,2528,2711,3200,3699,4010}) do tree(x,rnd(35,49)) end
for _,x in ipairs({2048,2338,2547,2693,2851,3046,3270,3550,3783,3980}) do ln(x,49,x,99,deep,2);ln(x,49,x+9,45,deep,2);box(x+6,44,x+17,47,deep);box(x+8,48,x+15,50,cream) end
-- The town opens onto green water and an oxide-red iron span. Last lamps lead to the cemetery.
box(4050,80,W,103,petrol);for x=4050,W,39 do local y=rnd(85,95)
 ln(x,y,x+8,y,leaf);ln(x+4,y+2,x+15,y+2,leaf);ln(x+9,y+4,x+13,y+4,ice)
end
for x=4070,5940,77 do
 pine(x+rnd(-7,4),81,rnd(26,42),far)
 if x%3~=0 then pine(x+17,84,rnd(27,52),cedar,petrol) end
end
-- A top chord ties the diagonals into one span; rivets are grouped at the joints.
local function span(x,n)
 local length=n*48
 box(x,87,x+length,91,shade);ln(x,87,x+length,87,light)
 ln(x,86,x+28,54,brick,3);ln(x+28,54,x+length-22,54,brick,3);ln(x+length-22,54,x+length,87,brick,3)
 for k=0,n-2 do
  local base=x+28+48*k
  ln(base,55,base+23,87,shade,3);ln(base+23,87,base+48,55,brick,3)
  ln(base,56,base,86,brick,2)
  box(base-1,54,base+4,58,shade);ln(base,54,base+3,54,light)
 end
end
span(4320,4);span(4878,5);span(5485,5)
for x=4080,6030,166 do box(x,76,x+2,100,deep);shape(x,70,{-3,-1,6,-1,5,4,3,7,0,7,-2,4},deep)
 box(x-1,70,x+3,73,gold);ln(x-3,68,x+6,68,petrol);shape(x,68,{-4,0,0,-3,2,-4,6,0},deep) end
box(5960,85,W,100,leaf)
local stone=5972
while stone<W do
 local cap=rnd(78,87);local half=rnd(4,8)
 if stone%2==0 then oval(stone,cap,half,5,ridge)
 else shape(stone,cap,{-half,3,-half+2,-2,0,-5,half-2,-2,half,3},ridge) end
 box(stone-half,cap+1,stone+half,95,ridge);ln(stone-2,cap+2,stone+2,cap+2,far)
 box(stone-half-2,95,stone+half+2,96,far);stone=stone+rnd(23,45)
end
for _,x in ipairs({5962,6078,6247}) do pine(x,93,rnd(51,64),cedar,petrol) end
-- Iron gate, open towards the clock. The high arch leaves the route visible.
-- A shallow arch and stencil on a lintel anchor the doorway above the clock.
shape(6112,56,{0,3,6,-1,20,-8,33,-11,44,-11,55,-8,69,-2,76,3,73,5,63,0,52,-4,42,-7,32,-7,21,-5,8,1,2,6},ink)
ln(6117,56,6132,48,shade);ln(6156,47,6178,55,shade)
box(6126,40,6171,50,shade);ln(6127,40,6170,40,light);txt(6129,42,"HAWKINS",cream)
for _,x in ipairs({6112,6187}) do
 box(x-4,60,x+4,99,shade);box(x-5,61,x+5,64,ridge);box(x-3,68,x-1,96,brick)
 shape(x,59,{-6,2,-4,-2,-1,-3,0,-6,2,-3,4,-2,6,2},shade)
 for y=71,94,8 do ln(x-4,y,x+4,y,ridge) end
end
for _,a in ipairs({{6117,1},{6182,-1}}) do
 local x,f=table.unpack(a)
 for j=0,3 do
  local px=x+f*j*4;local y=68+j
  ln(px,y,px,97,deep);shape(px,y,{-1,0,0,-4,2,0},deep)
 end
 ln(x,74,x+f*12,77,petrol);ln(x,92,x+f*12,94,petrol)
end
-- Details are clustered along the horizon so the skating lane stays quiet.
for x=13,4030,31 do local xx=x+rnd(-4,4);local y=rnd(96,100)
 ln(xx-3,y,xx-1,y-2,leaf);ln(xx-1,y-2,xx+1,y,leaf);pt(xx+3,y-1,cream)
end
for _,x in ipairs({266,527,1508,2268,2750,3180,3860}) do
 ln(x-6,97,x-6,90,deep,2);ln(x+12,97,x+12,90,deep,2)
 box(x-9,86,x+16,89,shade);ln(x-9,86,x+16,86,light);box(x-9,91,x+16,93,shade)
end
for _,x in ipairs({377,1008,1710,2336,3240,3714}) do
 box(x,86,x+6,99,petrol);box(x-1,85,x+7,87,deep);ln(x+2,89,x+2,96,leaf)
end
for _,x in ipairs({1990,2371,2848,3248,3778}) do
 ln(x,22,x,99,shade,3);ln(x-6,28,x+8,28,shade,2)
 for k=-1,1 do ln(x-81,28+k*2,x-48,34+k*2,far);ln(x-48,34+k*2,x-26,34+k*2,far);ln(x-26,34+k*2,x,27+k*2,far) end
end
for x=4110,5920,51 do
 local y=rnd(86,98);ln(x,y,x+10,y,leaf);ln(x+10,y,x+14,y-1,ice)
 for j=0,2 do local xx=x+20+j*4;ln(xx,101,xx+j-2,91+j,deep);box(xx+j-3,89+j,xx+j-2,92+j,shade) end
end
-- A grandfather clock stands outdoors beyond the last cemetery lamp.
local cx=6153
box(cx-8,66,cx+8,97,shade);box(cx-6,66,cx+6,95,ink);ln(cx-5,69,cx-5,91,brick);box(cx-9,95,cx+9,98,shade)
poly({cx-11,68,cx-11,61,cx-6,58,cx-4,53,cx,51,cx+4,53,cx+6,58,cx+11,61,cx+11,68},shade)
clock(cx,62,6);ln(cx,69,cx-1,83,gold);oval(cx-1,85,3,4,gold);pt(cx-2,83,cream)
-- A few after-school moments belong to specific places along the way.
local person={
 "...hhh.....","..hhhhhh...","..hhsss....","..hssses...","...hssss...","....ss.....",
 "..jjjjj....",".jjjjjjj...",".jjjjjjj...",".jajjjjs...",".jsjjjjss..",".ssjjjj.s..",
 "...dddd....","...dd.dd...","...dd.dd...","...dd..dd..","..dd...dd..","..dd...dd..","..ff...ff..",".fff...fff."
}
local function student(x,y,jacket,bag,flip)
 local c={h=ink,s=cream,e=ink,j=jacket,a=brick,d=deep,f=ice}
 stamp(x-5,y-3,person,c,flip)
 if bag then
  box(x-6,y+5,x-3,y+11,shade);ln(x-2,y+8,x+1,y+3,gold)
 else
  ln(x+3,y+4,x+5,y+7,jacket,2);ln(x+5,y+7,x+8,y+4,light,2)
 end
end
student(132,81,petrol,true);student(147,81,shade,false,true);student(568,81,petrol,true)
-- A hoop behind the practice court and the rack of returned balls.
ln(926,46,926,99,deep,3);box(916,42,940,56,cream);box(923,48,934,55,shade);box(925,49,932,54,cream)
ln(921,56,936,56,red,2);ln(922,58,926,65,ice);ln(934,58,931,65,ice);ln(925,63,932,63,cream)
student(954,80,red,false);oval(964,83,3,3,gold);ln(962,82,966,84,shade)
-- Record cartons, sidewalk menus, playbills and a parked mint station wagon.
for _,x in ipairs({2107,2374,3078,3604}) do
 poly({x-6,99,x-3,83,x+8,83,x+12,99},shade);box(x-2,85,x+6,95,deep)
 for k=0,2 do ln(x,87+k*3,x+4-k%2,87+k*3,cream) end
end
local function wagon(x)
 for _,a in ipairs({x+11,x+43}) do oval(a,98,5,5,ink);oval(a,98,2,2,ice) end
 poly({x-1,97,x-1,88,x+6,86,x+13,77,x+34,77,x+41,85,x+53,87,x+56,94,x+53,98,x+48,98,x+45,93,x+39,94,x+36,98,x+17,98,x+14,93,x+8,93,x+5,98},leaf)
 poly({x+8,86,x+14,79,x+23,79,x+23,86},deep);poly({x+26,86,x+26,79,x+33,79,x+39,86},petrol)
 ln(x+4,91,x+23,91,ice);ln(x+28,91,x+43,91,ice);ln(x+2,94,x+50,94,petrol);box(x+51,89,x+54,91,cream)
end
wagon(2563);wagon(3758)
layer("Pavement and bridge deck")
box(0,101,W,103,edge);box(0,104,W,131,road);ln(0,104,W,104,seam);box(0,132,W,135,dark)
for x=0,4060,53 do ln(x,103,x+1,104,dark) end
for x=30,4050,119 do
 local a=x+rnd(-15,10)
 ln(a,127,a+4,126,seam);ln(a+5,126,a+10,126,seam)
end
-- Long cast shadows under the curb emphasise motion without a dotted skating lane.
for x=4,W,67 do ln(x,133,x+22,133,edge) end
box(4056,101,5952,105,shade);ln(4056,101,5952,101,light);box(4056,106,5952,129,road)
for x=4056,5948,18 do
 ln(x,106,x-4,129,seam)
 if x%4==0 then ln(x+1,124,x,129,edge);ln(x+1,107,x+2,107,edge) end
end
box(4056,130,5952,135,deep);ln(4056,130,5952,130,shade);ln(4056,131,5952,131,light)
local deck=dofile(root.."/build/deck.lua")
local function arch(road)
 local original=img:clone()
 for x=4056,5952 do local height=deck[x-4032+1]
  if height>0 then
   for y=0,135 do
    local col=0
    if y+height<=135 then col=original:getPixel(x,y+height)
    elseif road then
     col=petrol
     if (x%45<6 and y<136) then col=deep
     elseif (x+y*6)%29<7 then col=leaf end
    end
    img:drawPixel(x,y,col)
   end
  end
 end
end
arch(true)
layer("Skate line / obstacles and chalk")
-- Bright paint sits against a dark lip even in the last dusk palette.
-- The bottom of the flags/branch is y=90: Max clears it in her tuck at y=92.
local function takeoff(x)
 shape(x,124,{-4,2,0,-2,5,2,5,4,0,1,-4,5},ink)
 shape(x,123,{-4,2,0,-2,4,2,4,3,0,0,-4,3},gold)
end
local function duckmark(x)
 shape(x,123,{-4,-1,0,2,5,-1,5,1,0,5,-4,1},ink)
 shape(x,122,{-4,-1,0,2,4,-1,4,1,0,4,-4,1},gold)
end
local function drain(x,w)
 -- Two depth planes and an unbroken rim; long drainage trenches have two bays.
 shape(x,116,{1,-1,w-3,-1,w-1,1,w,6,2,6,0,2},ink)
 ln(x+1,115,x+w-4,115,gold);ln(x+2,120,x+w-2,120,deep)
 for j=4,w-5,6 do ln(x+j,116,x+j+2,119,seam,2) end
 if w>32 then ln(x+w//2-1,115,x+w//2+1,120,seam,2) end
end
local function lowflags(x,w)
 -- One post, behind the pavement, and a sagging length of safety bunting.
 local mid=w//2
 box(x+w-2,78,x+w,107,ink);ln(x+w-1,80,x+w-1,104,cream)
 for y=80,102,8 do box(x+w-2,y,x+w,y+2,red) end
 ln(x,81,x+mid,83,ink,2);ln(x+mid,83,x+w-1,80,ink,2)
 ln(x+1,81,x+mid,83,cream);ln(x+mid,83,x+w-2,80,cream)
 local n=math.max(3,w//8)
 for i=0,n-1 do
  local x0=math.floor(i*(w-3)/n);local dx=math.floor((i+1)*(w-3)/n)-x0
  local y=82+math.floor(2*(1-math.abs((x0+dx/2)-mid)/mid))
  shape(x+x0,y,{0,0,dx,0,dx-2,4,dx//2,7,1,3},ink)
  shape(x+x0,y,{1,0,dx-1,0,dx//2,5},i%2==0 and cream or gold)
 end
end
local function limb(x,w)
 -- A bent limb beside the bridge with a light torn end over the route.
 shape(x,87,{0,-2,8,-2,10,-4,w//2,-4,w//2+3,-6,w-6,-7,w-6,-14,w-8,-19,w-4,-22,w-1,-16,w-1,7,w,16,w-6,16,w-8,2,w-8,-3,w//2+6,-2,w//2,1,8,2,2,3},ink)
 shape(x,87,{2,-1,10,-2,12,-3,w//2,-3,w//2+4,-5,w-5,-7,w-4,-5,w//2+3,-2,9,1,2,2},light)
 ln(x+2,86,x+2,89,cream,2)
 local fork=w//2
 shape(x+fork,84,{-1,1,-8,-7,-11,-9,-10,-12,-4,-9,3,-2,4,1},ink)
 ln(x+fork-9,74,x+fork-5,77,light)
 shape(x+w-6,70,{-7,0,-10,-5,-7,-6,-5,-4,-5,-10,-2,-12,0,-8,-1,-5,3,-8,5,-7,2,-1,-1,2},petrol)
end
local function timber(x,w)
 local y=118
 -- The cut end stays in the same depth plane as the bark and the wheels.
 shape(x,y,{0,1,1,-4,4,-6,w-5,-8,w-2,-7,w-1,-4,w-2,-1,w-5,1,4,4,1,3},ink)
 shape(x,y,{2,0,3,-4,w-5,-6,w-4,-4,w-6,-2,5,2},shade)
 ln(x+4,y-4,x+w-7,y-7,light);ln(x+4,y+1,x+w//2,y-1,brick)
 oval(x+w-5,y-4,4,4,ink);oval(x+w-5,y-4,3,3,gold)
 ln(x+w-6,y-5,x+w-5,y-6,shade);pt(x+w-4,y-3,shade)
 if w>32 then
  shape(x+11,y-5,{-1,0,2,-3,3,-7,5,-9,7,-8,6,-5,4,-1,2,1},ink)
  ln(x+15,y-12,x+17,y-13,light)
 end
end
local function crossing(x,w)
 -- Wheels can either ride slowly over this striped cable cover or clear it.
 ln(x-5,112,x-8,123,ink,2);ln(x-6,112,x-9,123,gold)
 shape(x,120,{0,1,3,-3,7,-5,w-5,-5,w-2,-3,w,1,w-2,3,2,3},ink)
 shape(x,120,{2,0,6,-3,w-6,-3,w-2,0,w-2,1,2,1},gold)
 for j=7,w-6,7 do ln(x+j,117,x+j-2,120,ink,2) end
 -- A portable diamond marks the crossing outside the player's headroom.
 ln(x+w+12,88,x+w+12,102,deep,2)
 shape(x+w+12,81,{-7,0,-1,-6,1,-6,7,0,1,6,-1,6},ink)
 shape(x+w+12,81,{-5,0,0,-4,5,0,0,4},gold)
 shape(x+w+12,81,{-3,1,-1,-1,1,-1,3,1},ink)
end
local function roadworks(x,w)
 -- The lower strip opens before the sawhorse and joins the wheel line beyond it.
 shape(x,120,{-72,-1,-52,-1,-28,7,w+4,7,w+26,-1,w+42,-1,w+14,13,-33,13,-58,3,-72,2},seam)
 ln(x-71,122,x-56,122,ink,2);ln(x-71,122,x-56,122,gold)
 ln(x-56,122,x-32,132,ink,2);ln(x-32,132,x+w+12,132,ink,2)
 ln(x-56,122,x-32,132,gold);ln(x-32,132,x+w+12,132,gold)
 ln(x+w+12,132,x+w+37,120,ink,2);ln(x+w+12,132,x+w+37,120,gold)
 for _,dx in ipairs({-50,-31,w+7}) do
  local y=dx==-50 and 125 or 129
  ln(x+dx-3,y-1,x+dx+2,y,ink,2);ln(x+dx+2,y,x+dx-1,y+2,ink)
 end
 for _,dx in ipairs({3,w-6}) do
  ln(x+dx+2,99,x+dx-2,119,ink,3);ln(x+dx+2,102,x+dx+6,118,shade,2)
  box(x+dx-3,118,x+dx+1,120,ink)
 end
 box(x,96,x+w-1,106,ink);box(x+1,97,x+w-2,104,gold)
 for dx=6,w-4,9 do ln(x+dx,97,x+dx-5,104,ink,3) end
 box(x+4,92,x+8,95,ink);box(x+5,90,x+7,93,gold)
end
for _,m in ipairs(marks) do
 local x,k,w=table.unpack(m)
 if k=="block" then roadworks(x,w)
 elseif k=="cross" then crossing(x,w)
 elseif k=="flag" then lowflags(x,w);duckmark(x-14)
 elseif k=="branch" then limb(x,w);duckmark(x-14)
 elseif k=="log" then timber(x,w);takeoff(x-(w>32 and 18 or 10))
 else drain(x,w);takeoff(x-(w>32 and 18 or 10)) end
end
arch(false)
sprite:saveAs(root.."/art/Hawkins.aseprite")
