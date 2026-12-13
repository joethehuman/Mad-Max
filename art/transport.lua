-- Aseprite re-authoring recipe. Run after opening.lua, using its original
-- hand lettering. Normal builds read the saved layers, never rerun this.
local root = app.params.root
dofile(root.."/art/draw.lua")
glyph=dofile(root.."/build/glyphs.lua")
local ink,night,slate,teal,aqua,paper,sand,rust,orange,gold =
  palette("202838 303848 485868 407078 80b8b0 f8e0b0 d8b888 985048 e88058 f8b868")
local function open(name)
  sprite=app.open((app.params.source or (root.."/art")).."/"..name..".aseprite")
end
local function save(name) sprite:saveAs(root.."/art/"..name..".aseprite") end
local function path(points,color)
  for i=1,#points-2,2 do ln(points[i],points[i+1],points[i+2],points[i+3],color) end
end
open("Campaign")
for _,l in ipairs(sprite.layers) do
 if l.name=="Button legend" or l.name=="Reels and tape window" then l.isVisible=false end
end
layer("Rolled label and print")
-- Y=64 begins a new palette row. Keep all three warm inks below this line.
box(19,40,139,63,paper);box(19,64,139,69,teal)
box(87,37,133,39,paper)
path({87,39,105,39,133,38},rust)
ln(22,41,136,41,sand)
for i,c in ipairs({gold,orange,rust}) do box(19,62+2*i,139,63+2*i,c) end
box(19,68,20,69,teal);box(138,68,139,69,teal)
pt(21,69,teal);pt(137,69,teal)
box(22,47,31,57,ink);txt(24,49,"A",paper)
ln(23,59,30,59,sand);ln(127,59,137,59,sand)
txt(127,49,"60",ink)
layer("Clear housing")
-- Light catches the left edge and the fine ridges of the head well.
ln(15,7,62,7,aqua)
ln(11,20,11,34,aqua);ln(11,36,11,39,aqua)
for _,x in ipairs({14,145}) do
 for y=35,55,3 do ln(x-1,y,x+1,y,ink);ln(x-1,y+1,x+1,y+1,x==145 and slate or aqua) end
end
ln(18,86,140,86,night)
ln(41,73,119,73,teal)
for _,x in ipairs({48,111}) do
  box(x-4,77,x+4,82,slate)
  box(x-3,79,x+3,80,ink);box(x-2,78,x+2,81,ink)
  ln(x-2,82,x+2,82,teal)
  pt(x-2,79,night);pt(x-1,78,night)
end
for _,x in ipairs({62,97}) do
  box(x-2,79,x+2,81,ink);ln(x-1,82,x+1,82,teal)
end
for x=71,88,3 do ln(x,77,x,81,night);ln(x+1,77,x+1,81,teal) end
layer("Smoked window and tape")
local glass={40,43,119,43,124,48,124,57,119,62,40,62,35,57,35,48,40,43}
poly(glass,ink);path(glass,ink)
ln(40,43,119,43,sand);ln(40,62,119,62,sand)
box(56,46,103,55,night)
box(61,48,98,57,ink);box(62,49,97,55,teal)
box(70,49,93,54,aqua);box(68,51,69,54,teal)
ln(70,55,93,55,teal)
for x=64,96,4 do ln(x,48,x, x%8==0 and 50 or 49,ink) end
-- The oxide pack is visibly larger on the supply side.
box(62,49,67,56,ink);box(68,50,68,55,ink)
ln(61,58,98,58,teal)
ln(72,46,79,46,paper);ln(81,46,83,46,paper)
save("Campaign")

-- Six exposures of one sixth of a turn. A stationary rim surrounds six
-- moving teeth. The spindles on both sides share the same registration.
sprite=Sprite(16,16,ColorMode.RGB)
sprite.layers[1].name="Bearing and rim"
local teeth=sprite:newLayer();teeth.name="Socket"
for i=1,6 do
 if i>1 then sprite:newEmptyFrame() end
 if i==1 then img=sprite.layers[1]:cel(1).image
 else img=sprite:newCel(sprite.layers[1],i,Image(16,16)).image end
 img:clear(ink)
 for y=0,15 do for x=0,15 do
   local r=(x-7.5)^2+(y-7.5)^2
   if r<=63 then pt(x,y,rust) end
   if r<=48 then pt(x,y,sand) end
   if r<=35 then pt(x,y,paper) end
   if r<=23 then pt(x,y,ink) end
 end end
 ln(5,1,10,1,paper);ln(4,2,5,2,paper)
 ln(5,14,10,14,rust);ln(10,13,11,13,rust)
 img=sprite:newCel(teeth,i,Image(16,16)).image
 for y=3,12 do for x=3,12 do
   local dx,dy=x-7.5,y-7.5
   local a=math.atan(dy,dx)-math.rad(10*(i-1))
   local r=dx*dx+dy*dy
   -- Clockwise angle in LCD space, six radiused keys.
   if r>=8 and r<=23 and math.cos(6*a)>.1 then pt(x,y,paper) end
 end end
 sprite.frames[i].duration=0.083
end
save("Reels")

open("Tape Liner")
layer("Index stock")
box(4,3,155,131,ink)
box(4,4,155,126,paper)
box(4,3,147,3,paper)
ln(4,126,155,126,sand)
for i=0,7 do
 ln(148,3+i,148+i,3+i,sand)
 if i<7 then ln(149+i,3+i,155,3+i,ink) end
end
ln(4,4,4,125,sand)
ln(5,4,5,125,paper)
ln(6,4,6,125,sand)
for _,y in ipairs({17,65,113}) do box(4,y,6,y+3,ink) end
ln(10,20,149,20,rust);ln(10,21,149,21,sand)
ln(10,97,149,97,sand)
box(0,127,159,143,ink)
save("Tape Liner")
