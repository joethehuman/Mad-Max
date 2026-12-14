-- End of Tape. Re-author with Aseprite after preparing build/glyphs.lua.
-- The title on the second card is a print of the opening's felt-tip master.
local root=app.params.root
dofile(root.."/art/draw.lua")
glyph=dofile(root.."/build/glyphs.lua")
local title=app.open(root.."/art/Campaign.aseprite")
local face=Image(160,144,ColorMode.RGB)
face:drawSprite(title,1)
local night,deep,rim,case,blue,film,cream,gold,fire,grey=
    palette("101828 203050 405880 183068 3050a0 8898c8 ffe8ba ffb860 f07050 506080")
sprite=Sprite(160,144,ColorMode.RGB)
local sheet=sprite.layers[1]
sheet.name="Midnight"
img=sheet:cel(1).image
img:clear(night)
sprite:newEmptyFrame()
img=sprite:newCel(sheet,2,Image(160,144)).image
img:clear(night)
local page=1
local function paint(name)
  local l=sprite:newLayer();l.name=name
  img=sprite:newCel(l,page,Image(160,144)).image
end
local function path(points,c,w)
  for i=1,#points-2,2 do ln(points[i],points[i+1],points[i+2],points[i+3],c,w) end
end
local function spark(x,y)
  ln(x-2,y,x+2,y,gold);ln(x,y-3,x,y+3,gold)
  box(x-1,y-1,x+1,y+1,gold);ln(x,y-1,x,y+1,cream)
end
paint("Gold dust")
spark(30,32);spark(128,47)
for _,p in ipairs({{18,43},{23,25},{34,52},{130,25},{138,38},{120,13},{21,61},{143,57}}) do pt(p[1],p[2],p[2]%2==0 and film or gold) end

-- Emma's blue tape. After the last note, the right reel is full.
paint("Blue shell")
box(42,16,117,62,case);box(40,18,119,60,case)
ln(43,16,116,16,rim);ln(42,17,117,17,blue)
ln(43,16,71,16,film);ln(74,16,82,16,film)
ln(40,19,40,47,rim);ln(40,48,40,55,blue);ln(40,56,40,59,rim);ln(40,19,40,39,film)
ln(42,62,117,62,deep);ln(43,63,116,63,deep)
for _,x in ipairs({44,115}) do
 for _,y in ipairs({20,58}) do
  ln(x-1,y,x+1,y,night);ln(x,y-1,x,y+1,night)
  local shine=(x==44 and y==20) and film or rim
  pt(x-1,y+1,shine);pt(x,y+2,shine)
 end
end
box(48,21,111,23,blue)
box(46,22,113,23,blue)
box(44,24,115,47,blue)
box(47,48,112,53,blue)
box(44,48,115,51,blue)
for i,c in ipairs({gold,fire}) do ln(44,48+i,115,48+i,c) end
path({57,61,60,56,99,56,102,61},night)
ln(56,61,59,56,rim);ln(60,56,99,56,rim)
for _,x in ipairs({63,96}) do
 box(x-1,57,x+1,59,night);box(x-2,58,x+2,58,night);ln(x-1,60,x+1,60,rim)
end
for _,x in ipairs({70,89}) do box(x-1,58,x+1,59,night) end
for x=76,84,2 do ln(x,57,x,60,night) end
paint("Label • E")
ln(51,27,72,27,film);ln(87,27,108,27,film)
box(76,24,83,24,cream);ln(76,24,76,29,cream,2)
ln(77,27,82,27,cream);ln(76,30,83,30,cream)
paint("Take-up spool")
box(56,33,103,46,night);box(52,36,107,43,night)
box(54,34,105,45,night);box(53,35,106,44,night)
box(70,36,89,43,film);box(71,37,88,42,blue)
box(84,37,88,42,night);box(83,38,83,41,night)
for x=74,82,4 do ln(x,36,x,37,film) end
for _,x in ipairs({61,98}) do
 for dy=-6,5 do for dx=-6,5 do
  local r=(dx+.5)^2+(dy+.5)^2
  if r<34 then pt(x+dx,40+dy,film) end
  if r<24 then pt(x+dx,40+dy,cream) end
  if r<14 and (r<6 or math.cos(math.atan(dy+.5,dx+.5)*6)<.1) then pt(x+dx,40+dy,night) end
 end end
