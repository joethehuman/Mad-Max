-- Re-author the three opening paintings with Aseprite. Build exports the saved masters.
local root=app.params.root
dofile(root.."/art/draw.lua")
glyph=dofile(root.."/build/glyphs.lua")
local ink,night,slate,teal,aqua,paper,sand,rust,orange,gold,plum,muted=
  palette("202838 303848 485868 407078 80b8b0 f8e0b0 d8b888 985048 e88058 f8b868 504050 887868")
local function fresh(name)
  sprite=Sprite(160,144,ColorMode.RGB)
  sprite.layers[1].name=name; img=sprite.cels[1].image;img:clear(ink)
end
local function save(name) sprite:saveAs(root.."/art/"..name..".aseprite") end
local function path(points,color,width)
  for i=1,#points-2,2 do ln(points[i],points[i+1],points[i+2],points[i+3],color,width) end
end
local function loop(points,color,width)
  path(points,color,width);ln(points[#points-1],points[#points],points[1],points[2],color,width)
end
local function star(x,y,r,c)
  ln(x-r,y,x+r,y,c);ln(x,y-r,x,y+r,c)
  if r>2 then box(x-1,y-1,x+1,y+1,c) end
end
-- Uneven felt-tip downstrokes on the paper label. The two short crossbars
-- on A are drawn separately from the long strokes of M, D and X.
local letters={
  M={{0,18,3,1,5,0,8,10,15,0,14,6,12,18}},
  A={{0,18,5,7,9,0,11,0,13,18},{3,12,12,11}},
  D={{0,18,3,1,7,0,12,1,15,4,15,9,12,14,7,17,1,18}},
  X={{2,0,6,6,13,18},{15,0,11,6,1,18}}
}
local function mark(x,y,c)
  for _,p in ipairs(letters[c]) do
    for i=1,#p-2,2 do ln(x+p[i],y+p[i+1],x+p[i+2],y+p[i+3],ink,3) end
  end
end
local function screw(x,y)
  box(x-2,y-1,x+2,y+1,ink);box(x-1,y-2,x+1,y+2,ink)
  ln(x-1,y+1,x+1,y-1,slate)
end

-- A palm-sized blue player, orange foam phones and the battered red deck.
fresh("Night")
oval(79,60,40,40,night)
for _,y in ipairs({29,33,86,91,95}) do ln(37,y,122,y,ink) end
for _,p in ipairs({{26,56,2},{131,42,2},{120,29,1},{28,78,1},{42,32,1},{136,81,1}}) do
  star(p[1],p[2],p[3],p[3]==2 and sand or slate) end
layer("Headband and cord")
local arch={40,62,39,53,41,44,46,35,53,28,65,23,77,21,88,22,99,26,108,33,114,42,117,53,116,60}
path(arch,ink,6);path(arch,slate,4);path(arch,aqua,1)
path({42,53,44,44,50,35,57,30,65,27},teal,1)
path({92,26,103,32,110,40,113,48},night,2)
local cord={43,74,43,78,42,80,40,83,39,85,40,88,42,91,44,92,46,92,49,90,50,87,51,85,54,85}
path(cord,teal,2);path(cord,aqua)
layer("Portable cassette player")
-- The front is level. Every depth edge recedes six pixels right and five up.
local left,right,top,bottom=53,99,48,87
local dx,dy=6,-5
local shell={left,top,left+dx,top+dy,right+dx,top+dy,right+dx,bottom+dy,right,bottom,left,bottom}
poly(shell,ink);loop(shell,ink,2)
poly({left,top,left+dx,top+dy,right+dx,top+dy,right,top},aqua)
poly({right,top,right+dx,top+dy,right+dx,bottom+dy,right,bottom},slate)
box(left,top,right-1,bottom-1,teal)
ln(left,top,right-1,top,aqua);ln(left,top,left+13,top,paper)
ln(right,top,right,bottom,night);ln(right,top,right+dx,top+dy,teal)
ln(left+1,bottom-1,right-1,bottom-1,night)
-- The long Play key, twin wind keys and red Record key share one lip.
local function transport(x,w,cap,face,edge)
  poly({x,43,x+2,41,x+w+2,41,x+w+2,44,x+w,46,x,46},edge)
  poly({x,43,x+2,41,x+w+2,41,x+w,43},cap)
  box(x,43,x+w-1,44,face)
end
transport(59,4,aqua,slate,night)
transport(65,5,paper,teal,ink)
transport(74,4,aqua,slate,night)
transport(82,4,aqua,slate,night)
transport(90,5,gold,orange,night)
-- Inset door, smoked window and two spindles on a level tape transport.
box(56,52,95,78,night);box(57,53,94,76,aqua)
box(60,56,91,72,night);box(61,57,90,70,slate)
ln(68,67,84,66,night)
oval(68,63,5,5,night);oval(84,63,3,3,night)
for _,x in ipairs({68,84}) do
  oval(x,63,2,2,sand);pt(x,63,ink)
end
ln(60,75,91,75,teal)
box(56,80,91,81,orange);ln(56,83,91,83,orange)
box(94,80,96,83,night);ln(95,80,96,80,slate)
-- The single lead turns up into a plug seated against the case's left edge.
box(50,83,54,86,night);box(50,84,53,85,teal)
ln(50,85,50,86,aqua);ln(51,83,53,83,aqua);ln(53,84,53,85,slate)
layer("Orange foam headphones")
for _,p in ipairs({{43,64},{115,60}}) do
  local x,y=p[1],p[2]
  oval(x,y,7,12,ink);oval(x,y,6,10,rust);oval(x-1,y-1,5,9,orange)
  ln(x-3,y-6,x-1,y-8,gold);ln(x-4,y-4,x-4,y,gold)
  path({x+1,y+7,x+3,y+4,x+3,y-4},rust)
  for j=0,2 do pt(x-2+(j%2),y+1+j*2,rust) end
end
path({39,54,41,52,43,52},aqua,2);path({114,49,116,49,118,51},aqua,2)
-- The molded collar overlaps the foam and the first pixels of the cable.
ln(42,73,44,73,rust);box(42,74,44,76,teal);ln(42,74,44,74,aqua);ln(43,75,43,76,aqua)
layer("Board, trucks and wheels")
for _,p in ipairs({{48,103},{110,97}}) do
  local x,y=p[1],p[2];poly({x-5,y-8,x+3,y-8,x+2,y-3,x-2,y-1},slate)
  oval(x,y,5,5,ink);oval(x,y,4,4,orange);pt(x-1,y-2,gold);box(x,y-1,x+1,y,night)
end
local deck={20,92,26,93,33,97,45,97,117,89,127,84,138,83,134,89,119,96,44,104,31,103,23,99}
poly(deck,ink)
poly({21,92,27,93,34,97,45,97,117,89,127,84,138,83,133,87,118,93,44,101,32,100,25,97},rust)
path({21,92,27,93,34,97,45,97,117,89,127,84,137,83},orange,2)
path({25,98,32,101,44,102,118,94,132,89},sand)
ln(51,96,67,94,aqua);ln(84,92,97,91,aqua)
layer("Dedication ink")
-- Small lowercase bitmap hand, including the final period. Authored at LCD size.
local lower={u="0000111111130d",i="04000c0404040e",l="0c04040404040e",
 t="08081e08080906",f="0609081e080808",o="00000e1111110e",r="00001619101010",
 m="00001a15151515",a="00000e010f110f",b="1010161911111e",y="00001111110f010e",
 d="01010d1311110f"}
local function signature(s,y)
  local chars={};local width=0
  for i=1,#s do
    local c=s:sub(i,i);local bits=lower[c] or glyph[c]
    local lo,hi=5,-1
    for j=1,#bits,2 do local row=tonumber(bits:sub(j,j+1),16)
      for k=0,4 do if row&(16>>k)~=0 then lo=math.min(lo,k);hi=math.max(hi,k) end end end
    if c==" " then lo,hi=0,2 end
    chars[#chars+1]={bits,lo,hi};width=width+hi-lo+2
  end
  local x=(160-width+1)//2
  for _,entry in ipairs(chars) do
    local bits,lo,hi=table.unpack(entry)
    for j=1,#bits,2 do local row=tonumber(bits:sub(j,j+1),16)
      for k=lo,hi do if row&(16>>k)~=0 then pt(x+k-lo,y+(j-1)//2,paper) end end end
    x=x+hi-lo+2
  end
end
signature("Built for Emma by Dad.",121)
save("Dedication")

-- The title lives on the adhesive paper label of a real, full-width cassette.
fresh("Sleeve")
layer("Moulded shell")
local shell={9,10,14,5,145,5,151,11,151,81,146,87,14,87,8,81,8,12}
poly({11,14,16,9,147,9,154,15,154,84,147,91,16,91,10,85},night)
poly(shell,teal);loop(shell,slate)
path({10,77,10,12,15,7,144,7,149,12},aqua)
path({12,80,17,85,144,85,149,80,149,16},night,2)
poly({35,82,40,73,119,73,125,83,35,83},slate)
path({36,82,41,74,119,74,124,82},ink)
for _,x in ipairs({48,112}) do oval(x,80,3,2,ink);ln(x-1,79,x+1,79,night) end
for _,x in ipairs({17,143}) do screw(x,13);screw(x,79) end
layer("Paper and marker")
poly({23,12,134,12,139,17,139,65,135,69,23,69,19,65,19,17},paper)
ln(22,40,136,40,sand)
mark(22,16,"M");mark(41,17,"A");mark(58,16,"D")
mark(82,16,"M");mark(101,15,"A");mark(119,16,"X")
path({87,39,105,38,133,37},rust)
-- Speed stripes give the label its warm, screenprinted lower edge.
for i,c in ipairs({gold,orange,rust}) do box(20,61+2*i,138,62+2*i,c) end
layer("Reels and tape window")
local window={41,44,119,44,125,49,125,58,120,63,40,63,35,58,35,50}
poly(window,ink);loop(window,slate)
box(54,48,105,59,night);box(62,50,97,57,teal);box(69,50,91,57,aqua)
ln(69,56,91,56,sand);ln(60,58,102,58,ink)
for _,x in ipairs({47,113}) do
  oval(x,53,10,9,night);oval(x,53,8,8,rust);oval(x,53,6,6,sand);oval(x,53,3,3,ink)
  for _,p in ipairs({{0,-5},{4,-2},{3,3},{-2,4},{-4,-1}}) do
    box(x+p[1],53+p[2],x+p[1]+1,54+p[2],paper)
  end
end
-- The menu is drawn in the open space below the tape.
layer("Button legend")
ln(15,136,33,136,slate);ln(126,136,144,136,slate)
txt(43,133,"A/START PLAY",aqua)
save("Campaign")

-- Reusable ruled J-card for the save picker, six tracks and end of side.
fresh("Outer sleeve")
poly({5,5,147,5,154,12,154,127,151,130,7,130,5,128},night)
layer("Folded paper")
poly({5,3,145,3,154,12,154,125,151,128,5,128},paper)
poly({145,3,154,12,145,12},sand)
ln(7,27,151,27,rust);ln(7,28,151,28,sand)
for y=45,125,16 do ln(7,y,151,y,sand) end
-- Trim along the binding and a tiny printed tape index at the gutter.
ln(7,5,7,125,sand)
for _,y in ipairs({17,65,113}) do box(5,y,7,y+3,ink) end
save("Tape Liner")
