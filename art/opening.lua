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
local function stamp(x,y,rows,inks)
  for row,pattern in ipairs(rows) do
    for col=1,#pattern do
      local color=inks[pattern:sub(col,col)]
      if color then pt(x+col-1,y+row-1,color) end
    end
  end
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
local deep,blue,metal=palette("305060 487888 a0c8c0")
local foamLight=hex(0xf8b878)
layer("Headband and cord")
-- A formed band with open air beneath it. The highlight follows its outer edge.
local band={37,51,37,49,39,41,43,34,49,28,56,24,65,21,74,20,85,20,94,21,103,24,110,28,116,34,120,41,122,49,122,51}
path(band,deep,3)
path({37,54,37,49,39,41,43,34,49,28,56,24,65,21,74,20,85,20,94,21,103,24,110,28,116,34,120,41,122,49},blue)
path({43,34,49,28,56,24,65,21,74,20,85,20},metal)
box(37,48,40,55,blue);box(121,48,124,55,blue)
-- Each steel yoke hooks around the outer edge of its foam pad.
path({38,52,38,54,34,58,34,63,36,65},blue,2)
path({122,52,122,54,126,58,126,63,124,65},blue,2)
local cord={43,74,43,78,42,80,40,83,39,85,40,88,42,91,44,92,46,92,49,90,50,87,51,85,54,85}
path(cord,deep,2);path(cord,metal)
layer("Portable cassette player")
local left,right,top,bottom=52,107,44,87
local dx,dy=4,-4
local shell={left,top,left+dx,top+dy,right+dx,top+dy,right+dx,bottom+dy,right,bottom,left,bottom}
poly(shell,deep);loop(shell,deep)
poly({left,top,left+dx,top+dy,right+dx,top+dy,right,top},metal)
box(left,top,right-1,bottom-1,blue)
ln(left,top,right-1,top,metal)
ln(right,top,right,bottom-1,ink);ln(right,top,right+dx,top+dy,blue)
ln(left+1,bottom-1,right-1,bottom-1,deep)
-- Raised keys share one top plane. Paired wind keys sit beside the longer Play key.
local function transport(x,w,cap)
  poly({x,39,x+2,37,x+w+2,37,x+w+2,40,x+w,42,x,42},deep)
  poly({x,39,x+2,37,x+w+2,37,x+w,39},cap)
  box(x,39,x+w-1,40,cap)
  ln(x,40,x+w-1,40,blue)
end
transport(59,5,metal);transport(67,8,metal)
transport(78,4,metal);transport(85,4,metal);transport(95,5,orange)
-- The door gasket frames a six-tile-wide inspection window.
box(55,47,104,80,deep);box(56,48,103,79,ink)
ln(56,80,103,80,metal)
ln(56,83,72,83,orange)
box(91,82,102,84,deep)
for x=93,99,3 do ln(x,82,x,83,blue) end
box(50,83,54,86,deep);ln(50,85,50,86,metal);ln(51,83,53,83,metal)

layer("Cassette behind glass")
local oxide=hex(0xb08058)
-- Clipped plastic shell, paper label and the two guide-pin apertures in the
-- tapered head well. All paired parts reflect about the cassette's center.
box(60,49,98,76,slate);box(59,50,99,75,slate);box(58,51,100,74,slate)
box(61,51,97,69,paper);box(60,52,98,68,paper);ln(61,69,97,69,oxide)
ln(63,54,73,54,oxide);ln(85,54,95,54,oxide)
stamp(77,52,{"..S..",".S.S.","S...S","SSSSS","S...S"},{S=slate})
box(64,58,94,68,ink);box(63,59,95,67,ink);box(62,60,96,66,ink)
-- Six slots interrupt the ivory ring around each spindle hole.
local hub={
  "...ttt...",".ttppptt.",".tpkpkpt.","tppkkkppt","tpkkkkkpt",
  "tppkkkppt",".tpkpkpt.",".ttppptt.","...ttt..."
}
for _,x in ipairs({68,90}) do
  stamp(x-4,59,hub,{t=oxide,p=paper,k=ink})
end
box(74,61,84,65,slate);box(75,62,76,64,oxide);box(82,62,83,64,oxide)
ln(77,64,81,64,paper)
ln(66,71,92,71,ink)
for row,x in ipairs({65,64,64,63}) do pt(x,71+row,ink);pt(158-x,71+row,ink) end
box(68,73,70,74,ink);box(88,73,90,74,ink);ln(76,75,82,75,ink)

layer("Orange foam headphones")
-- Contiguous warm clusters describe the foam, with light from the upper left.
local cushion={
  "....rrrr.....","..rooooor....",".rooooooorr..",
  ".ooooooooorr.","rooooooooorr.","rooooooooorr.",
  "roooooooooorr","roooooooooorr","rooooooooorrr",
  "rooooooooorrr","rooooooooorrr","rooooooooorrr",
  "roooooooorrrr",".oooooooorrrr",".roooooorrrr.",
  ".roooooorrrr.","..rooooorrrr.","..rrooorrrr..",
  "...rrrrrrr...","....rrrrr...."
}
for _,x in ipairs({35,114}) do
  stamp(x,54,cushion,{r=rust,o=orange})
end
for _,x in ipairs({40,116}) do
  ln(x+1,57,x+3,57,foamLight);box(x,58,x+2,59,foamLight);ln(x,60,x+1,60,foamLight)
end
box(41,73,44,75,deep);ln(42,73,44,73,rust);ln(42,75,43,75,metal);ln(43,74,43,76,metal)
layer("Board, trucks and wheels")
for _,p in ipairs({{48,105},{110,99}}) do
  local x,y=p[1],p[2];poly({x-4,y-4,x+4,y-4,x+3,y-2,x,y},rust)
  oval(x,y,4,4,rust);oval(x-1,y-1,3,3,orange)
  box(x-1,y-1,x+1,y+1,ink);ln(x-1,y,x,y,sand)
end
local deck={21,92,27,93,34,97,45,97,117,89,127,84,138,83,133,88,118,94,44,102,32,101,25,98}
poly(deck,rust);loop(deck,rust)
path({21,92,27,93,34,97,45,97,117,89,127,84,137,83},orange,2)
path({25,98,32,101,44,102,118,94,132,89},sand)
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