end
-- Hand-letter the dedication in one of the two warm inks. Short tapered
-- upstrokes, heavier downstrokes, a separate flourish under her name.
paint("Felt tip • For Emma")
local function pen(p,w)path(p,cream,w or 1) end
pen({14,81,15,79,21,77,29,76,39,76,42,77,40,79})
pen({16,79,23,77,31,76,39,76},2)
pen({28,77,26,81,21,95,19,97},2)
pen({16,88,19,86,30,85,33,86});pen({20,86,30,85},2)
pen({41,85,39,83,35,84,31,88,30,92,31,94,34,95,37,94,41,90,42,86,40,84,38,84,38,86,41,87,45,86,48,83})
pen({35,84,32,87,30,91,30,93,32,94,34,94},2)
pen({48,83,45,92,44,94},2)
pen({46,91,50,86,54,83,56,83,56,85,54,86})
pen({66,79,67,77,70,76,82,74,87,74,89,75,87,77})
pen({70,76,79,75,87,74},2)
pen({75,76,71,83,66,95},2)
pen({66,86,74,84,80,84},2)
pen({65,95,70,94,77,93},2)
pen({77,93,81,89,85,83})
local function m(x,y)
  pen({x+3,y,x+1,y+7,x,y+10},2)
  pen({x+1,y+9,x+6,y+2,x+9,y,x+10,y+1})
  pen({x+9,y+1,x+6,y+10},2)
  pen({x+7,y+9,x+13,y+1,x+16,y,x+17,y+2})
  pen({x+16,y+1,x+14,y+8,x+14,y+10,x+16,y+10},2)
  pen({x+17,y+10,x+21,y+6,x+23,y})
end
m(82,83);m(102,82)
pen({124,83,128,81,132,81,134,84,132,86})
pen({130,81,126,82,122,86,121,90,122,92,124,92},2)
pen({124,93,128,90,132,85,135,81})
pen({134,82,132,88,132,91,134,92,136,92},2)
pen({137,92,142,89,145,85})
paint("Flourish")
path({54,105,65,102,89,99,119,98,132,99},fire)
path({61,104,73,101,92,100,114,99,126,99},gold)
paint("Signature")
txt(42,117,"A GAME BY DAD",cream)

page=2
local plum,mauve,pink,apricot,haze=
    palette("382848 784060 b05868 f08860 f8b068")
paint("Last light")
box(0,56,159,71,deep)
box(0,72,159,79,plum)
box(0,80,159,87,mauve)
box(0,88,159,95,pink)
box(0,96,159,103,apricot)
box(0,104,159,143,haze)
-- Stagger the sky in short ordered runs. Keep a quiet band behind
-- the lettering and taper the lower bands into the glow around the sun.
local weave={{0,8,2,10},{12,4,14,6},{3,11,1,9},{15,7,13,5}}
local function twilight(top,depth,upper,lower)
  for y=top,top+depth-1 do
    for x=0,159 do
      local swell=(x<32 or x>=128) and 1 or 0
      local density=math.floor((y-top+swell)*16/depth)
      pt(x,y,weave[y%4+1][x%4+1]<density and lower or upper)
    end
  end
