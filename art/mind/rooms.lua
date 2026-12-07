-- Native Aseprite room paintings. Each fixture has two editable cels on its own layer.
local root=app.params.root
dofile(root.."/art/draw.lua")
glyph=dofile(root.."/build/glyphs.lua")
local ink,black,slate,steel,fog,ice=palette("19182c 222238 34374e 4e5d76 8393a6 bad2c0")
local wine,plum,mauve,rose,coral,gold=palette("392538 563447 795066 99627b d98980 edbb87")
local pine,teal,sea,mint,cream=palette("243d49 305b64 49838b 83bcaa f6dfae")
local rust,brass,copper=palette("864c47 b47753 df9969")
local W,dir=sprite,root.."/art/mind/"
local meta=assert(io.open(root.."/art/mind/fixtures.tbl","w"))
local function scene(n,w,base)
 W=w;sprite=Sprite(w,128,ColorMode.RGB);img=sprite.cels[1].image;img:clear(base);sprite.layers[1].name="Distance";meta:write(n," ",w,"\n")
end
local function endscene(name)
 if not app.params.focus or string.find(app.params.focus,"|"..string.sub(name,1,2).."|",1,true) then
  sprite:saveAs(dir..name..".aseprite")
 end
end
local function fixture(bit,name,x,y,w,h,draw)
 local l=sprite:newLayer();l.name=name
 for i=1,2 do img=sprite:newCel(l,i,Image(W,128,ColorMode.RGB)).image;draw(i==2) end
 meta:write(bit," ",x," ",y," ",w," ",h,"\n")
