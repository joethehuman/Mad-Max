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
for x=4,W,119 do local y=rnd(4,31);local w=rnd(13,30)
  oval(x+14,y,w,3,cloud);oval(x+20,y-2,10,3,cloud);ln(x+1,y+5,x+20,y+5,haze);ln(x+33,y,x+41,y,cloud)
end
for i,c in ipairs({haze,mauve,ridge}) do local p={-8,90}
 for x=-8,W+16,8 do p[#p+1]=x;p[#p+1]=math.floor(48+i*8+7*math.sin(x/(95+i*20)+i)+4*math.sin(x/31+i)) end
 p[#p+1]=W+16;p[#p+1]=95;poly(p,c)
end
local function pine(x,y,h,c,lit)
 ln(x,y-h,x,y,c,2)
 for n=1,4 do local top=y-h+math.floor((n-1)*h/6);local r=math.floor(h*(n+1)/16)
  poly({x,top,x+r,top+h//3,x+r//2,top+h//3-1,x+2,top+h//3+2,x-r,top+h//3},c)
  if lit then ln(x-r+2,top+h//3-1,x-1,top+4,lit) end end
end
for x=-8,W,21 do pine(x+rnd(0,6),87,rnd(12,27),far) end
layer("Lawns / architecture / landmarks")
box(0,85,W,107,leaf);box(0,92,W,103,ice)
local function window(x,y,w,h)
 box(x-1,y-1,x+w,y+h,shade);box(x,y,x+w-1,y+h-1,deep)
 poly({x,y,x+w-1,y,x+1,y+math.min(h-1,w-1),x,y+h-2},ice)
 ln(x+w//2,y,x+w//2,y+h-1,petrol);ln(x,y+h//2,x+w-1,y+h//2,petrol)
 ln(x-2,y+h,x+w+2,y+h,light,2)
end
local function roof(x,y,w)
 box(x-3,y,x+w+3,y+4,shade);box(x-3,y-2,x+w+3,y,cream);ln(x,y+5,x+w,y+5,brick)
end
local function tree(x,size)
 local y=98;local h=size
 ln(x-2,y,x+2,y-h//2,shade,4);ln(x,y-12,x-11,y-h+7,shade,2)
 for _,p in ipairs({{-11,-3,12},{6,-4,15},{-5,-12,13},{11,-10,8}}) do
  local xx=x+p[1];local yy=y-h+p[2];local rr=p[3]
  oval(xx,yy,rr,rr-2,petrol);oval(xx-2,yy-3,rr-2,rr-5,leaf)
  ln(xx-rr+2,yy-4,xx-rr+6,yy-7,ice);ln(xx-7,yy+2,xx-3,yy+2,petrol)
 end
end
local function fence(x,w)
 for k=0,w-1,8 do poly({x+k,96,x+k,84,x+k+2,81,x+k+4,84,x+k+4,96},ice) end
 ln(x,88,x+w,88,leaf,2);ln(x,94,x+w,94,petrol)
end
local function bike(x)
 for _,u in ipairs({x,x+19}) do oval(u,93,7,7,deep);oval(u,93,5,5,ice);ln(u-4,96,u+4,90,leaf) end
 ln(x,93,x+5,85,red,2);ln(x+5,85,x+10,93,red,2);ln(x,93,x+10,93,red)
 ln(x+10,93,x+16,83,red);ln(x+15,81,x+19,93,deep);ln(x+13,81,x+17,81,deep);ln(x+2,84,x+8,84,deep,2)
end
local function building(x,y,w,label)
 box(x,y,x+w,97,brick);roof(x,y,w)
 for k=y+8,96,9 do ln(x,k,x+w,k,light);for j=x+((k-y)%2)*7,x+w-6,21 do ln(j,k+1,j,k+4,shade) end end
 for j=x+6,x+w-12,19 do window(j,y+12,12,18) end
 if label then local a=x+w//2-#label*3;box(a-5,64,a+#label*6+4,78,ink);txt(a,67,label,cream);box(a,80,a+19,98,deep);ln(a+9,80,a+9,97,ice) end
end
local function clock(x,y,r)
 oval(x,y,r+2,r+2,ink);oval(x,y,r,r,cream)
 for _,p in ipairs({{0,-1},{1,0},{0,1},{-1,0}}) do box(x+p[1]*(r-2),y+p[2]*(r-2),x+p[1]*(r-2)+1,y+p[2]*(r-2)+1,shade) end
 ln(x,y,x-1,y-r+3,ink);ln(x,y,x+r-3,y+1,ink)
end
-- School entrance, bike lot, fieldhouse, diamond and departing buses.
building(-30,48,121,nil);building(85,46,222,nil);building(35,34,83,"HAWKINS")
poly({28,34,76,13,125,34},shade);ln(26,34,76,11,cream,2);ln(76,11,126,34,cream,2);clock(76,36,10)
for x=155,345,70 do bike(x);bike(x+19) end
local function bus(x)
 for _,u in ipairs({x+16,x+77}) do oval(u,94,8,8,ink);oval(u,94,4,4,edge);pt(u,93,cream) end
 poly({x,89,x,65,x+6,59,x+72,59,x+82,69,x+95,75,x+97,90,x+90,93,x+84,89,x+70,89,x+66,94,x+25,94,x+20,87,x+9,88,x+6,93},gold)
 for j=x+5,x+70,10 do box(j,65,j+7,76,ink);box(j+1,66,j+6,72,ice) end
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
for _,x in ipairs({826,1052,1288,1600}) do bleachers(x);pennants(x-4,110,53) end
for _,x in ipairs({844,1200,1518}) do ln(x,32,x,95,petrol,2);box(x-12,29,x+13,34,deep);for j=-9,9,6 do box(x+j,30,x+j+3,32,cream) end end
box(1122,43,1200,70,deep);txt(1129,47,"TIGERS",cream);txt(1132,58,"02  03",gold)
for _,x in ipairs({410,925,1352,1434,1660,1785,1920}) do tree(x,rnd(36,53)) end
bus(1758);bus(1880);fence(1940,163)
local function shop(x,w,y,label,style)
 building(x,y,w,nil);box(x+4,y+8,x+w-4,y+25,style);txt(x+(w-#label*6)//2,y+13,label,cream)
 for i=0,w-6,12 do poly({x+i,y+27,x+i+11,y+27,x+i+14,y+33,x+i-2,y+33},i%24==0 and cream or style) end
 for i=6,w-26,25 do window(x+i,y+38,18,math.max(10,91-y-38)) end
 box(x+w-23,y+37,x+w-7,97,deep);box(x+w-20,y+40,x+w-10,82,ice);pt(x+w-11,88,cream)
end
local function marquee(x)
 shop(x,154,35,"CINEMA",shade)
 box(x+3,17,x+20,78,ink);box(x+5,18,x+17,73,red)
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
for _,x in ipairs({2030,2185,2350,2524,2699,3194,3450,3697,4010}) do tree(x,rnd(35,49)) end
for x=2104,4000,196 do ln(x,49,x,99,deep,2);ln(x,49,x+9,45,deep,2);box(x+6,44,x+17,47,deep);box(x+8,48,x+15,50,cream) end
-- The town opens onto green water and an oxide-red iron span. Last lamps lead to the cemetery.
box(4050,80,W,103,petrol);for x=4050,W,17 do local y=rnd(83,102);ln(x,y,x+rnd(4,14),y,ice) end
for x=4070,5940,48 do pine(x+rnd(-5,6),84,rnd(24,62),deep,leaf) end
local function span(x,n)
 for k=0,n-1 do local a=x+k*52
 ln(a,91,a+25,39,shade,4);ln(a+25,39,a+52,91,shade,4);ln(a+25,40,a+25,92,brick,2)
 ln(a,88,a+24,39,light,2);ln(a+27,42,a+51,88,brick,2)
 box(a,89,a+52,94,shade);ln(a,89,a+52,89,light)
 for j=3,49,11 do pt(a+j,92,cream) end end
end
span(4310,4);span(4878,5);span(5485,5)
for x=4080,6030,166 do box(x,75,x+3,101,deep);box(x-3,68,x+6,76,deep);box(x-1,69,x+4,74,gold);ln(x-4,67,x+6,67,petrol) end
box(5960,85,W,100,leaf);for x=5970,W,35 do local y=rnd(78,85);oval(x,y,6,6,ridge);box(x-6,y,x+6,95,ridge);ln(x-2,y-1,x+2,y-1,ice);box(x-8,94,x+8,96,far) end
for _,x in ipairs({5962,6100,6230}) do pine(x,93,69,deep,leaf) end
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
for x=1945,3920,440 do
 ln(x,22,x,99,shade,3);ln(x-6,28,x+8,28,shade,2)
 for k=-1,1 do ln(x-81,28+k*2,x-48,34+k*2,far);ln(x-48,34+k*2,x-26,34+k*2,far);ln(x-26,34+k*2,x,27+k*2,far) end
end
for x=4110,5920,51 do
 local y=rnd(86,98);ln(x,y,x+10,y,leaf);ln(x+10,y,x+14,y-1,ice)
 for j=0,2 do local xx=x+20+j*4;ln(xx,101,xx+j-2,91+j,deep);box(xx+j-3,89+j,xx+j-2,92+j,shade) end
end
-- A grandfather clock stands outdoors beyond the last cemetery lamp.
local cx=6160
box(cx-8,66,cx+8,97,shade);box(cx-6,66,cx+6,95,ink);box(cx-9,95,cx+9,98,shade)
poly({cx-11,68,cx-11,61,cx-6,58,cx-4,53,cx,51,cx+4,53,cx+6,58,cx+11,61,cx+11,68},shade)
clock(cx,62,6);ln(cx,69,cx-1,83,gold);oval(cx-1,85,3,4,gold);pt(cx-2,83,cream)
-- A few after-school moments belong to specific places along the way.
local function student(x,y,jacket,bikebelt)
 oval(x,y,3,4,shade);box(x-2,y-1,x+2,y+2,light);box(x-3,y-4,x+2,y-2,ink)
 poly({x-2,y+3,x+2,y+3,x+5,y+12,x-4,y+12},jacket)
 ln(x-1,y+13,x-3,y+19,deep,2);ln(x+2,y+12,x+4,y+18,deep,2)
 ln(x-4,y+19,x-1,y+19,cream);ln(x+4,y+18,x+6,y+18,cream)
 if bikebelt then ln(x+2,y+4,x-2,y+11,gold);box(x-5,y+8,x-2,y+13,red)
 else ln(x+3,y+7,x+8,y+5,light,2) end
end
student(132,78,petrol,true);student(146,77,red,false);student(500,77,petrol,true)
-- A hoop behind the practice court and the rack of returned balls.
ln(926,46,926,99,deep,3);box(916,42,940,56,cream);box(923,48,934,55,shade);box(925,49,932,54,cream)
ln(921,56,936,56,red,2);ln(922,58,926,65,ice);ln(934,58,931,65,ice);ln(925,63,932,63,cream)
student(954,77,gold,false);oval(965,76,3,3,red);ln(963,75,967,77,shade)
-- Record cartons, sidewalk menus, playbills and a parked mint station wagon.
for _,x in ipairs({2107,2374,3078,3604}) do
 poly({x-6,99,x-3,83,x+8,83,x+12,99},shade);box(x-2,85,x+6,95,deep)
 for k=0,2 do ln(x,87+k*3,x+4-k%2,87+k*3,cream) end
end
local function wagon(x)
 for _,a in ipairs({x+11,x+43}) do oval(a,98,5,5,ink);oval(a,98,2,2,ice) end
 poly({x-1,97,x-1,88,x+6,86,x+13,77,x+34,77,x+41,85,x+53,87,x+56,94,x+53,98,x+48,98,x+45,93,x+39,94,x+36,98,x+17,98,x+14,93,x+8,93,x+5,98},leaf)
 poly({x+8,86,x+14,79,x+23,79,x+23,86},deep);poly({x+26,86,x+26,79,x+33,79,x+39,86},petrol)
 ln(x+1,91,x+52,91,ice,2);ln(x+2,94,x+50,94,petrol);box(x+51,89,x+54,91,cream)
end
wagon(2563);wagon(3758)
layer("Pavement and bridge deck")
box(0,101,W,104,edge);box(0,105,W,130,road);ln(0,105,W,105,cream);box(0,131,W,135,dark)
for x=0,4060,46 do ln(x,103,x+1,104,dark);ln(x+11,127,x+20,127,seam);ln(x+21,126,x+25,126,seam) end
for x=4064,5948,16 do ln(x,106,x-4,130,seam);pt(x+2,108,edge);pt(x-1,128,edge) end
for x=4,W,64 do ln(x,132,x+28,132,edge) end
for x=43,4020,151 do
 local y=116+(x%5);ln(x,y,x+3,y-1,seam);pt(x+5,y-1,edge)
 poly({x+19,128,x+20,125,x+24,125,x+23,127},gold);pt(x+19,128,shade)
end
box(4056,101,5952,105,shade);ln(4056,101,5952,101,light);box(4056,106,5952,129,road)
for x=4056,5948,11 do
 ln(x,106,x-4,129,seam);ln(x+1,106,x-3,129,cream);pt(x+2,109,edge);pt(x-1,126,edge)
 if x%3==0 then ln(x+1,118,x+4,115,seam) end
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
layer("Skate line / painted approach marks")
for _,m in ipairs(marks) do local x,k,w=table.unpack(m);local y=120
 if k=="cross" then
  ln(x-17,86,x-17,110,deep,2);poly({x-25,80,x-20,75,x-12,75,x-7,80,x-7,86,x-12,91,x-20,91,x-25,86},red);ln(x-23,83,x-10,83,cream,2)
  for j=0,w,8 do poly({x+j,111,x+j+4,111,x+j-1,126,x+j-5,126},cream) end
 elseif k=="flag" then
  box(x+w,76,x+w+2,111,deep);ln(x-2,86,x+w,84,deep,2)
  for j=0,w-4,7 do poly({x+j,87,x+j+6,86,x+j+3,91},j%2==0 and red or gold) end
 elseif k=="branch" then
  ln(x+w+6,105,x+w+2,78,shade,4);ln(x+w+3,80,x+12,87,shade,3);ln(x+12,87,x-1,87,shade,2);ln(x+19,85,x+12,79,shade,2)
  oval(x+3,84,7,4,petrol);oval(x+13,79,5,3,leaf);ln(x-2,82,x+3,81,ice)
 elseif k=="log" then
  ln(x,y-2,x+w-1,y-7,shade,5);ln(x+2,y-3,x+w-2,y-8,light,2);ln(x+6,y-3,x+7,y-10,shade,2);oval(x+w-1,y-6,3,3,gold);pt(x+w-1,y-6,shade)
 else
  poly({x-2,y-3,x+w-1,y-3,x+w+3,y+2,x,y+2},dark);ln(x-2,y-4,x+w-2,y-4,cream)
  for j=1,w-1,4 do ln(x+j,y-2,x+j+1,y+1,edge) end
 end
 -- Small chalk chevrons mark takeoff or entry, directly on the riding plane.
 if k~="cross" then local a=x-17;ln(a-4,123,a,121,cream);ln(a,121,a+4,123,cream) end
end
arch(false)
sprite:saveAs(root.."/art/Hawkins.aseprite")