end
twilight(45,13,night,deep)
twilight(66,7,deep,plum)
twilight(76,5,plum,mauve)
twilight(84,4,mauve,pink)
twilight(92,4,pink,apricot)
twilight(100,4,apricot,haze)
-- Thin bands of cirrus are held off the school clock.
path({0,69,22,69,25,70,46,70},plum)
box(126,65,159,67,plum);ln(119,68,158,68,plum)
ln(13,76,58,76,mauve);ln(7,77,49,77,mauve)
ln(38,75,43,75,mauve);ln(104,78,150,78,mauve)
box(92,83,130,84,pink);ln(80,85,135,85,pink)
box(0,82,23,83,pink);ln(0,84,40,84,pink)
box(38,91,71,92,apricot);ln(30,93,81,93,apricot);ln(74,91,78,91,apricot)
oval(94,108,10,10,cream);box(91,98,97,100,cream)
ln(73,101,92,101,haze);ln(99,103,118,103,haze)
for _,p in ipairs({{13,18},{58,13},{125,9},{148,37},{18,49},{136,51},{83,16},{40,6},{6,38},{103,12}}) do
 pt(p[1],p[2],p[1]%2==1 and cream or grey)
end
spark(138,18)
paint("School • clock and roofs")
box(0,116,159,143,night)
path({43,111,61,111,71,114,89,114,99,111,109,111,113,110,124,110,132,111},mauve,3)
box(45,114,135,115,mauve)
local function tree(x,y,r,c)
  for i=0,r-1 do
    local w=math.floor((i+1)*.27)
    local a=w-math.min(w,(i+1)%3)
    ln(x-a,y+i,x+math.min(w,a+i%2),y+i,c)
  end
  ln(x,y+1,x,y+r+2,c)
end
for _,x in ipairs({39,49,55,61,69,74,83,108,113,126,138,151}) do
 local h=5+(x*3)%6;tree(x,115-h,h,mauve)
end
-- The first building on Max's ride home, seen from the far side of town.
box(0,104,53,123,night);box(37,90,49,110,night)
box(36,90,50,91,night);ln(37,89,49,89,apricot)
ln(37,92,49,92,pink)
for y=94,100 do for x=40,46 do
 local r=(x-43)^2+(y-97)^2
 if r<13 then pt(x,y,haze) end
end end
ln(43,95,43,97,night);ln(43,97,45,98,night)
for x=3,35,7 do box(x,109,x+4,113,mauve) end
for _,x in ipairs({10,17,31,41,46}) do
 box(x,109,x+2,112,haze);ln(x+1,109,x+1,112,night)
end
for _,x in ipairs({59,76,105}) do
  local y=x==76 and 111 or 109
  box(x,y, x+13,y+8,night)
  poly({x-2,y,x+5,y-4,x+14,y},night)
  box(x+2,y+2,x+4,y+4,haze)
  if x==76 then ln(x+9,y+2,x+9,y+3,haze);ln(x+11,y+2,x+11,y+3,haze) end
end
paint("Signal wires and trees")
for _,p in ipairs({{-2,65,55},{7,75,48},{17,89,37},{28,98,31},{112,92,33},{122,80,44},{152,70,52},{160,75,41}}) do
 tree(p[1],p[2],p[3],night)
end
box(133,72,134,122,night)
ln(127,75,141,75,night);ln(130,78,139,78,night)
for x=128,140,4 do ln(x,73,x,75,night) end
ln(130,75,133,78,night);ln(134,78,137,75,night)
path({57,94,75,94,89,92,105,88,119,82,128,75},night)
ln(57,92,57,116,night);ln(54,94,61,94,night)
path({57,94,54,95,51,95,49,94},night)
path({140,74,149,78,159,81},night)
-- Warm points mark the road on this side of the sleeping houses.
box(0,116,159,122,night)
ln(23,122,46,122,plum);ln(55,122,108,122,plum);ln(68,124,90,124,plum)
ln(103,124,129,124,plum)
paint("Opening label • second print")
for y=15,37 do for x=21,137 do
 if face:getPixel(x,y)==hex(0x202838) then pt(x+1,y+7,cream) end
end end
paint("The end")
for i=1,7 do txt(53+8*(i-1),58,("THE END"):sub(i,i),gold) end
ln(31,61,45,61,grey);ln(113,61,127,61,grey)
sprite.frames[1].duration=3.42
sprite.frames[2].duration=3.26
sprite:saveAs(root.."/art/End of Tape.aseprite")