end
local function ready() sprite:newFrame(1) end
local function wire(x,y,u,v,c)
 ln(x,y,(x+u)//2,(y+v)//2+3,c);ln((x+u)//2,(y+v)//2+3,u,v,c)
end
local function roots(x,y,s,c)
 local p={{0,0},{5,-9},{4,-18},{12,-24},{15,-32},{23,-34},{30,-42}}
 for i=1,#p-1 do local a,b=p[i],p[i+1];ln(x+a[1]*s,y+a[2],x+b[1]*s,y+b[2],c,i<4 and 3 or 1) end
 ln(x+6*s,y-18,x-1*s,y-26,c,2);ln(x-1*s,y-26,x+1*s,y-33,c)
 ln(x+15*s,y-32,x+12*s,y-44,c);ln(x+12*s,y-44,x+16*s,y-49,c)
end
local function stars(n,col)
 for j=1,n do local x=math.random(2,W-3);local y=math.random(2,86);pt(x,y,col);if j%9==0 then ln(x-1,y,x+1,y,col);pt(x,y-1,col) end end
end
local function hills(y,amp,col,phase)
 local p={-8,120};for x=-8,W+12,5 do p[#p+1]=x;p[#p+1]=math.floor(y+amp*math.sin(x/48+phase)+3*math.cos(x/13+phase)) end
 p[#p+1]=W+12;p[#p+1]=120;poly(p,col)
end
local function fir(x,y,h,c)
 ln(x,y-h,x,y,c,2);for j=1,4 do local top=y-h+(j-1)*h//7;local w=(j+1)*h//15
 poly({x,top,x+w,top+h//3,x+w//2,top+h//3-1,x+1,top+h//3+2,x-w,top+h//3},c) end
end
local function moon(x,y)
 oval(x,y,16,16,mauve);oval(x,y,13,13,coral);oval(x-3,y-4,3,2,rose);oval(x+5,y+5,4,2,rose)
 ln(x-23,y+6,x+9,y+6,plum);ln(x+2,y+8,x+27,y+8,wine)
end
local function sky()
 box(0,42,W,63,plum);box(0,64,W,92,mauve);stars(W//3,fog)
 moon(W//3,24)
 for x=-8,W,57 do local y=22+(x%17);ln(x,y,x+26,y,slate);ln(x+18,y-2,x+39,y-2,slate) end
 hills(72,7,rose,0);hills(82,7,plum,2);for x=0,W,14 do fir(x,97,math.random(10,32),wine) end
end
local function road()
 box(0,104,W,127,slate);ln(0,103,W,103,fog);ln(0,115,W,115,steel);box(0,121,W,127,black)
 for x=2,W,31 do local y=108+x%11;ln(x,y,x+math.random(2,7),y-1,steel);pt(x+8,y+2,fog) end
end
local function floorboards()
 box(0,106,W,127,rust);box(0,116,W,121,copper);box(0,122,W,127,black)
 for x=0,W,13 do ln(x,106,x-5,120,brass);pt(x-1,110,wine);pt(x-4,118,rust) end
 ln(0,105,W,105,gold);ln(0,121,W,121,brass)
end
local function sign(x,y,s)
 local w=#s*6+7;box(x,y,x+w,y+12,ink);ln(x,y,x+w,y,brass);txt(x+4,y+3,s,cream)
end
local function stone(x,y,w,h)
 oval(x+w//2,y-h,w//2,6,slate);box(x,y-h,x+w,y,slate);ln(x+2,y-h+1,x+2,y-2,steel)
 ln(x+4,y-h+3,x+w-4,y-h+3,fog);ln(x+5,y-h+7,x+w-6,y-h+7,steel);box(x-2,y,x+w+2,y+2,black)
end
local function door(x,y,w,h,c)
 box(x-3,y-h-3,x+w+3,y+2,slate);box(x,y-h,x+w,y,c);ln(x+1,y-h+1,x+w-1,y-h+1,fog);box(x+w-5,y-12,x+w-3,y-11,gold)
end
local function bike(x,y)
 for _,u in ipairs({x,x+26}) do oval(u,y,9,9,ink);oval(u,y,7,7,teal);oval(u,y,5,5,black);ln(u-4,y+4,u+4,y-4,steel) end
 ln(x,y,x+7,y-12,copper,2);ln(x+7,y-12,x+13,y,coral,2);ln(x,y,x+13,y,coral);ln(x+13,y,x+22,y-15,copper,2);ln(x+22,y-15,x+26,y,ice)
 ln(x+19,y-16,x+25,y-16,fog,2);box(x+3,y-14,x+10,y-13,ink);box(x+22,y-22,x+27,y-17,teal);pt(x+26,y-22,gold)
end
local function stairs(x,y,n)
 for j=0,n-1 do box(x+j*8,y-j*5,x+j*8+7,108,slate);ln(x+j*8,y-j*5,x+j*8+7,y-j*5,ice) end
end
local function ladder(x,top,bottom)
 for _,u in ipairs({x-5,x+5}) do ln(u,top,u,bottom,brass,2);ln(u,top,u,bottom,gold) end
 for y=top+3,bottom,6 do ln(x-4,y,x+5,y,copper,2) end
end
local function slab(x,y,w)
 box(x,y,x+w-1,y+5,slate);ln(x,y,x+w-1,y,ice);box(x+3,y+6,x+6,105,black);box(x+w-7,y+6,x+w-4,105,black)
end
local function lamp(x)
 ln(x,62,x,104,steel,2);ln(x-5,64,x+6,64,slate,2);box(x-3,55,x+3,62,brass);box(x-2,56,x+2,60,cream);poly({x-5,55,x,50,x+5,55},steel)
end
local function spool(x,y,c)
 oval(x,y,7,7,c);oval(x,y,5,5,ink);for _,p in ipairs({{-2,-2},{3,0},{-1,3}}) do oval(x+p[1],y+p[2],1,1,c) end
end
local function tape(x,y,c)
 box(x,y,x+15,y+9,ink);box(x+1,y+1,x+14,y+6,c);box(x+3,y+4,x+12,y+5,slate);pt(x+4,y+4,cream);pt(x+11,y+4,cream);ln(x+3,y+8,x+12,y+8,teal)
end
math.randomseed(861224)
scene("gate",448,wine);sky();layer("Cemetery and headstones")
for x=-15,W,37 do stone(x,95,math.random(7,14),math.random(6,19)) end
for x=8,W,79 do fir(x,101,math.random(33,57),pine) end
road();stone(15,108,31,26);txt(24,87,"B",ice);roots(4,113,1,black);stone(65,111,35,20);tape(81,81,gold)
for x=203,283,8 do ln(x,66,x,104,slate,2);poly({x-2,68,x+1,62,x+4,68},steel) end
for _,x in ipairs({225,257}) do box(x-4,46,x+4,107,slate);oval(x,44,5,5,fog) end
ln(224,48,259,48,steel,3);bike(337,101);lamp(399);sign(370,72,"HMS")
ready()
fixture(0,"Gate winding handle",160,80,32,24,function(on) box(168,91,178,99,ink);oval(172,94,4,4,brass);ln(173,93,on and 182 or 163,on and 85 or 84,copper,3);oval(on and 183 or 164,85,3,3,on and mint or cream) end)
fixture(1,"Portcullis",232,48,24,64,function(on)
 local y=on and 55 or 108;for x=233,252,6 do ln(x,49,x,y,black,2);ln(x,49,x,y-2,fog);poly({x-2,y-4,x+3,y-4,x,y+1},steel) end;ln(232,y-5,255,y-5,slate,2) end)
endscene("01 Cemetery")
scene("cross",480,black);sky();layer("Three streets");road()
for j,x in ipairs({0,59,164,274,387}) do
 local y=44+(j%3)*6;box(x,y,x+60,103,slate);box(x-2,y-3,x+62,y,steel)
 for a=x+4,x+53,13 do for b=y+5,90,18 do box(a,b,a+7,b+11,ink);poly({a,b,a+7,b,a,b+8},teal);ln(a,b+12,a+8,b+12,steel) end end
end
door(85,105,35,54,pine);sign(66,38,"HAWKINS GYM");lamp(142)
box(201,48,264,103,plum);for y=51,101,7 do ln(201,y,264,y,mauve);for x=205+(y%2)*6,263,14 do ln(x,y+1,x,y+4,wine) end end
roots(203,106,1,wine);door(340,106,32,57,wine);sign(323,36,"THE HAWK");lamp(391);roots(472,112,-1,black)
ready()
fixture(0,"Light uncovers the jammed clock door",208,48,48,56,function(on)
 if on then door(216,102,31,46,black);oval(231,65,8,8,brass);oval(231,65,6,6,ink);ln(231,60,231,65,gold);ln(231,65,235,68,gold);ln(212,52,251,52,mint) end end)
endscene("02 The Crossing")
scene("gym",512,ink);layer("Hawkins gym rafters")
for x=-15,W,64 do box(x,3,x+53,40,slate);box(x+2,5,x+51,35,pine)
 for j=0,3 do box(x+4+j*12,8,x+12+j*12,27,teal);poly({x+4+j*12,8,x+11+j*12,8,x+4+j*12,18},sea) end
 ln(x,1,x+30,22,black,3);ln(x+30,22,x+59,2,black,3);ln(x+31,23,x+31,37,black,2)
end
box(0,40,W,65,ink);box(0,66,W,100,plum);ln(0,67,W,67,brass)
for x=11,W,25 do poly({x,68,x+14,68,x+7,81},x%2==0 and brass or wine);pt(x+7,72,cream) end
layer("Trophy case and championship pennants")
box(12,47,86,81,black);box(15,50,83,77,steel);box(18,52,80,74,pine)
for _,x in ipairs({28,47,66}) do
 poly({x-5,56,x+5,56,x+3,62,x+1,64,x+1,68,x+4,69,x+4,70,x-4,70,x-4,69,x-1,68,x-1,64,x-4,62},brass)
 ln(x-3,56,x+3,56,gold);ln(x-5,57,x-7,57,copper);ln(x-7,58,x-5,61,copper);ln(x+5,57,x+7,57,copper);ln(x+7,58,x+5,61,copper)
end
ln(17,75,81,75,copper);ln(40,51,33,58,fog);ln(75,51,70,56,fog)
for _,x in ipairs({158,207,301,371}) do
 poly({x,42,x+24,42,x+24,63,x+12,72,x,63},wine);ln(x,42,x+23,42,brass,2);txt(x+6,49,"H",gold);ln(x+3,62,x+11,68,copper)
end
floorboards();sign(12,12,"VISITORS");sign(358,10,"HOME  02")
for x=175,345,39 do
 for j=0,3 do local y=99-j*5;box(x+j*3,y,x+38,y+2,rust);ln(x+j*3,y,x+38,y,brass) end
end
-- The front rail is a low passage. Upper bench lips and the scorer's table are landable.
ln(177,83,347,83,copper,3);for x=179,346,33 do ln(x,85,x,92,slate,2) end
slab(145,100,29);slab(185,87,35);slab(235,77,55);slab(313,87,32);slab(375,94,67);slab(453,76,48)
box(95,69,127,85,ice);box(100,73,122,82,rust);box(103,75,119,81,ice);ln(104,85,119,85,copper,2);ln(106,87,110,94,fog);ln(117,87,114,94,fog)
ln(408,91,410,78,brass);ln(402,80,415,78,gold);sign(443,14,"EXIT");roots(319,62,1,black)
ready()

fixture(1,"Rafter exit ladder",448,80,24,40,function(on) if on then ladder(462,80,116) else box(458,81,466,85,brass) end end)
fixture(2,"Score desk receiver",392,72,32,24,function(on) box(399,85,414,93,ink);box(400,86,413,90,teal);ln(400,85,406,75,ice)
 ln(402,92,404,92,brass);ln(407,87,411,87,on and mint or fog);pt(402,88,on and cream or copper) end)
sprite:newFrame(2);sprite:newFrame(2)
local ball=sprite:newLayer();ball.name="Basketball / impact, rise and hang"
for f,y in ipairs({112,105,99,94}) do
 img=sprite:newCel(ball,f,Image(W,128,ColorMode.RGB)).image
 local r=f==1 and 4 or 5
 ln(109,117,115,117,rust);oval(112,y,5,r,wine);oval(112,y-1,4,r-1,copper)
 ln(108,y-1,115,y+2,rust);ln(111,y-r,113,y+r-1,brass);pt(110,y-2,gold)
 if f==1 then pt(106,113,brass);pt(118,113,brass) end
end
endscene("03 Visitors Gym")
scene("cinema",480,wine);layer("Balconies and proscenium")
for x=0,W,64 do box(x,4,x+57,75,plum);ln(x+3,6,x+54,6,mauve);ln(x+5,9,x+5,68,rose);box(x+58,3,x+62,106,black)
 for j=0,2 do ln(x+11+j*10,8,x+12+j*10,29,plum,3) end end
box(18,13,135,61,ink);box(22,16,131,57,fog);box(24,19,129,55,teal)
for x=25,128,15 do box(x,43,x+11,48,sea);ln(x,49,x+11,49,mint) end
ln(24,52,129,52,ice);sign(149,12,"THE HAWK")
for x=26,127,10 do box(x,17,x+2,18,cream);box(x,54,x+2,55,fog) end
spool(92,68,brass);spool(104,66,steel);box(91,75,107,82,black);ln(96,76,103,76,mint)
for x=4,W,18 do oval(x+5,98,7,8,black);oval(x+5,97,5,6,mauve);box(x,97,x+10,105,plum);ln(x-1,101,x+11,101,wine,2) end
floorboards();wire(110,12,111,98,brass);oval(111,98,3,3,gold)
slab(185,102,31);slab(227,92,36);slab(275,79,193);door(421,77,29,39,black);sign(396,16,"BOOTH")
layer("Newsreel screen and aisle lights")
box(266,15,318,50,ink);box(268,17,316,48,fog);box(270,19,314,46,teal)
for x=270,310,8 do local y=36+((x//8)%3)*2;box(x,y,x+5,45,sea);ln(x,y,x+4,y,mint) end
for _,x in ipairs({149,226,377,457}) do
 ln(x,47,x,60,brass,2);poly({x-4,43,x+5,43,x+3,50,x-2,50},gold);ln(x-3,43,x+3,43,cream)
end
-- A stage mark and an editing monitor close enough to see from the splice button.
box(372,23,414,54,ink);box(374,25,412,52,steel);box(376,27,410,49,teal)
-- A diamond of theatrical tape is repeated on the editing monitor.
ln(387,45,391,42,ice);ln(391,42,395,45,ice);ln(395,45,391,48,ice);ln(391,48,387,45,ice)
for x=376,410,7 do box(x,26,x+2,27,cream) end
ln(373,58,412,58,ink,2);ln(412,58,425,65,brass);pt(412,58,gold)
ln(367,76,373,72,gold,2);ln(373,72,379,76,gold,2);ln(379,76,373,79,gold);ln(373,79,367,76,gold)
box(368,67,378,70,ink);ln(369,68,377,68,brass);pt(370,68,cream)
box(422,65,431,74,steel);box(423,66,430,70,black);pt(426,68,coral)
tape(431,101,gold);roots(474,106,-1,black)
ready()
fixture(0,"Lift curtain and rope",320,24,48,64,function(on)
 local y=on and 39 or 82
 for x=322,366,7 do box(x,25,x+6,y-(x%3),plum);ln(x+1,26,x+1,y-2,rose,2);ln(x+5,26,x+5,y-3,wine) end
 ln(320,24,366,24,brass,2);for x=324,362,8 do pt(x,y-1,gold) end end)
fixture(1,"Frame ready light",376,48,40,8,function(on)
 if on then ln(379,51,406,51,mint,2);pt(409,51,cream) end end)
fixture(2,"Splicer lamp",416,64,16,16,function(on)
 if on then box(424,67,429,69,mint);pt(426,67,cream) end end)
fixture(3,"Footlight under the live mark",368,64,16,8,function(on)
 if on then ln(369,68,377,68,gold,2);pt(372,67,cream);pt(374,67,cream) end end)
endscene("04 Hawk Auditorium")
scene("booth",336,black);layer("Arc lamp and mirror gallery")
for x=-10,W,46 do box(x,10,x+39,94,pine);box(x+2,13,x+37,37,slate);ln(x+3,39,x+35,39,teal)
 for j=1,4 do ln(x+4,73+j*3,x+28,73+j*3,steel) end end
floorboards();box(6,76,47,104,slate);spool(16,60,brass);spool(33,58,copper);box(9,67,38,78,teal);poly({38,68,47,65,47,75,38,73},brass)
for _,x in ipairs({81,161,241}) do ln(x,49,x,101,steel,3);oval(x,99,6,3,teal) end
box(295,25,320,60,slate);box(299,28,317,56,ink);sign(274,12,"EAST");ready()
fixture(0,"Arc lamp",8,64,40,24,function(on) if on then box(20,70,32,74,gold);ln(38,69,46,68,cream,2) end end)
for j=0,2 do local x=72+j*80
 fixture(j+1,"Mirror "..j+1,x,40,24,24,function(on)
   oval(x+9,51,8,8,black);ln(x+3,on and 58 or 45,x+15,on and 45 or 58,ice,3);pt(x+9,52,cream) end)
end
fixture(4,"Light entering first mirror",48,48,24,24,function(on) if on then ln(48,68,71,53,gold,2) end end)
fixture(5,"First reflection",96,32,56,32,function(on) if on then ln(96,50,122,38,cream,2);ln(122,38,151,49,gold,2) end end)
fixture(6,"Second reflection",176,48,56,32,function(on) if on then ln(176,53,200,71,gold,2);ln(200,71,231,56,cream,2) end end)
fixture(7,"Door exposure",256,24,64,40,function(on) if on then ln(256,49,301,38,cream,2);box(301,30,315,54,gold);ln(308,32,308,51,ink,2) end end)
endscene("05 Arc Light")
scene("clock",480,ink);layer("Clockworks and sound pipes")
for j,x in ipairs({-3,79,153,227,306,388,459}) do
 local cy=46+(j%3)*8;local r=22+(j%2)*6
 for k=0,11 do local a=k*math.pi/6;local u=math.floor(x+r*math.cos(a));local v=math.floor(cy+r*math.sin(a));box(u-3,v-3,u+3,v+3,plum) end
 oval(x,cy,r,r,plum);oval(x,cy,r-4,r-4,black);oval(x,cy,r//2,r//2,wine)
 for k=0,3 do local a=k*math.pi/2+.4;ln(x,cy,math.floor(x+(r-4)*math.cos(a)),math.floor(cy+(r-4)*math.sin(a)),plum,3) end
end
for x=12,W,51 do wire(x,0,x+5,76,steel);box(x+2,74,x+7,85,brass) end
road();for _,x in ipairs({190,274}) do box(x-5,66,x+5,104,teal);oval(x,65,9,6,fog);oval(x,64,6,4,black);ln(x-4,77,x+4,77,steel,2) end
-- Conduits join the two sounding pipes to the single brass striker.
ln(191,82,208,82,brass);ln(208,82,215,89,rust);ln(215,89,225,89,brass)
ln(274,82,261,82,brass);ln(261,82,253,89,rust);ln(246,89,253,89,brass)
box(224,90,247,105,rust);box(225,92,246,102,ink);box(229,86,242,91,brass);ln(230,86,240,86,gold);sign(204,5,"STRIKE");roots(381,111,-1,plum);door(425,105,34,55,black)
ready()
for j,x in ipairs({176,264}) do fixture(j-1,"Dust / answering pipe "..j,x,40,32,24,function(on)
 if on then for k=0,6 do pt(x+4+k*3,59-(k%3)*4,cream);pt(x+5+k*3,56-(k%3)*4,coral) end;ln(x+8,47,x+12,45,gold);ln(x+18,45,x+22,47,gold) end end) end
fixture(2,"Service latch",424,48,40,64,function(on) if on then box(430,56,453,104,teal);ln(434,63,450,63,mint);txt(432,77,"OUT",cream) else roots(426,105,1,rust);roots(457,106,-1,plum) end end)
for j=0,2 do fixture(3+j,"Striker lamp "..(j+1),224+j*8,96,8,8,function(on)
 local x=227+j*8;box(x,96,x+3,99,steel);box(x+1,97,x+2,98,on and cream or wine)
 end) end
endscene("06 The Clock Room")
local function exitworld(n,name,w,roof)
 scene(n,w,roof and wine or black)
 if roof then sky() else
  for x=0,W,73 do box(x,8,x+64,61,plum);box(x+3,12,x+60,54,wine);ln(x+7,15,x+55,15,rose);wire(x,60,x+60,46,steel) end
 end
 layer("Folding architecture")
 for x=-8,W,74 do
  if roof then poly({x,99,x+30,62,x+69,98},slate);ln(x,95,x+30,60,ice,2);box(x+40,64,x+46,79,wine)
  else for j=0,2 do local a=x+j*17;oval(a,91,9,8,plum);box(a-7,92,a+7,103,wine);ln(a-7,99,a+8,99,copper) end end
 end
 if roof then road() else floorboards() end
end
exitworld("fork","",320,true);door(133,105,28,42,black);sign(92,39,"GYM RAFTERS");sign(224,66,"AISLE");ready()
fixture(0,"Gym return ladder",128,72,24,48,function(on) if on then ladder(141,73,116) end end)
endscene("07 Splice")
local function gap(x,w)
 box(x,105,x+w,127,ink);ln(x-2,106,x-2,122,copper,2);ln(x+w+1,106,x+w+1,122,gold,2);roots(x+4,142,1,plum)
end
local function low(x,w)
 ln(x+w,52,x+w,91,slate,3);ln(x,85,x+w,85,brass,3)
 for j=x+1,x+w-3,6 do poly({j,88,j+4,88,j+2,93},rust) end
end
exitworld("aisle","",704,false);sign(30,32,"FIRE EXIT");gap(172,16);low(290,36);gap(415,20);low(526,32);gap(611,16);door(665,105,26,53,teal);ready();endscene("08 Downhill Aisle")
exitworld("roof","",432,true);sign(13,46,"CATWALK");gap(130,20);gap(205,18);low(300,30);door(390,105,28,49,teal);ready();endscene("09 Gallery Roof")
scene("hatch",264,pine);layer("The other side of the service door")
for x=0,W,32 do box(x+1,2,x+29,103,slate);ln(x+3,5,x+24,5,steel);for k=0,4 do ln(x+7,20+k*3,x+24,20+k*3,black) end end
road();door(150,104,67,76,black);box(158,36,212,82,wine);box(162,42,206,76,slate);roots(149,109,1,black);sign(151,10,"SERVICE");ready()
fixture(0,"Hatch swings inward",152,32,64,56,function(on)
 if on then box(157,36,211,83,ink);poly({159,40,178,33,178,77,159,82},teal);ln(178,33,178,78,mint,2)
 poly({210,51,195,54,187,61,188,65,195,62,205,61,212,58},copper);ln(188,61,182,62,gold,2);ln(189,64,184,67,gold,2) end end)
endscene("10 Service Hatch")
scene("hand",160,black);layer("Across the opening")
for x=0,159,13 do ln(x,13,x-32,91,slate);ln(x+1,13,x-31,91,pine) end
poly({0,0,160,0,160,24,76,44,0,72},ink);poly({0,107,88,79,160,55,160,127,0,127},wine)
ln(0,106,158,56,brass,2);stars(31,steel)
poly({0,114,14,86,45,73,65,69,72,81,48,91,9,125},teal);poly({0,112,19,89,53,75,57,79,19,97},sea)
poly({49,74,60,67,70,70,77,64,81,64,82,67,75,74,86,71,89,73,88,76,77,82,62,86,55,84},coral)
poly({159,23,141,31,116,44,105,51,113,65,144,53,160,47},rust);ln(118,46,155,28,copper,3)
poly({110,49,98,52,91,61,80,65,77,69,80,72,90,68,99,64,94,71,84,75,83,78,88,79,101,72,112,62},brass)
ln(81,68,96,60,gold,2);ln(63,73,68,72,cream,2);ln(88,75,94,72,copper,2)
layer("Jacket seams and Lucas's wristband")
ln(10,107,47,87,steel,2);ln(18,105,42,91,ice);poly({48,74,54,71,61,84,55,88},pine);ln(51,74,58,84,mint,2)
poly({111,46,117,43,125,59,117,62},wine);ln(115,47,121,59,cream,2);ln(118,45,124,57,copper)
for _,a in ipairs({{65,77,71,74},{70,78,74,76},{97,58,102,56},{101,61,106,58}}) do ln(a[1],a[2],a[3],a[4],rust) end
ready()
fixture(0,"Fingers close around Max's hand",64,56,48,32,function(on)
 if on then
  poly({68,73,76,66,83,66,89,59,97,58,102,62,99,69,92,75,84,79,76,82,70,80},coral)
  poly({103,57,108,59,104,66,94,74,89,75,87,73,90,70,98,63},brass)
  poly({98,62,100,65,94,71,88,74,84,74,83,71,86,69},copper)
  ln(85,70,95,64,gold,2);ln(76,72,82,68,cream,2);ln(74,77,81,74,mauve)
 end end)
endscene("11 Contact")
meta:close()
